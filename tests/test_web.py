"""Integration tests for the FastAPI web routes.

Uses a temporary-file SQLite DB (never the dev database) and overrides the
app's DB session, so tests are hermetic and need no network.
"""

import asyncio
import os
import pathlib
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# --- Environment MUST be set before the app module is imported -------------
_tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="amb_web_test_"))
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(_tmp_dir / 'test.db').as_posix()}"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "test-password"
os.environ["ADMIN_SESSION_SECRET"] = "test-secret-value"

# Rebuild the settings singleton so the app picks up the test env.
from arxiv_morning_brew import config as config_module  # noqa: E402

config_module.settings = config_module.Settings()

import arxiv_morning_brew.db.models  # noqa: E402, F401  (register all tables)
import arxiv_morning_brew.main as main_module  # noqa: E402
from arxiv_morning_brew.db.base import Base  # noqa: E402
from arxiv_morning_brew.db.engine import get_db  # noqa: E402

# --- Test DB engine (temp file, StaticPool for sharing) ---------------------
_engine = create_async_engine(
    os.environ["DATABASE_URL"],
    poolclass=StaticPool,
    connect_args={"check_same_thread": False},
)
_test_session_factory = async_sessionmaker(_engine, expire_on_commit=False)


async def _create_tables() -> None:
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _noop() -> None:
    return None


async def _override_get_db():
    async with _test_session_factory() as session:
        yield session


@pytest.fixture(scope="module")
def client():
    asyncio.run(_create_tables())

    # Point the app's runtime pieces at the test DB.
    main_module.AsyncSessionLocal = _test_session_factory
    main_module.create_tables = _noop  # lifespan's create_tables -> no-op
    main_module.app.dependency_overrides[get_db] = _override_get_db
    import arxiv_morning_brew.jobs.digest as digest_module

    digest_module.AsyncSessionLocal = _test_session_factory

    with TestClient(main_module.app) as test_client:
        yield test_client

    main_module.app.dependency_overrides.clear()
    asyncio.run(_engine.dispose())


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"status": "ok", "database": "ok"}
    assert "database_url" not in body


