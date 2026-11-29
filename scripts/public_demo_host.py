"""Serve the isolated fictional stack under one loopback origin."""

import os
import sys
from pathlib import Path

from fastapi import Request
from fastapi.staticfiles import StaticFiles
from pydantic import SecretStr
from sqlalchemy.engine import make_url
from starlette.responses import RedirectResponse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

MOBILE = ROOT / "apps" / "mobile" / "build" / "public-demo-mobile"
WEB = ROOT / "apps" / "web" / "build" / "public-demo-web"


def build_app():
    if not (MOBILE / "index.html").is_file() or not (WEB / "index.html").is_file():
        raise SystemExit("Build both isolated exports using the same-origin demo instructions in README.md")
    database_url = os.environ.get("CICLOLOCAL_PUBLIC_DEMO_DATABASE_URL", "")
    url = make_url(database_url) if database_url.startswith("sqlite:///") else None
    if not url or not url.database or not Path(url.database).is_file():
        raise SystemExit("Set CICLOLOCAL_PUBLIC_DEMO_DATABASE_URL to an existing seeded demo SQLite file")
    settings = Settings(_env_file=(ROOT / ".env",)).model_copy(update={
        "app_env": "local", "dataset_scope": "demo", "demo_mode": True,
        "database_url": SecretStr(database_url), "migration_database_url": None,
        "ingestion_enabled": False, "google_places_enabled": False, "location_provider": "local",
        "market_live_snapshot": None, "market_regional_demo": True,
        "ai_enabled": os.environ.get("CICLOLOCAL_PUBLIC_DEMO_AI") == "true",
    })
    app = create_app(settings)

    async def redirect_alias(request: Request):
        path = request.url.path
        suffix = "" if path.endswith("/") or "." in path.rsplit("/", 1)[-1] else "/"
        query = f"?{request.url.query}" if request.url.query else ""
        return RedirectResponse(f"/site{path}{suffix}{query}")

    @app.api_route("/site", methods=["GET", "HEAD"], include_in_schema=False)
    async def site_root():
        return RedirectResponse("/site/")

    for prefix in ("/en", "/negocios", "/partners", "/_next", "/market-countries.json"):
        for route in (prefix, prefix + "/{path:path}"):
            app.add_api_route(route, redirect_alias, methods=["GET", "HEAD"], include_in_schema=False)

    app.mount("/site", StaticFiles(directory=WEB, html=True), name="site")
    app.mount("/", StaticFiles(directory=MOBILE, html=True), name="mobile")
    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(build_app(), host="127.0.0.1", port=int(os.environ.get("PUBLIC_PORT", "8080")), access_log=False)
