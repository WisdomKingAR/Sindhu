"""The HTTP layer with a fake planner model and a temporary database."""

import json
import sys
import types
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import db
from app.core.config import Settings
from app.core.llm import LLMError
from app.features.chat import route
from app.main import app
from ingest import ingest_assessments

QUESTION = "Which talukas in Jalgaon district are over-exploited?"
SESSION = "3f0c8a52-3b6e-4a7e-9a57-0d1f6c2b9e11"
EMPTY = {
    "action": "query",
    "language": "en",
    "domain": "groundwater",
    "intent": "rank",
    "metric": "stage_pct",
    "places": [{"level": "district", "name": "Jalgaon", "state": "Maharashtra"}],
    "basin": None,
    "years": [2025],
    "date_from": None,
    "date_to": None,
    "category": "over_exploited",
    "group_by": "unit",
    "limit": 20,
    "message": None,
}


class FakeModel:
    def __init__(self) -> None:
        self.reply: dict | Exception = EMPTY
        self.prompts: list[dict] = []

    def __call__(self, system: str, prompt: str, schema: dict) -> str:
        self.prompts.append(json.loads(prompt))
        if isinstance(self.reply, Exception):
            raise self.reply
        return json.dumps(self.reply)


@pytest.fixture(scope="module")
def path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database = tmp_path_factory.mktemp("api") / "test.db"
    ingest_assessments.load(database)
    return database


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


class FakeTranslator:
    """No model. Offers nothing until a test says otherwise."""

    def __init__(self) -> None:
        self.offered: list[str] = []
        self.reply: str | None = "અનુવાદ"
        self.asked: list[tuple[str, str]] = []

    def languages(self) -> list[str]:
        return self.offered

    def answer(self, text: str, language: str, names) -> str | None:
        self.asked.append((language, text))
        return self.reply


@pytest.fixture
def translator() -> FakeTranslator:
    return FakeTranslator()


@pytest.fixture
def client(
    path: Path, model: FakeModel, translator: FakeTranslator
) -> Iterator[TestClient]:
    engine = db.make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    app.dependency_overrides[db.get_engine] = lambda: engine
    app.dependency_overrides[route.get_generate] = lambda: model
    app.dependency_overrides[route.get_translator] = lambda: translator
    app.dependency_overrides[route.get_web] = lambda: None  # never a live search
    route.reset_state()
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
    engine.dispose()


def ask(client: TestClient, message: str = QUESTION, **extra: str):
    body = {"session_id": SESSION, "message": message} | extra
    return client.post("/api/chat", json=body)


def test_one_question_end_to_end(client: TestClient) -> None:
    response = ask(client)
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "answer" and body["language"] == "en"
    assert "Raver (135.34%), Yawal (109.48%)" in body["text"]
    assert body["chart"]["x"] == ["Raver", "Yawal"]
    assert body["sources"][0]["period"] == "2025 assessment"
    assert body["query"]["plan"]["intent"] == "rank"
    assert "SELECT" in body["query"]["sql"] and body["query"]["row_count"] == 15


def test_table_cells_are_category_keys(client: TestClient, model: FakeModel) -> None:
    model.reply = EMPTY | {"intent": "category_count"}
    body = ask(client, "How many talukas in Jalgaon are over-exploited?").json()
    assert body["chart"]["series"][0]["y"] == ["over_exploited"] * 2


def test_repeat_is_cached_and_follow_up_gets_previous_plan(
    client: TestClient, model: FakeModel
) -> None:
    first = ask(client).json()
    ask(client, "and in 2023?")
    assert model.prompts[-1]["previous_plan"]["years"] == [2025]
    ask(client, "and in 2023?")
    ask(client)
    assert first["type"] == "answer"
    assert len(model.prompts) == 3  # the repeated follow-up came from the cache


def test_cached_answer_survives_model_failure(
    client: TestClient, model: FakeModel
) -> None:
    body = {"message": QUESTION, "session_id": SESSION.replace("3f", "4f")}
    assert client.post("/api/chat", json=body).status_code == 200
    model.reply = LLMError("down")
    body["session_id"] = SESSION.replace("3f", "5f")
    assert client.post("/api/chat", json=body).status_code == 200
    failed = ask(client, "something new")
    assert failed.status_code == 503
    assert failed.json()["error"]["code"] == "LLM_UNAVAILABLE"


def test_refusal_and_clarify_are_200(client: TestClient, model: FakeModel) -> None:
    model.reply = EMPTY | {"action": "refuse", "message": None}
    body = ask(client, "Why is it falling?").json()
    assert body["type"] == "refuse" and len(body["suggestions"]) == 3
    model.reply = EMPTY | {
        "places": [{"level": "unit", "name": "Malegaon", "state": "Maharashtra"}]
    }
    body = ask(client, "Is Malegaon taluka safe?").json()
    assert body["type"] == "clarify" and len(body["suggestions"]) >= 2


def test_beta_language_is_answered_in_english_with_warning(
    client: TestClient,
) -> None:
    body = ask(client, language="gu").json()
    assert body["language"] == "en"
    assert any("Gujarati" in w for w in body["warnings"])


