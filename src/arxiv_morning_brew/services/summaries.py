from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.db.models import LlmRequestLog, Paper, Summary
from arxiv_morning_brew.providers.base import LLMProvider
from arxiv_morning_brew.providers.ollama import OllamaProvider
from arxiv_morning_brew.providers.openai_compatible import OpenAICompatibleProvider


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
    if await paper.awaitable_attrs.summary:
        return paper.summary

    provider = provider or get_provider()
    response = await provider.summarize(paper.abstract)

    provider_name = settings.llm_provider
    endpoint = (
        "/api/generate"
        if isinstance(provider, OllamaProvider)
        else "/chat/completions"
    )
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
        estimated_cost_usd=0.0,
    )
    session.add(log)

    await session.commit()
    await session.refresh(summary)
    return summary
