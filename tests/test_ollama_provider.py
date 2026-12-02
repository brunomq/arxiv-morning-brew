import httpx
import pytest

from arxiv_morning_brew.providers.ollama import OllamaProvider


@pytest.mark.asyncio
async def test_ollama_summarize(httpx_mock):
    httpx_mock.add_response(
        url="http://localhost:11434/api/generate",
        json={"response": "- Bullet 1\n- Bullet 2", "eval_count": 10, "prompt_eval_count": 5},
    )
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2:3b")
    resp = await provider.summarize("Abstract text")
    assert "Bullet 1" in resp.content
    assert resp.total_tokens == 15


@pytest.mark.asyncio
async def test_ollama_summarize_http_error(httpx_mock):
    httpx_mock.add_response(url="http://localhost:11434/api/generate", status_code=500)
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2:3b")
    with pytest.raises(httpx.HTTPStatusError):
        await provider.summarize("Abstract text")
