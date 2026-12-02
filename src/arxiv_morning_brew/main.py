import logging
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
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
async def lifespan(app: FastAPI):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if (
        settings.admin_password == "changeme"
        or settings.admin_session_secret == "change-me-in-production"
    ):
        logger.warning(
            "Using default admin credentials / session secret — "
            "set ADMIN_PASSWORD and ADMIN_SESSION_SECRET before production use!"
        )
    await create_tables()
    async with AsyncSessionLocal() as session:
        await seed_database(session)
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="arxiv-morning-brew", lifespan=lifespan)

app.add_middleware(SessionMiddleware, secret_key=settings.admin_session_secret, max_age=3600)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

from arxiv_morning_brew.api import pages  # noqa: E402  (circular import: pages needs `templates`)

app.include_router(pages.router)

from arxiv_morning_brew.api import admin  # noqa: E402, I001  (circular import: admin needs `app`/`templates`)

app.include_router(admin.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "database_url": settings.database_url}
