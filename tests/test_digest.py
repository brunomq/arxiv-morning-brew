import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import arxiv_morning_brew.db.models as models  # noqa: F401  (register tables)
from arxiv_morning_brew.db.base import Base
from arxiv_morning_brew.db.models import Interest, Paper, Summary
from arxiv_morning_brew.jobs.digest import run_digest
from arxiv_morning_brew.services.arxiv import ArxivPaper

RESULT_KEYS = {
    "status",
    "categories",
    "papers_fetched",
    "papers_new",
    "summaries_generated",
    "summaries_cached",
    "failures",
    "llm_ms_total",
}


@pytest.fixture
async def session_factory(monkeypatch):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.AsyncSessionLocal", factory)
    yield factory
    await engine.dispose()


async def _set_interests(factory, *categories: str) -> None:
    async with factory() as session:
        for cat in categories:
            session.add(Interest(user_id=1, arxiv_category=cat))
        await session.commit()


def make_paper(arxiv_id="2501.12345"):
    return ArxivPaper(
        arxiv_id=arxiv_id,
        title="A paper",
        authors=["Alice"],
        abstract="Abstract",
        pdf_url=f"https://arxiv.org/pdf/{arxiv_id}",
        published_date=datetime.now(UTC),
        categories=["cs.AI"],
    )


@pytest.mark.asyncio
async def test_run_digest_no_interests(session_factory):
    result = await run_digest()
    assert result["status"] == "ok"
    assert result["categories"] == 0
    assert result["papers_fetched"] == 0
    assert set(result) == RESULT_KEYS


@pytest.mark.asyncio
async def test_run_digest_fetches_summarizes_and_records_run(session_factory):
    await _set_interests(session_factory, "cs.AI")
    paper = make_paper()

    fake_summarize = AsyncMock(
        return_value=Summary(paper_id=1, content="- Point", provider="test", model="fake")
    )

    with (
        patch(
            "arxiv_morning_brew.jobs.digest.fetch_categories",
            AsyncMock(return_value={"cs.AI": [paper]}),
        ),
        patch("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize),
    ):
        result = await run_digest()

    assert result["status"] == "ok"
    assert result["categories"] == 1
    assert result["papers_fetched"] == 1
    assert result["papers_new"] == 1
    assert result["summaries_generated"] == 1
    assert fake_summarize.await_count == 1

    async with session_factory() as session:
        runs = (await session.execute(models.DigestRun.__table__.select())).all()
        assert len(runs) == 1
        run = runs[0]
        assert run.status == "ok"
        assert run.papers_fetched == 1
        assert run.summaries_generated == 1
        papers = (await session.execute(models.Paper.__table__.select())).all()
        assert len(papers) == 1


@pytest.mark.asyncio
async def test_run_digest_reuses_existing_summary(session_factory):
    await _set_interests(session_factory, "cs.AI")
    paper = make_paper()
    async with session_factory() as session:
        stored = Paper(
            arxiv_id=paper.arxiv_id,
            title=paper.title,
            authors=[],
            abstract=paper.abstract,
            pdf_url=paper.pdf_url,
            published_date=paper.published_date.replace(tzinfo=None),
            categories=paper.categories,
        )
        session.add(stored)
        await session.flush()
        session.add(Summary(paper_id=stored.id, content="- cached", provider="test", model="fake"))
        await session.commit()

    fake_summarize = AsyncMock()
    with (
        patch(
            "arxiv_morning_brew.jobs.digest.fetch_categories",
            AsyncMock(return_value={"cs.AI": [paper]}),
        ),
        patch("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize),
    ):
        result = await run_digest()

    assert result["papers_new"] == 0
    assert result["summaries_cached"] == 1
    assert result["summaries_generated"] == 0
    assert fake_summarize.await_count == 0


@pytest.mark.asyncio
async def test_run_digest_dedupes_papers_across_categories(session_factory):
    await _set_interests(session_factory, "cs.AI", "cs.LG")
    paper = make_paper()
    fake_summarize = AsyncMock()
    with (
        patch(
            "arxiv_morning_brew.jobs.digest.fetch_categories",
            AsyncMock(return_value={"cs.AI": [paper], "cs.LG": [paper]}),
        ),
        patch("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize),
    ):
        result = await run_digest()

    assert result["papers_fetched"] == 1
    assert fake_summarize.await_count == 1


@pytest.mark.asyncio
async def test_run_digest_busy_guard(session_factory, monkeypatch):
    await _set_interests(session_factory, "cs.AI")
    entered = asyncio.Event()

    async def blocking_fetch(categories, max_results=50):
        entered.set()
        await asyncio.sleep(0.2)
        return {}

    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.fetch_categories", blocking_fetch)

    task1 = asyncio.create_task(run_digest())
    await entered.wait()
    result2 = await run_digest()
    assert result2 == {"status": "busy", "categories": 0}
    result1 = await task1
    assert result1["status"] == "ok"


@pytest.mark.asyncio
async def test_run_digest_isolates_paper_errors(session_factory):
    await _set_interests(session_factory, "cs.AI")
    paper = make_paper("2501.99999")

    async def failing_store(session, p):
        raise RuntimeError("db down")

    fake_summarize = AsyncMock()
    with (
        patch(
            "arxiv_morning_brew.jobs.digest.fetch_categories",
            AsyncMock(return_value={"cs.AI": [paper]}),
        ),
        patch("arxiv_morning_brew.jobs.digest.store_paper", failing_store),
        patch("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize),
        patch("arxiv_morning_brew.jobs.digest.logger") as mock_logger,
    ):
        result = await run_digest()

    mock_logger.exception.assert_called_once()
    assert result["status"] == "ok"
    assert result["failures"] == 1
    assert result["summaries_generated"] == 0
    assert fake_summarize.await_count == 0
