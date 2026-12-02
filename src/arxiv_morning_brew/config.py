from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite+aiosqlite:///data/arxiv_morning_brew.db"
    admin_username: str = "admin"
    admin_password: str = "changeme"
    admin_session_secret: str = "change-me-in-production"
    llm_provider: str = "lmstudio"  # "lmstudio", "ollama", or "openrouter"
    llm_base_url: str = "http://host.containers.internal:1234/v1"
    llm_model: str = "gemma-4-26b-a4b-it-heretic@q4_k_m"
    llm_api_key: str | None = None


settings = Settings()
