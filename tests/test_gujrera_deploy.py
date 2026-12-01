"""The hosted deploy: real-data database built on first start, served with the frontend, law search without the
embedding model. Registration numbers below are made-up test values in the real format."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest
from sqlalchemy import func, select

from gujrera import bootstrap
from gujrera.db.models import Project, User
from gujrera.db.session import make_engine, session_factory

P1 = "PR/GJ/GANDHINAGAR/GANDHINAGAR/GUDA/RAA90001/010123"
P2 = "PR/GJ/SURAT/OLPAD/SUDA/RAA90002/150622"
CSV = ("Project Registration No,Project Name,Promoter Name,District,Project Type,Project Start Date,Project End Date\n"
       f"{P1},Shanti Residency,Shanti Developers,Gandhinagar,Residential/Group Housing,01/01/2023,31/12/2027\n"
       f"{P2},Olpad Plots,Olpad Infra,Surat,Plotted Development,15/06/2022,30/06/2025\n")


@pytest.fixture
def source(tmp_path) -> Path:
    path = tmp_path / "public_projects.csv.gz"
    path.write_bytes(gzip.compress(CSV.encode("utf-8")))
    return path


def test_builds_real_database_with_no_mock_rows(tmp_path, source):
    db = tmp_path / "real.sqlite"
    assert bootstrap.database_ready(db) is False
    assert bootstrap.build_database(db, source) == 2
    assert bootstrap.database_ready(db) is True
    engine = make_engine(f"sqlite:///{db.as_posix()}")
    with session_factory(engine)() as s:
        assert s.scalar(select(func.count(Project.id)).where(Project.is_mock.is_(True))) == 0
        users = {u.username: u for u in s.scalars(select(User))}
        assert {"officer_state", "citizen_01"} <= set(users)
        assert not any(u.is_mock for u in users.values())  # real deployment accounts, not demo records
        assert users["officer_state"].district_scope is None and users["officer_state"].role == "officer"
    engine.dispose()
    assert not list(tmp_path.glob("*.building*")) and not list(tmp_path.glob("*.lock"))


def test_ensure_database_builds_once(tmp_path, source, monkeypatch):
    db = tmp_path / "data" / "real.sqlite"
    monkeypatch.setattr(bootstrap, "sqlite_path", lambda url=None: db)
    real_build = bootstrap.build_database
    monkeypatch.setattr(bootstrap, "build_database", lambda path: real_build(path, source))
    assert bootstrap.ensure_database() is True
    assert bootstrap.ensure_database() is False  # already there: left alone
    assert not db.with_name(db.name + ".lock").exists()


def test_hosted_password_is_generated_when_none_is_set(monkeypatch):
    monkeypatch.delenv("GUJRERA_DEMO_PASSWORD", raising=False)
    monkeypatch.setenv("RENDER", "true")
    password, generated = bootstrap.login_password()
    assert generated is True and len(password) >= 12 and password != "gujrera-demo"
    monkeypatch.setenv("GUJRERA_DEMO_PASSWORD", "chosen-by-owner")
    assert bootstrap.login_password()[1] is False


def test_server_serves_the_frontend_and_the_api_routes():
    from fastapi.testclient import TestClient

    from gujrera.api.server import WEB, app

    paths = {getattr(r, "path", "") for r in app.routes}
    assert "/api/gujrera/chat" in paths and "/api/gujrera/health" in paths and "/api/health" in paths
    from gujrera.api.prod_app import app as old_start_command_app  # the teammate's earlier start command

    assert old_start_command_app is app  # same app, so it also serves real data
    assert TestClient(app).get("/api/health").json() == {"status": "ok"}
    if (WEB / "index.html").exists():
        r = TestClient(app).get("/")
        assert r.status_code == 200 and "<div id=\"root\">" in r.text


def test_the_database_file_default_is_real_data_and_the_demo_seeder_is_separate():
    from gujrera.config import GujreraSettings as Settings

    assert "gujrera_public.sqlite" in Settings.model_fields["GUJRERA_DB_URL"].default
    seeder = (Path(__file__).resolve().parents[1] / "scripts" / "seed_gujrera.py").read_text(encoding="utf-8")
    assert "gujrera_demo.sqlite" in seeder


def test_law_search_without_the_embedding_model(monkeypatch):
    from gujrera.config import get_gujrera_settings
    from gujrera.legal.search import default_index

    index = default_index()
    if index is None:
        pytest.skip("law index not built")
    monkeypatch.setattr(get_gujrera_settings(), "GUJRERA_SEMANTIC_SEARCH", False)
    exact = index.search("What does Section 18 say?")
    assert exact and exact[0].chunk["number"] == "18" and exact[0].chunk["kind"] == "act"
    words = index.search("promoter fails to give possession by the date: refund with interest and compensation")
    assert any(h.chunk["kind"] == "act" and h.chunk["number"] == "18" for h in words[:3])
    assert index.search("how do i cook dal") == []  # still says nothing for an off-topic question
    assert json.dumps([h.chunk["number"] for h in words])  # hits are plain records


def test_ad_upload_never_uses_a_cloud_service(monkeypatch, tmp_path):
    """allow_fallback=true from a client must not switch on the Gemini OCR fallback."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from gujrera.api import routes
    from gujrera.db.session import init_db

    engine = make_engine(f"sqlite:///{(tmp_path / 'u.sqlite').as_posix()}")
    init_db(engine)
    Session = session_factory(engine)
    seen = {}

    def fake_check(path, repo, *, allow_cloud=False, **_):
        seen["allow_cloud"] = allow_cloud
        return {"verdict": "ok"}

    monkeypatch.setattr("gujrera.trust.service.check_document", fake_check)
    monkeypatch.setattr(routes, "UPLOAD_DIR", tmp_path / "up")
    app = FastAPI()
    app.include_router(routes.router)

    def gs():
        with Session() as s:
            yield s

    app.dependency_overrides[routes.get_session] = gs
    r = TestClient(app).post("/api/gujrera/trust/upload", data={"allow_fallback": "true"},
                             files={"file": ("ad.png", b"\x89PNG\r\n\x1a\n" + b"0" * 40, "image/png")})
    assert r.status_code == 200 and seen["allow_cloud"] is False
    engine.dispose()
