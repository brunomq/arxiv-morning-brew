import logging
import pathlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from starlette.middleware.sessions import SessionMiddleware

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.engine import AsyncSessionLocal, create_tables
from arxiv_morning_brew.db.seed import seed_database
from arxiv_morning_brew.jobs.scheduler import start_scheduler, stop_scheduler

logger = logging.getLogger(__name__)

# Resolve static/template dirs from this file so the app works regardless of CWD.
SRC_DIR = pathlib.Path(__file__).resolve().parent
STATIC_DIR = SRC_DIR / "static"
TEMPLATES_DIR = SRC_DIR / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if not settings.demo_mode and (
        settings.admin_password == "changeme"
        or settings.admin_session_secret == "change-me-in-production"
    ):
        raise RuntimeError(
            "Refusing to start with default admin credentials. Set ADMIN_PASSWORD "
            "and ADMIN_SESSION_SECRET in .env (generate one with: "
            'python -c "import secrets; print(secrets.token_urlsafe(32))"), '
            "or set DEMO_MODE=1 for a read-only demo with sample data."
        )
    await create_tables()
    async with AsyncSessionLocal() as session:
        await seed_database(session)
        if settings.demo_mode:
            from arxiv_morning_brew.db.demo import seed_demo_data

            await seed_demo_data(session)
    if not settings.demo_mode:
        start_scheduler()
    yield
    if not settings.demo_mode:
        stop_scheduler()


app = FastAPI(title="arxiv-morning-brew", lifespan=lifespan)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.admin_session_secret,
    max_age=3600,
    same_site="lax",
    https_only=settings.cookie_https_only,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _demo_flag(request: Request) -> dict:
    return {"demo_mode": settings.demo_mode}


templates = Jinja2Templates(directory=TEMPLATES_DIR, context_processors=[_demo_flag])

from arxiv_morning_brew.api import pages  # noqa: E402  (circular import: pages needs `templates`)

app.include_router(pages.router)  # type: ignore[has-type]

from arxiv_morning_brew.api import admin  # noqa: E402, I001  (circular import: admin needs `app`/`templates`)

app.include_router(admin.router)  # type: ignore[has-type]


@app.get("/health")
async def health() -> dict:
    """Liveness + database connectivity only. Never exposes configuration."""
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        return {"status": "degraded", "database": "unavailable"}
    return {"status": "ok", "database": "ok"}
