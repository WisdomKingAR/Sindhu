"""All settings come from here. No other file reads environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    # env_ignore_empty: "GEMINI_API_KEY=" with nothing after it counts as missing.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_ignore_empty=True, extra="ignore"
    )

    # No defaults, so a missing value stops the app at startup.
    gemini_api_key: SecretStr = Field(min_length=1)
    gemini_model: str = Field(min_length=1)

    # The API can only read. Ingest scripts use the second address to write.
    database_url: str = "sqlite:///file:data/sindhu.db?mode=ro&uri=true"
    ingest_database_url: str = "sqlite:///data/sindhu.db"
    frontend_origin: str = "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()
