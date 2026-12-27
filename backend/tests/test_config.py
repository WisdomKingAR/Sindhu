import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_missing_key_stops_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_key_is_hidden_when_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-value-not-a-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    settings = Settings(_env_file=None)
    assert "test-value-not-a-key" not in repr(settings)


def test_blank_values_count_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_api_database_is_read_only_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-value-not-a-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert "mode=ro" in Settings(_env_file=None).database_url


def test_planner_is_decision_unless_switched(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-value-not-a-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.delenv("PLANNER", raising=False)
    monkeypatch.delenv("GEMINI_DECISION_MODEL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.planner == "decision"
    assert settings.gemini_decision_model == "gemini-decision-2"
    monkeypatch.setenv("PLANNER", "generate")
    assert Settings(_env_file=None).planner == "generate"
    monkeypatch.setenv("PLANNER", "guess")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
