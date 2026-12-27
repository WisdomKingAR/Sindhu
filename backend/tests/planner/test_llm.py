"""The Gemini caller, checked against a fake transport. No request leaves the laptop."""

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from app.core import llm
from app.core.config import Settings

KEY = "test-value-not-a-key"
QUESTION = "a private question"


def reply(status: str = "completed", text: str = "{}") -> httpx.Response:
    step = {"type": "model_output", "content": [{"type": "text", "text": text}]}
    return httpx.Response(200, json={"id": "i", "status": status, "steps": [step]})


@pytest.fixture
def ask(monkeypatch: pytest.MonkeyPatch) -> Callable[..., tuple[str, list]]:
    def run(handler: Callable[[httpx.Request], httpx.Response]) -> tuple[str, list]:
        sent: list[httpx.Request] = []

        def record(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return handler(request)

        settings = Settings(
            _env_file=None, gemini_api_key=KEY, gemini_model="model-from-settings"
        )
        http = httpx.Client(transport=httpx.MockTransport(record))
        client = llm.make_client(KEY, http)
        monkeypatch.setattr(llm, "get_settings", lambda: settings)
        monkeypatch.setattr(llm, "get_client", lambda: client)
        run.sent = sent
        return llm.generate_json("rules", QUESTION, {"type": "object"}), sent

    return run


def test_request_body(ask: Callable) -> None:
    text, sent = ask(lambda _: reply(text='{"a": 1}'))
    body = json.loads(sent[0].content)
    assert text == '{"a": 1}'
    assert body["model"] == "model-from-settings"
    assert body["store"] is False
    assert body["system_instruction"] == "rules"
    assert body["input"] == QUESTION
    assert body["response_format"] == {
        "type": "text",
        "mime_type": "application/json",
        "schema": {"type": "object"},
    }
    assert sent[0].extensions["timeout"]["read"] == 20
    assert KEY not in str(sent[0].url)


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


@pytest.mark.parametrize("status", ["failed", "incomplete", "requires_continuation"])
def test_unfinished_reply_is_an_error(ask: Callable, status: str) -> None:
    with pytest.raises(llm.LLMError):
        ask(lambda _: reply(status=status, text='{"a"'))


def test_nothing_private_is_logged(
    ask: Callable, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    ask(lambda _: reply())
    with pytest.raises(llm.LLMError):
        ask(lambda _: httpx.Response(500, json={"error": {"message": QUESTION}}))
    assert QUESTION not in caplog.text
    assert KEY not in caplog.text
