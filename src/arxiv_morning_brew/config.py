from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite+aiosqlite:///data/arxiv_morning_brew.db"
    admin_username: str = "admin"
    admin_password: str = "changeme"
    admin_session_secret: str = "change-me-in-production"
    # Send the session cookie over HTTPS only (set to true behind TLS).
    cookie_https_only: bool = False
    # Demo mode: serves seeded sample data, no scheduler, no external calls,
    # and rejects writes. Used by `docker compose --profile demo up`.
    demo_mode: bool = False
    llm_provider: str = "lmstudio"  # "lmstudio", "ollama", or "openrouter"
    llm_base_url: str = "http://localhost:1234/v1"
    llm_model: str = "your-model-id"
    llm_api_key: str | None = None
    # USD per 1M tokens, used to estimate spend on the admin dashboard.
    # Leave at 0 for free/local endpoints.
    llm_input_cost_per_1m: float = 0.0
    llm_output_cost_per_1m: float = 0.0


settings = Settings()
