"""Build the real-data database when there is none, so a fresh deploy never starts empty or on demo data.

The records are the public GUJRERA portal's project list (`data/gujrera/public_projects.json.gz`, 16,257
registered projects). Building takes under a minute. Run it at deploy time:

    python scripts/build_real_db.py

The server also calls `ensure_database()` before its first request, so a deploy whose build step did not run
it still ends up on real data. Nothing here ever creates mock records.
"""

from __future__ import annotations

import gzip
import logging
import os
import secrets
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.engine import make_url

log = logging.getLogger("gujrera.bootstrap")

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DATA = ROOT / "data" / "gujrera" / "public_projects.json.gz"
LOCK_STALE_SECONDS = 600


def sqlite_path(url: str | None = None) -> Path | None:
    """The database file for a sqlite URL (relative paths are relative to the working directory)."""
    from gujrera.config import get_gujrera_settings

    parsed = make_url(url or get_gujrera_settings().GUJRERA_DB_URL)
    if parsed.get_backend_name() != "sqlite" or parsed.database in (None, "", ":memory:"):
        return None
    return Path(parsed.database)


def database_ready(path: Path) -> bool:
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        con = sqlite3.connect(f"file:{path.resolve().as_posix()}?mode=ro", uri=True)
        try:
            return bool(con.execute("select count(*) from projects").fetchone()[0])
        finally:
            con.close()
    except sqlite3.Error:
        return False


def ensure_logins(s, password: str, top_districts: int = 3) -> list[str]:
    """The standard accounts for the imported records: a statewide officer, a buyer, and an officer for each of
    the largest districts. Adds the ones missing and keeps existing passwords."""
    from gujrera.auth import hash_password
    from gujrera.db.models import Project, User

    standard = [("officer_state", "officer", None, "en", "GUJRERA officer (statewide)"),
                ("citizen_01", "citizen", None, "gu", "Home buyer 01")]
    tops = [d for d, _ in s.execute(select(Project.district, func.count()).group_by(Project.district)
                                    .order_by(func.count().desc()).limit(top_districts)).all()]
    standard += [(f"officer_{d.lower().replace(' ', '_')}", "officer", d, "gu", f"GUJRERA officer ({d})") for d in tops]
    have = {u.username: u for u in s.scalars(select(User).where(User.username.in_([x[0] for x in standard])))}
    pw = hash_password(password)
    created = []
    for name, role, scope, lang, display in standard:
        if name in have:
            if have[name].is_mock:  # these are the real deployment's accounts, not demo records
                have[name].is_mock = False
            continue
        s.add(User(username=name, role=role, district_scope=scope, preferred_lang=lang, display_name=display,
                   password_hash=pw, is_mock=False))
        created.append(name)
    s.commit()
    return created


def login_password() -> tuple[str, bool]:
    """(password, generated). On a hosted deploy (Render sets RENDER) with no password configured, a random one
    is made and written to the log once, so the public site never runs on the well-known default."""
    from gujrera.config import get_gujrera_settings

    configured = os.environ.get("GUJRERA_DEMO_PASSWORD")
    if configured or not os.environ.get("RENDER"):
        return get_gujrera_settings().GUJRERA_DEMO_PASSWORD.get_secret_value(), False
    return secrets.token_urlsafe(9), True


def build_database(path: Path, source: Path = PUBLIC_DATA) -> int:
    """Build the real-data database at `path` from the public records file; returns the number of projects."""
    from gujrera.db.models import Project
    from gujrera.db.session import init_db, make_engine, session_factory
    from gujrera.enforcement import ensure_tables
    from gujrera.ingest.public_import import DEFAULT_SOURCE, import_file

    if not source.exists():
        raise FileNotFoundError(f"The public records file is missing: {source}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".building")
    for leftover in (tmp, Path(str(tmp) + "-wal"), Path(str(tmp) + "-shm")):
        leftover.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as d:
        records = Path(d) / source.name.removesuffix(".gz")  # keeps .json / .csv / .xlsx so the importer reads it
        with gzip.open(source, "rb") as src, records.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        engine = make_engine(f"sqlite:///{tmp.resolve().as_posix()}")
        init_db(engine, drop=True)
        ensure_tables(engine)
        Session = session_factory(engine)
        with Session() as s:
            import_file(s, records, source_url=DEFAULT_SOURCE)
            password, generated = login_password()
            ensure_logins(s, password)
            n = s.scalar(select(func.count(Project.id)))
        engine.dispose()
    for suffix in ("-wal", "-shm"):
        Path(str(path) + suffix).unlink(missing_ok=True)
    os.replace(tmp, path)
    for suffix in ("-wal", "-shm"):
        Path(str(tmp) + suffix).unlink(missing_ok=True)
    if generated:
        log.warning("GUJRERA accounts created (officer_state, citizen_01, officer_<district>). "
                    "Password for all of them: %s", password)
        print(f"GUJRERA accounts created. Password for all of them: {password}", flush=True)
    return n


def ensure_database() -> bool:
    """Make sure the configured sqlite database has real data; builds it if not. True if it was built here."""
    path = sqlite_path()
    if path is None or database_ready(path):
        return False
    lock = path.with_name(path.name + ".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + 900
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            if time.time() - lock.stat().st_mtime > LOCK_STALE_SECONDS:
                lock.unlink(missing_ok=True)  # a build that died
                continue
            if database_ready(path):
                return False
            if time.time() > deadline:
                raise TimeoutError("Another process is building the database and has not finished")
            time.sleep(2)
    try:
        if database_ready(path):
            return False
        log.warning("No real-data database at %s: building it from the public records file", path)
        build_database(path)
        return True
    finally:
        lock.unlink(missing_ok=True)
