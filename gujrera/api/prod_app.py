"""Kept for a Render service whose start command is `gujrera.api.prod_app:app`.

It is the same app as `gujrera.api.server`: the API and the built frontend, on the real GUJRERA public records
(never the mock-data database). New setups should use `gujrera.api.server:app` (see render.yaml).
"""

from __future__ import annotations

from gujrera.api.server import app  # noqa: F401
