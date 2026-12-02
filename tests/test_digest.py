import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from arxiv_morning_brew.jobs.digest import run_digest
from arxiv_morning_brew.services.arxiv import ArxivPaper


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, rows):
        self.rows = rows

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def execute(self, *args, **kwargs):
        return FakeResult(self.rows)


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
async def test_run_digest_no_interests(monkeypatch):
    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.AsyncSessionLocal", lambda: FakeSession([])
    )
    result = await run_digest()
    assert result == {"status": "ok", "categories": 0}


@pytest.mark.asyncio
async def test_run_digest_fetches_and_stores(monkeypatch):
    paper = make_paper()

    class FakeAttrs:
        @property
        def summary(self):
            async def _none():
                return None

            return _none()

    class FakeStored:
        def __init__(self):
            self.arxiv_id = "2501.12345"
            self.awaitable_attrs = FakeAttrs()

    fake_store = AsyncMock(return_value=FakeStored())
    fake_summarize = AsyncMock(return_value=None)

    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.AsyncSessionLocal",
        lambda: FakeSession([("cs.AI",)]),
    )
    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.fetch_categories",
        AsyncMock(return_value={"cs.AI": [paper]}),
    )
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.store_paper", fake_store)
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize)
    result = await run_digest()
    assert result == {"status": "ok", "categories": 1}
    assert fake_store.await_count == 1
    assert fake_summarize.await_count == 1


@pytest.mark.asyncio
async def test_run_digest_busy_guard(monkeypatch):
    entered = asyncio.Event()

    async def blocking_fetch(categories, max_results=50):
        entered.set()
        await asyncio.sleep(0.2)
        return {}

    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.AsyncSessionLocal",
        lambda: FakeSession([("cs.AI",)]),
    )
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.fetch_categories", blocking_fetch)

    task1 = asyncio.create_task(run_digest())
    await entered.wait()
    result2 = await run_digest()
    assert result2 == {"status": "busy", "categories": 0}
    await task1


@pytest.mark.asyncio
async def test_run_digest_isolates_paper_errors(monkeypatch):
    fresh = make_paper("2501.99999")

    async def failing_store(session, paper):
        raise RuntimeError("LLM backend down")

    async def fake_summarize(session, stored):
        return None

    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.AsyncSessionLocal",
        lambda: FakeSession([("cs.AI",)]),
    )
    monkeypatch.setattr(
        "arxiv_morning_brew.jobs.digest.fetch_categories",
        AsyncMock(return_value={"cs.AI": [fresh]}),
    )
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.store_paper", failing_store)
    monkeypatch.setattr("arxiv_morning_brew.jobs.digest.summarize_paper", fake_summarize)

    with patch("arxiv_morning_brew.jobs.digest.logger") as mock_logger:
        result = await run_digest()
        mock_logger.exception.assert_called_once()
    assert result == {"status": "ok", "categories": 1}
