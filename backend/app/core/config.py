"""All settings come from here. No other file reads environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # env_ignore_empty: "GEMINI_API_KEY=" with nothing after it counts as missing.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_ignore_empty=True, extra="ignore"
    )

    # No defaults, so a missing value stops the app at startup.
    gemini_api_key: SecretStr = Field(min_length=1)
    gemini_model: str = Field(min_length=1)

    # "decision" picks from fixed choices and code finds places and dates.
    # "generate" asks GEMINI_MODEL to write the whole plan as JSON.
    # "local" is "decision" answered on this computer, with the hosted model behind it.
    planner: Literal["decision", "generate", "local"] = "decision"
    local_model: str = Field(
        default=str(ENV_FILE.parent / "models" / "Qwen3-0.6B"), min_length=1
    )
    local_confidence: float = Field(default=0.6, ge=0, le=1)
    gemini_decision_model: str = Field(default="gemini-decision-2", min_length=1)

    # A web answer from Groq beside the refusal, for a measurement we do not hold.
    # The question is sent to Groq. Off unless asked for, and needs the key.
    web_fallback: bool = False
    web_api_key: SecretStr | None = None
    web_model: str = Field(default="openai/gpt-oss-120b", min_length=1)

    # The API can only read. Ingest scripts use the second address to write.
    database_url: str = "sqlite:///file:data/sindhu.db?mode=ro&uri=true"
    ingest_database_url: str = "sqlite:///data/sindhu.db"
    frontend_origin: str = "http://localhost:5173"
    # Weekly refresh of sensor levels and Argo data while the app runs. It downloads
    # from the internet and writes to the database, so it is off unless asked for.
    auto_update: bool = False

    # Voice input (docs/14). Works only if requirements-voice.txt is installed and
    # the model is downloaded. "rnnt" is the model's other decoder, and is slower.
    voice_input: bool = True
    voice_decoding: Literal["ctc", "rnnt"] = "ctc"

    # Translated answers and read aloud (docs/15). Each works only if its
    # libraries are installed and its model is downloaded.
    translation: bool = True
    # Off: about 90 s a sentence on a laptop, and one Hindi digit was lost (docs/15).
    speech_output: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
