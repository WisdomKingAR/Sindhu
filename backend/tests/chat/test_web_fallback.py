"""The web fallback through the API, with a fake decision model and a fake search."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fakes import FakeDecide
from fastapi.testclient import TestClient

from app.core import db
from app.core.config import Settings
from app.features.chat import route, service
from app.features.web import service as web
from app.main import app
from ingest import ingest_assessments

SESSION = "3f0c8a52-3b6e-4a7e-9a57-0d1f6c2b9e11"
QUESTION = "How much rain fell in Latur district?"


class FakeSearch:
    def __init__(self) -> None:
        self.asked: list[list[dict]] = []
        self.fails = False
        self.open_connections: list[int] = []
        self.engine = None

    def __call__(self, messages: list[dict]) -> dict:
        self.asked.append(messages)
        self.open_connections.append(self.engine.pool.checkedout())
        if self.fails:
            raise RuntimeError("secret detail")
        results = [{"title": "Rain", "url": "https://a.example/rain"}]
        return {
            "content": "About 700 mm.",
            "executed_tools": [
                {"type": "browser_search", "search_results": {"results": results}}
            ],
        }


@pytest.fixture(scope="module")
def path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database = tmp_path_factory.mktemp("web") / "test.db"
    ingest_assessments.load(database)
    return database


@pytest.fixture
def search() -> FakeSearch:
    return FakeSearch()


@pytest.fixture
def decide() -> FakeDecide:
    return FakeDecide(request="other_data")


@pytest.fixture
def client(path: Path, search: FakeSearch, decide: FakeDecide) -> Iterator[TestClient]:
    engine = db.make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    search.engine = engine
    app.dependency_overrides[db.get_engine] = lambda: engine
    app.dependency_overrides[route.get_generate] = lambda: None
    app.dependency_overrides[route.get_decide] = lambda: decide
    app.dependency_overrides[route.get_web] = lambda: search
    route.reset_state()
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
    engine.dispose()


def ask(client: TestClient, message: str = QUESTION, **extra: str):
    body = {"session_id": SESSION, "message": message} | extra
    return client.post("/api/chat", json=body)


def test_a_web_answer_sits_beside_the_refusal(
    client: TestClient, search: FakeSearch
) -> None:
    body = ask(client).json()
    assert body["type"] == "refuse" and body["sources"] == []
    assert body["web"]["text"] == "About 700 mm."
    assert body["web"]["links"] == [{"title": "Rain", "url": "https://a.example/rain"}]
    ours = body["web"]["ours"]
    assert "Latur" in ours and "%" in ours and "https://" in ours and "2025" in ours
    assert search.open_connections == [0]  # the database was closed first
    sent = json.loads(search.asked[0][1]["content"])
    assert sent["question"] == QUESTION and "%" in sent["our_data"][0]


def test_no_district_means_no_line_of_ours(
    client: TestClient, search: FakeSearch
) -> None:
    assert ask(client, "How much rain fell?").json()["web"]["ours"] is None
    assert "our_data" not in json.loads(search.asked[0][1]["content"])


@pytest.mark.parametrize("language", ["hi", "mr"])
def test_our_line_is_in_the_language(client: TestClient, language: str) -> None:
    ours = ask(client, language=language).json()["web"]["ours"]
    assert not ours.isascii()


def test_off_and_failed_replies_are_the_same_bytes(
    client: TestClient, search: FakeSearch
) -> None:
    search.fails = True
    failed = ask(client)
    assert len(search.asked) == 1 and failed.status_code == 200
    route.reset_state()
    app.dependency_overrides[route.get_web] = lambda: None
    off = ask(client)
    assert failed.content == off.content and "web" not in off.json()


@pytest.mark.parametrize(
    "request_pick",
    [
        "forecast",
        "cause",
        "depth",
        "advice",
        "outside",
        "other_sea",
        "unrelated",
        "data",
        {"other_data": 0.75, "forecast": 0.1, "advice": 0.1, "unrelated": 0.05},
    ],
)
def test_only_other_data_without_doubt_searches(
    client: TestClient, search: FakeSearch, decide: FakeDecide, request_pick: object
) -> None:
    decide.picks["request"] = request_pick
    assert "web" not in ask(client).json()
    assert search.asked == []


def test_beta_languages_do_not_search(client: TestClient, search: FakeSearch) -> None:
    assert "web" not in ask(client, language="gu").json()
    assert search.asked == []


def test_web_text_is_neither_cached_nor_kept(
    client: TestClient, search: FakeSearch
) -> None:
    assert "web" in ask(client).json() and "web" in ask(client).json()
    assert len(search.asked) == 2  # asked again, so nothing was cached
    assert service.sessions.get(SESSION) is None
    third = ask(client)  # over the per minute limit: the plain refusal, never a 429
    assert third.status_code == 200 and "web" not in third.json()
    web.reset()


@pytest.mark.parametrize(
    ("values", "on"),
    [
        ({"web_fallback": True, "web_api_key": "k"}, True),
        ({"web_fallback": False, "web_api_key": "k"}, False),
        ({"web_fallback": True, "web_api_key": ""}, False),
    ],
)
def test_the_search_needs_the_flag_and_a_key(
    monkeypatch: pytest.MonkeyPatch, values: dict, on: bool
) -> None:
    settings = Settings(_env_file=None, gemini_api_key="x", gemini_model="m", **values)
    monkeypatch.setattr(route, "get_settings", lambda: settings)
    assert (route.get_web() is not None) is on
