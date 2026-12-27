"""The Decisions API caller, checked against a fake transport. No network."""

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from app.core import llm
from app.core.config import Settings

KEY = "test-value-not-a-key"
QUESTION = "a private question"
QUESTIONS = {
    "colour": {
        "type": "choice",
        "instructions": "Which colour?",
        "criteria": {"red": "", "blue": "the sky"},
    }
}
GOOD = {
    "type": "choice",
    "choice": "blue",
    "confidence": 0.9,
    "probabilities": {"red": 0.1, "blue": 0.9},
}


@pytest.fixture
def ask(monkeypatch: pytest.MonkeyPatch) -> Callable:
    def run(handler: Callable[[httpx.Request], httpx.Response]) -> dict:
        run.sent = []

        def record(request: httpx.Request) -> httpx.Response:
            run.sent.append(request)
            return handler(request)

        settings = Settings(
            _env_file=None,
            gemini_api_key=KEY,
            gemini_model="other",
            gemini_decision_model="decision-from-settings",
        )
        client = llm.make_client(
            KEY, httpx.Client(transport=httpx.MockTransport(record))
        )
        monkeypatch.setattr(llm, "get_settings", lambda: settings)
        monkeypatch.setattr(llm, "get_client", lambda: client)
        return llm.decide(QUESTION, QUESTIONS)

    return run


def answer(**change: object) -> httpx.Response:
    return httpx.Response(200, json={"answers": {"colour": GOOD | change}})


def test_request_and_reply(ask: Callable) -> None:
    got = ask(lambda _: answer())
    assert got["colour"].choice == "blue"
    assert got["colour"].probabilities == {"red": 0.1, "blue": 0.9}
    request = ask.sent[0]
    assert request.url.path == "/v1beta/decisions"
    assert json.loads(request.content) == {
        "model": "decision-from-settings",
        "input": QUESTION,
        "questions": QUESTIONS,
    }
    assert request.extensions["timeout"]["read"] == llm.DECISION_TIMEOUT_SECONDS
    assert KEY not in str(request.url)


@pytest.mark.parametrize("code", [400, 401, 429, 500, 503])
def test_api_errors_become_llm_error_after_one_call(ask: Callable, code: int) -> None:
    body = {"error": {"message": f"bad {QUESTION} {KEY}", "code": "x"}}
    with pytest.raises(llm.LLMError) as caught:
        ask(lambda _: httpx.Response(code, json=body))
    assert len(ask.sent) == 1
    assert QUESTION not in str(caught.value)
    assert KEY not in str(caught.value)


def test_timeout_becomes_llm_error(ask: Callable) -> None:
    def slow(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(llm.LLMError):
        ask(slow)
    assert len(ask.sent) == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={}),
        httpx.Response(200, json={"answers": {}}),
        httpx.Response(200, json={"answers": {"colour": {"type": "noul", "noul": 1}}}),
        answer(choice="green"),
        answer(probabilities=None),
    ],
)
def test_an_incomplete_reply_is_an_error(
    ask: Callable, response: httpx.Response
) -> None:
    with pytest.raises(llm.LLMError):
        ask(lambda _: response)


def test_nothing_private_is_logged(
    ask: Callable, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    ask(lambda _: answer())
    with pytest.raises(llm.LLMError):
        ask(lambda _: httpx.Response(500, json={"error": {"message": QUESTION}}))
    assert QUESTION not in caplog.text
    assert KEY not in caplog.text
