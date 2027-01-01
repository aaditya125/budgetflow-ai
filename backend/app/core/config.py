"""Application configuration loaded from environment variables."""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment-backed configuration for BudgetFlow AI."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BudgetFlow AI"
    app_version: str = "0.1.0"
    environment: str = Field(default="development", alias="ENVIRONMENT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Local-only binding by default for safety.
    host: str = Field(default="127.0.0.1", alias="HOST")
    port: int = Field(default=8000, alias="PORT")

    database_url: str = Field(
        default="sqlite:///./data/budgetflow.db",
        alias="DATABASE_URL",
    )

    cors_origins_raw: str = Field(
        default=(
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:3000,http://127.0.0.1:3000"
        ),
        alias="CORS_ORIGINS",
    )

    demo_mode_default: bool = Field(default=True, alias="DEMO_MODE_DEFAULT")
    auto_seed_demo: bool = Field(default=True, alias="AUTO_SEED_DEMO")
    store_prompt_content: bool = Field(default=False, alias="STORE_PROMPT_CONTENT")

    # Optional gateway API token (recommended before any non-local exposure)
    budgetflow_api_key: str | None = Field(default=None, alias="BUDGETFLOW_API_KEY")

    # Display and currency defaults
    default_timezone: str = Field(default="Asia/Kolkata", alias="DEFAULT_TIMEZONE")
    default_display_currency: str = Field(default="INR", alias="DEFAULT_DISPLAY_CURRENCY")
    default_usd_to_inr_rate: Decimal = Field(
        default=Decimal("84.50"),
        alias="DEFAULT_USD_TO_INR_RATE",
    )

    # Provider settings (credentials ONLY read from environment, never stored in DB)
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        alias="OLLAMA_BASE_URL",
    )
    ollama_default_model: str = Field(
        default="llama3.2",
        alias="OLLAMA_DEFAULT_MODEL",
    )
    ollama_timeout_seconds: float = Field(default=60.0, alias="OLLAMA_TIMEOUT_SECONDS")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        alias="OPENAI_BASE_URL",
    )
    openai_timeout_seconds: float = Field(default=60.0, alias="OPENAI_TIMEOUT_SECONDS")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def is_openai_configured(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.strip())

    def ensure_sqlite_parent_dir(self) -> None:
        if self.database_url.startswith("sqlite:///"):
            raw_path = self.database_url.removeprefix("sqlite:///")
            if raw_path and raw_path != ":memory:":
                Path(raw_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
