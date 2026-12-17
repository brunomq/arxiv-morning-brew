import pytest

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.providers.base import LLMResponse
from arxiv_morning_brew.services.summaries import estimate_cost_usd, summarize_paper


class FakeProvider:
    def __init__(self):
        self.calls = 0

    async def summarize(self, text: str) -> LLMResponse:
        self.calls += 1
        return LLMResponse(
            content="- Bullet 1\n- Bullet 2",
            prompt_tokens=5,
            completion_tokens=5,
            total_tokens=10,
            model="fake-model",
        )


@pytest.mark.asyncio
async def test_summarize_paper_creates_summary_and_log(db_session):
    from datetime import UTC, datetime

    from arxiv_morning_brew.db.models import LlmRequestLog, Paper

    paper = Paper(
        arxiv_id="2501.99999",
        title="Test Paper",
        authors=[],
        abstract="Abstract text",
        pdf_url="https://arxiv.org/pdf/2501.99999",
        published_date=datetime.now(UTC),
        categories=[],
    )
    db_session.add(paper)
    await db_session.commit()
    await db_session.refresh(paper)

    provider = FakeProvider()
    summary = await summarize_paper(db_session, paper, provider=provider)

    assert "- Bullet 1" in summary.content
    assert summary.provider == settings.llm_provider  # logs the configured provider
    assert provider.calls == 1

    # A second call must reuse the cached summary, not call the LLM again
    summary2 = await summarize_paper(db_session, paper, provider=provider)
    assert summary2.id == summary.id
    assert provider.calls == 1

    # And the request log row was created
    log_count = await db_session.scalar(
        __import__("sqlalchemy").select(__import__("sqlalchemy").func.count(LlmRequestLog.id))
    )
    assert log_count == 1


def test_estimate_cost_uses_configured_rates(monkeypatch):
    monkeypatch.setattr(settings, "llm_input_cost_per_1m", 3.0)
    monkeypatch.setattr(settings, "llm_output_cost_per_1m", 15.0)
    # 1M prompt tokens at $3 + 1M completion tokens at $15 = $18
    assert estimate_cost_usd(1_000_000, 1_000_000) == 18.0
    assert estimate_cost_usd(1_000, 200) == pytest.approx(0.006)


def test_estimate_cost_is_zero_when_rates_unset(monkeypatch):
    monkeypatch.setattr(settings, "llm_input_cost_per_1m", 0.0)
    monkeypatch.setattr(settings, "llm_output_cost_per_1m", 0.0)
    assert estimate_cost_usd(1000, 500) == 0.0
