from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.models import LlmRequestLog, Paper, Summary
from arxiv_morning_brew.providers.base import LLMProvider
from arxiv_morning_brew.providers.ollama import OllamaProvider
from arxiv_morning_brew.providers.openai_compatible import OpenAICompatibleProvider


def estimate_cost_usd(prompt_tokens: int, completion_tokens: int) -> float:
    """Estimated spend for one request from the configured per-1M-token rates."""
    return round(
        prompt_tokens / 1_000_000 * settings.llm_input_cost_per_1m
        + completion_tokens / 1_000_000 * settings.llm_output_cost_per_1m,
        6,
    )


def get_provider() -> LLMProvider:
    if settings.llm_provider == "ollama":
        return OllamaProvider(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
        )
    return OpenAICompatibleProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
    )


async def summarize_paper(
    session: AsyncSession,
    paper: Paper,
    provider: LLMProvider | None = None,
) -> Summary:
    cached: Summary | None = await paper.awaitable_attrs.summary
    if cached is not None:
        return cached

    provider = provider or get_provider()
    response = await provider.summarize(paper.abstract)

    provider_name = settings.llm_provider
    endpoint = "/api/generate" if isinstance(provider, OllamaProvider) else "/chat/completions"
    summary = Summary(
        paper_id=paper.id,
        content=response.content,
        provider=provider_name,
        model=response.model,
    )
    session.add(summary)
    # Back-populate the relationship so the in-memory check on the next
    # call sees the cached summary instead of re-inserting a duplicate.
    paper.summary = summary

    log = LlmRequestLog(
        provider=provider_name,
        model=response.model,
        endpoint=endpoint,
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
        total_tokens=response.total_tokens,
        estimated_cost_usd=estimate_cost_usd(response.prompt_tokens, response.completion_tokens),
    )
    session.add(log)

    await session.commit()
    await session.refresh(summary)
    return summary