def test_home_page(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Recent papers" in resp.text
    assert "Good " in resp.text


def test_static_css(client):
    resp = client.get("/static/css/style.css")
    assert resp.status_code == 200
    assert "font-family" in resp.text


def test_interests_page(client):
    resp = client.get("/interests")
    assert resp.status_code == 200
    assert "My interests" in resp.text


def _login(client):
    resp = client.post(
        "/admin/login",
        data={"username": "admin", "password": "test-password"},
        follow_redirects=False,
    )
    assert resp.status_code == 303


def test_unauthenticated_writes_are_forbidden(client):
    client.get("/admin/logout", follow_redirects=False)
    assert client.post("/fetch", follow_redirects=False).status_code == 403
    interests = client.post("/interests", data={"categories": ["cs.AI"]}, follow_redirects=False)
    assert interests.status_code == 403
    home = client.get("/")
    assert "Sign in to refresh" in home.text


def test_fetch_no_interests(client):
    _login(client)
    # Fresh DB has no interests -> run_digest returns early without network.
    resp = client.post("/fetch", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"


def test_admin_login_page(client):
    resp = client.get("/admin/login")
    assert resp.status_code == 200
    assert "Admin Login" in resp.text


def test_admin_dashboard_requires_auth(client):
    client.get("/admin/logout", follow_redirects=False)
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 403


def test_admin_login_wrong_credentials(client):
    resp = client.post("/admin/login", data={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401
    assert "Invalid credentials" in resp.text


def test_demo_mode_keeps_old_papers_visible(client, monkeypatch):
    """Demo data is a fixed snapshot: the 3-day window must not empty it."""
    from datetime import UTC, datetime, timedelta

    from arxiv_morning_brew.config import settings
    from arxiv_morning_brew.db.models import Interest, Paper

    async def _seed_old():
        async with _test_session_factory() as session:
            session.add(Interest(user_id=1, arxiv_category="cs.AI"))
            session.add(
                Paper(
                    arxiv_id="2612.99999",
                    title="An old demo snapshot paper",
                    authors=[{"name": "A. Author"}],
                    abstract="Old abstract.",
                    pdf_url="https://arxiv.org/pdf/2612.99999",
                    published_date=datetime.now(UTC) - timedelta(days=10),
                    categories=["cs.AI"],
                )
            )
            await session.commit()

    asyncio.run(_seed_old())

    # Normal mode: the same 10-day-old paper is outside the 3-day window.
    normal = client.get("/")
    assert "An old demo snapshot paper" not in normal.text

    monkeypatch.setattr(settings, "demo_mode", True)
    demo_home = client.get("/")
    assert demo_home.status_code == 200
    assert "An old demo snapshot paper" in demo_home.text

    demo_feed = client.get("/feed.xml")
    assert "An old demo snapshot paper" in demo_feed.text


def test_demo_mode_is_read_only(client, monkeypatch):
    from arxiv_morning_brew.config import settings

    monkeypatch.setattr(settings, "demo_mode", True)

    home = client.get("/")
    assert home.status_code == 200
    assert "Demo data" in home.text

    fetch = client.post("/fetch", follow_redirects=False)
    assert fetch.status_code == 303
    assert fetch.headers["location"] == "/?message=demo-readonly"

    save = client.post("/interests", data={"categories": ["cs.AI"]}, follow_redirects=False)
    assert save.status_code == 303
    assert save.headers["location"] == "/interests"

    dashboard = client.get("/admin/dashboard")
    assert dashboard.status_code == 200
    assert "Usage dashboard" in dashboard.text


def test_admin_login_success_and_dashboard(client):
    resp = client.post(
        "/admin/login",
        data={"username": "admin", "password": "test-password"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin/dashboard"

    dashboard = client.get("/admin/dashboard")
    assert dashboard.status_code == 200
    assert "Usage dashboard" in dashboard.text
    assert "Total requests" in dashboard.text


def test_admin_logout(client):
    client.post(
        "/admin/login",
        data={"username": "admin", "password": "test-password"},
        follow_redirects=False,
    )
    resp = client.get("/admin/logout", follow_redirects=False)
    assert resp.status_code == 303
    assert client.get("/admin/dashboard").status_code == 403


def test_save_interests(client):
    _login(client)
    resp = client.post(
        "/interests", data={"categories": ["quant-ph", "cs.AI"]}, follow_redirects=False
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"


def test_feed_xml(client):
    from datetime import UTC, datetime

    from arxiv_morning_brew.db.models import Interest, Paper, Summary

    resp = client.get("/feed.xml")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/rss+xml")
    assert "<rss" in resp.text and "<channel>" in resp.text

    async def _seed():
        async with _test_session_factory() as session:
            session.add(Interest(user_id=1, arxiv_category="cs.AI"))
            paper = Paper(
                arxiv_id="2601.00001",
                title="Test <paper> & friends",
                authors=[{"name": "Ada L."}],
                abstract="Abstract here.",
                pdf_url="https://arxiv.org/pdf/2601.00001",
                published_date=datetime.now(UTC),
                categories=["cs.AI"],
            )
            session.add(paper)
            await session.commit()
            await session.refresh(paper)
            session.add(
                Summary(
                    paper_id=paper.id,
                    content="One-line summary.",
                    provider="test",
                    model="test-model",
                )
            )
            await session.commit()

    asyncio.run(_seed())

    resp = client.get("/feed.xml")
    assert resp.status_code == 200
    assert "<item>" in resp.text
    assert "Test &lt;paper&gt; &amp; friends" in resp.text
    assert "One-line summary." in resp.text
    assert "2601.00001" in resp.text