def test_beta_answer_is_translated_above_the_english(
    client: TestClient, model: FakeModel, translator: FakeTranslator
) -> None:
    translator.offered = ["gu"]
    model.reply = EMPTY | {"language": "gu"}
    body = ask(client, language="gu").json()
    first, english = body["text"].split("\n", 1)
    assert body["language"] == "gu" and first == "અનુવાદ"
    assert "Raver (135.34%), Yawal (109.48%)" in english
    assert "not checked by a speaker" in body["warnings"][0]
    assert translator.asked == [("gu", english)]
    assert client.get("/api/catalog").json()["beta_languages"] == ["gu"]


def test_unsafe_translation_leaves_the_english(
    client: TestClient, model: FakeModel, translator: FakeTranslator
) -> None:
    translator.offered, translator.reply = ["gu"], None
    model.reply = EMPTY | {"language": "gu"}
    body = ask(client, language="gu").json()
    assert body["language"] == "en" and "Raver (135.34%)" in body["text"]
    assert "could not be translated" in body["warnings"][0]


def ocean_plan() -> dict:
    return EMPTY | {
        "domain": "ocean",
        "intent": "profile",
        "metric": "temp_c",
        "places": [],
        "basin": "Arabian Sea",
        "years": None,
        "category": None,
        "group_by": None,
    }


def fake_ocean(monkeypatch: pytest.MonkeyPatch, run) -> None:
    module = types.ModuleType("app.features.ocean.service")
    module.run = run
    package = types.ModuleType("app.features.ocean")
    package.service = module
    monkeypatch.setitem(sys.modules, "app.features.ocean", package)
    monkeypatch.setitem(sys.modules, "app.features.ocean.service", module)


def test_ocean_answer_is_passed_through(
    client: TestClient, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    def run(plan, lang, conn) -> dict:
        count = conn.execute("SELECT COUNT(*) FROM argo_profile").fetchone()[0]
        return {
            "status": "answer",
            "text": f"{count} profiles",
            "chart": None,
            "sources": [],
            "warnings": ["offshore"],
        }

    fake_ocean(monkeypatch, run)
    model.reply = ocean_plan()
    body = ask(client, "sea temperature by depth").json()
    assert body["type"] == "answer" and body["text"] == "0 profiles"
    assert body["warnings"] == ["offshore"]


def test_an_ocean_fault_is_an_error_and_not_missing_data(
    client: TestClient,
    model: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def broken_run(plan, lang, conn) -> dict:
        raise RuntimeError("secret detail")

    fake_ocean(monkeypatch, broken_run)
    model.reply = ocean_plan()
    response = ask(client, "sea salinity")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text
    assert "broken_run" in caplog.text and "RuntimeError" in caplog.text
    assert "secret" not in caplog.text and "salinity" not in caplog.text


def test_missing_ocean_tables_are_said_to_be_missing(
    client: TestClient, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    def run(plan, lang, conn) -> dict:
        return conn.execute("SELECT * FROM not_there")

    fake_ocean(monkeypatch, run)
    model.reply = ocean_plan()
    body = ask(client, "sea salinity").json()
    assert body["type"] == "refuse"
    assert "ocean data is not loaded" in body["text"].lower()


def test_the_daily_limit_has_its_own_code(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.dependency_overrides.pop(route.get_generate)
    settings = Settings(_env_file=None, gemini_api_key="x", gemini_model="m")
    monkeypatch.setattr(route, "get_settings", lambda: settings)
    monkeypatch.setattr(route.LLM_PER_DAY, "limit", 0)
    response = ask(client, "a new question")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "DAILY_LIMIT"


@pytest.mark.parametrize(
    "body",
    [
        {"session_id": SESSION, "message": ""},
        {"session_id": SESSION, "message": "x" * 501},
        {"session_id": "nope", "message": "hello"},
        {"session_id": SESSION, "message": "hello", "extra": 1},
        {"session_id": SESSION, "message": "x" * 100_000},
    ],
)
def test_bad_requests(client: TestClient, body: dict) -> None:
    response = client.post("/api/chat", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_eleventh_request_in_a_minute_is_limited(client: TestClient) -> None:
    codes = [ask(client).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]


def test_missing_key_gives_clear_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.dependency_overrides.pop(route.get_generate)
    monkeypatch.setattr(
        route,
        "get_settings",
        lambda: Settings(_env_file=None, gemini_api_key="", gemini_model=""),
    )
    response = ask(client, "a new question")
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["error"]["message"]


def test_unexpected_error_hides_detail(client: TestClient, model: FakeModel) -> None:
    model.reply = RuntimeError("secret detail")
    response = ask(client, "boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text


def test_health_catalog_headers_and_cors(client: TestClient) -> None:
    health = client.get("/health")
    assert health.json()["status"] == "ok" and health.json()["database"] is True
    assert health.headers["x-content-type-options"] == "nosniff"
    catalog = client.get("/api/catalog").json()
    assert catalog["languages"] == ["en", "hi", "mr"]
    assert catalog["years"] == [2023, 2024, 2025]
    assert catalog["states"] == ["Maharashtra"] and catalog["basins"] == []
    allowed = client.get("/health", headers={"Origin": "http://localhost:5173"})
    other = client.get("/health", headers={"Origin": "http://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in other.headers
    assert client.get("/nope").json()["error"]["code"] == "NOT_FOUND"
