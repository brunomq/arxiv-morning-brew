from dataclasses import dataclass
from typing import Protocol


@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    model: str


class LLMProvider(Protocol):
    async def summarize(self, text: str) -> LLMResponse: ...
