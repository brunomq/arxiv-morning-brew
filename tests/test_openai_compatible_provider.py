import httpx
import pytest

from arxiv_morning_brew.providers.openai_compatible import OpenAICompatibleProvider


@pytest.mark.asyncio
async def test_lmstudio_summarize(httpx_mock):
    httpx_mock.add_response(
        url="http://localhost:1234/v1/chat/completions",
        json={
            "choices": [{"message": {"content": "- Bullet 1\n- Bullet 2"}}],
            "usage": {"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70},
        },
    )
    provider = OpenAICompatibleProvider(
        base_url="http://localhost:1234/v1",
        model="gemma-4-26b-a4b-it-heretic@q4_k_m",
    )
    resp = await provider.summarize("Abstract text")
    assert "Bullet 1" in resp.content
    assert resp.total_tokens == 70


@pytest.mark.asyncio
async def test_openrouter_summarize(httpx_mock):
    httpx_mock.add_response(
        url="https://openrouter.ai/api/v1/chat/completions",
        json={
            "choices": [{"message": {"content": "- Bullet"}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )
    provider = OpenAICompatibleProvider(
        base_url="https://openrouter.ai/api/v1",
        api_key="test-key",
        model="openai/gpt-4o-mini",
    )
    resp = await provider.summarize("Abstract")
    assert "- Bullet" in resp.content
    assert resp.total_tokens == 15


@pytest.mark.asyncio
async def test_lmstudio_summarize_http_error(httpx_mock):
    httpx_mock.add_response(url="http://localhost:1234/v1/chat/completions", status_code=500)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost:1234/v1",
        model="gemma-4-26b-a4b-it-heretic@q4_k_m",
    )
    with pytest.raises(httpx.HTTPStatusError):
        await provider.summarize("Abstract text")
