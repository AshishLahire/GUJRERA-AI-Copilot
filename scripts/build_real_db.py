"""Build the real-data database from the public GUJRERA records file (data/gujrera/public_projects.json.gz).

    python scripts/build_real_db.py            # builds it if it is missing or empty
    python scripts/build_real_db.py --fresh    # rebuild even if it exists (loses anything added since)

Used as the deploy build step on a host such as Render. The database file is GUJRERA_DB_URL (default
data/gujrera/gujrera_public.sqlite). Set GUJRERA_DEMO_PASSWORD to choose the password of the standard accounts.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gujrera.bootstrap import build_database, database_ready, ensure_database, sqlite_path  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fresh", action="store_true", help="rebuild even if the database already has projects")
    args = ap.parse_args()
    path = sqlite_path()
    if path is None:
        print("GUJRERA_DB_URL is not a sqlite file: nothing to build here.")
        return 0
    if args.fresh:
        n = build_database(path)
        print(f"Built {path}: {n} projects")
    elif ensure_database():
        print(f"Built {path}")
    else:
        print(f"{path} already has projects: left as it is" if database_ready(path) else f"Could not build {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
