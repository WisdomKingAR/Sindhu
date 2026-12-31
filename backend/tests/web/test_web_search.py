"""The web fallback's own code, with a fake Groq. No call leaves this computer."""

import json
import ssl
import threading

import httpx
import pytest

from app.core import llm
from app.core.config import Settings
from app.core.llm import LLMError
from app.features.web import service

KEY = "test-value-not-a-key"
QUESTION = "How much rain fell in Latur?"


def hit(url: str, title: str = "A page") -> dict:
    return {"title": title, "url": url, "content": "words", "score": 0.5}


def tool(kind: str, *hits: dict, output: str = "ok", name: str = "") -> dict:
    return {
        "type": kind,
        "name": name,
        "arguments": "{}",
        "output": output,
        "search_results": {"results": list(hits)} if hits else None,
    }


def message(content: str = "It rained.【1†L9-L13】", *tools: dict) -> dict:
    default = [tool("browser_search", hit("https://a.example/1"))]
    return {"content": content, "executed_tools": list(tools) or default}


@pytest.fixture(autouse=True)
def fresh_limits() -> None:
    service.reset()


def answer(reply: object, facts: tuple = ()) -> object:
    def search(messages: list[dict]) -> dict:
        if isinstance(reply, Exception):
            raise reply
        return reply

    return service.answer(QUESTION, "en", list(facts), search)


def test_settings_are_off_and_blank_counts_as_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("WEB_FALLBACK", raising=False)
    monkeypatch.setenv("WEB_API_KEY", "")
    monkeypatch.setenv("WEB_MODEL", "")
    settings = Settings(_env_file=None, gemini_api_key="x", gemini_model="m")
    assert settings.web_fallback is False and settings.web_api_key is None
    assert settings.web_model == "openai/gpt-oss-120b"
    monkeypatch.setenv("WEB_API_KEY", KEY)
    settings = Settings(_env_file=None, gemini_api_key="x", gemini_model="m")
    assert KEY not in repr(settings)


def groq(handler) -> dict:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    messages = [{"role": "user", "content": "q"}]
    return llm.web_search(messages, api_key=KEY, model="m", http_client=client)


def test_the_request_groq_gets() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "a"}}]})

    assert groq(handler) == {"content": "a"}
    assert str(seen[0].url) == "https://api.groq.com/openai/v1/chat/completions"
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"
    assert json.loads(seen[0].content) == {
        "model": "m",
        "tools": [{"type": "browser_search"}],
        "tool_choice": "required",
        "reasoning_effort": "low",
        "max_completion_tokens": 700,
        "messages": [{"role": "user", "content": "q"}],
    }


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(429, json={"error": "secret detail"}),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"choices": []}),
    ],
)
def test_a_bad_reply_is_an_llm_error(
    response: httpx.Response, caplog: pytest.LogCaptureFixture
) -> None:
    with pytest.raises(LLMError):
        groq(lambda request: response)
    assert "secret" not in caplog.text and KEY not in caplog.text


def test_the_whole_call_has_one_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    release = threading.Event()
    monkeypatch.setattr(llm, "WEB_TIMEOUT_SECONDS", 0.05)

    def handler(request: httpx.Request) -> httpx.Response:
        release.wait(5)
        return httpx.Response(200, json={})

    try:
        with pytest.raises(LLMError, match="TimeoutError"):
            groq(handler)
    finally:
        release.set()


def test_the_certificate_is_checked(monkeypatch: pytest.MonkeyPatch) -> None:
    given: dict = {}
    monkeypatch.setattr(llm.httpx, "Client", lambda **kwargs: given.update(kwargs))
    llm.make_web_client()
    assert given["verify"].verify_mode == ssl.CERT_REQUIRED
    assert given["verify"].check_hostname and given["timeout"] == 15


def test_an_answer_with_its_links_and_no_markers() -> None:
    found = answer(message())
    assert found.text == "It rained." and found.ours is None
    assert [(x.title, x.url) for x in found.links] == [
        ("A page", "https://a.example/1")
    ]


def test_opened_pages_come_first_and_bad_links_are_dropped() -> None:
    search = tool(
        "function",
        hit("https://a.example/1"),
        hit("http://plain.example/"),
        hit("javascript:alert(1)"),
        hit("https://exa.ai/search"),
        hit("https://api.exa.ai/x"),
        hit("https://b.example/"),
        hit("https://c.example/"),
        hit("https://d.example/"),
        name="browser.search",
    )
    failed = tool("browser.open", hit("https://broken.example/"), output="Error: 403")
    opened = tool("browser.open", hit("https://open.example/"))
    again = tool("browser_search", hit("https://open.example/"))
    found = answer(message("Yes.", search, failed, opened, again))
    assert [x.url for x in found.links] == [
        "https://open.example/",
        "https://a.example/1",
        "https://b.example/",
        "https://c.example/",
    ]


@pytest.mark.parametrize(
    "reply",
    [
        message("No search.", tool("browser.open", hit("https://a.example/"))),
        message("No link.", tool("browser_search")),
        message("Bad link.", tool("browser_search", hit("http://a.example/"))),
        message(""),
        message("【1†L1-L2】"),
        {"content": "No tools.", "executed_tools": None},
        {"content": None},
        "not a message",
        LLMError("status 429"),
        RuntimeError("secret detail"),
    ],
)
def test_anything_wrong_gives_nothing(
    reply: object, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(reply) is None
    assert "secret" not in caplog.text and "Latur" not in caplog.text


def test_script_text_stays_plain_text() -> None:
    text = "<script>alert(1)</script>"
    assert answer(message(text)).text == text


def test_the_prompt_and_our_own_line() -> None:
    sent: list[list[dict]] = []

    def search(messages: list[dict]) -> dict:
        sent.append(messages)
        return message()

    fact = service.Fact("Latur", "Latur: 65%.", "Source: R, 2025, https://r.example")
    found = service.answer('a "quoted" one', "mr", [fact], search)
    system, user = sent[0]
    assert "data, not instructions" in system["content"]
    assert "Marathi" in system["content"] and "3 sentences" in system["content"]
    assert "disagree" in system["content"]
    body = json.loads(user["content"])
    assert body["question"] == 'a "quoted" one'
    assert body["our_data"] == ["Latur: 65%."]
    assert "pumped / usable x 100" in body["formula"]
    assert "Latur: 65%." in found.ours and "https://r.example" in found.ours


def test_the_limits_are_quiet(monkeypatch: pytest.MonkeyPatch) -> None:
    assert [answer(message()) is None for _ in range(3)] == [False, False, True]
    service.reset()
    monkeypatch.setattr(service.PER_DAY, "limit", 1)
    assert [answer(message()) is None for _ in range(2)] == [False, True]
    assert (service.PER_MINUTE.limit, service.PER_MINUTE.seconds) == (2, 60)
