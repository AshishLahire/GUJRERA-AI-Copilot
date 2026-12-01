"""The hosted app: the GujRERA Saathi API and the built frontend from one address.

    python -m uvicorn gujrera.api.server:app --host 0.0.0.0 --port $PORT

It runs on the real GUJRERA public records (built on first start if the database is missing) and serves the
frontend from gujrera/web (rebuild it with `npm run build:deploy` in frontend/ after changing the UI).
"""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path

# Secrets: a hosted deploy must not run on the defaults, which are public in the repository. Anything not set in
# the environment gets a random value for this process (logins then end when the server restarts).
if os.environ.get("RENDER") or os.environ.get("GUJRERA_PRODUCTION"):
    for _name in ("GUJRERA_AUTH_SECRET", "GUJRERA_HASH_SECRET"):
        if not os.environ.get(_name):
            os.environ[_name] = secrets.token_urlsafe(32)
            logging.getLogger("gujrera.server").warning(
                "%s is not set: using a random value for this run. Set it in the environment to keep logins "
                "across restarts.", _name)

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.gzip import GZipMiddleware  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from gujrera.api.routes import lifespan, router  # noqa: E402

WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(title="GujRERA Saathi", version="1.0.0", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.include_router(router)


@app.get("/api/health", include_in_schema=False)
def health() -> dict[str, str]:
    """A plain liveness path (an earlier Render setup used it); /api/gujrera/health also reports the data."""
    return {"status": "ok"}


if WEB.is_dir():
    # Same address as the API, so the frontend needs no API address of its own.
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
