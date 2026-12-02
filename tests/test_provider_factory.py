from arxiv_morning_brew import config as config_module
from arxiv_morning_brew.providers.ollama import OllamaProvider
from arxiv_morning_brew.providers.openai_compatible import OpenAICompatibleProvider
from arxiv_morning_brew.services import summaries as summaries_module
from arxiv_morning_brew.services.summaries import get_provider


def _set_llm(monkeypatch, **kwargs):
    """Swap BOTH module references to the settings singleton, since
    summaries.py binds the object at import time and test_web.py may have
    replaced config.settings during collection."""
    settings = config_module.Settings()
    for key, value in kwargs.items():
        setattr(settings, key, value)
    monkeypatch.setattr(config_module, "settings", settings)
    monkeypatch.setattr(summaries_module, "settings", settings)
    return settings


def test_get_provider_ollama(monkeypatch):
    _set_llm(monkeypatch, llm_provider="ollama")
    assert isinstance(get_provider(), OllamaProvider)


def test_get_provider_openrouter(monkeypatch):
    _set_llm(
        monkeypatch,
        llm_provider="openrouter",
        llm_base_url="https://openrouter.ai/api/v1",
        llm_model="deepseek/deepseek-v4-flash",
        llm_api_key="sk-test",
    )

    provider = get_provider()
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.base_url == "https://openrouter.ai/api/v1"
    assert provider.model == "deepseek/deepseek-v4-flash"
    assert provider.api_key == "sk-test"


def test_get_provider_lmstudio_uses_openai_compatible(monkeypatch):
    _set_llm(monkeypatch, llm_provider="lmstudio")
    assert isinstance(get_provider(), OpenAICompatibleProvider)
