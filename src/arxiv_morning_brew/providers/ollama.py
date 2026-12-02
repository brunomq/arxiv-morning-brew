import httpx

from arxiv_morning_brew.config import settings
from arxiv_morning_brew.providers.base import LLMResponse

SYSTEM_PROMPT = (
    "Summarize the following academic paper abstract into 3-5 concise bullet points. "
    "Focus on: (1) the problem, (2) the method, (3) the key results, (4) why it matters."
)


class OllamaProvider:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = base_url or settings.llm_base_url
        self.model = model or settings.llm_model

    async def summarize(self, text: str) -> LLMResponse:
        payload = {
            "model": self.model,
            "system": SYSTEM_PROMPT,
            "prompt": text,
            "stream": False,
            "options": {"temperature": 0.3},
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{self.base_url}/api/generate", json=payload)
            resp.raise_for_status()
            data = resp.json()

        content = data.get("response", "").strip()
        eval_count = data.get("eval_count", 0)
        prompt_count = data.get("prompt_eval_count", 0)
        return LLMResponse(
            content=content,
            prompt_tokens=prompt_count,
            completion_tokens=eval_count,
            total_tokens=prompt_count + eval_count,
            model=data.get("model", self.model),
        )
