"""The only file that calls a hosted model: Gemini, and Groq for the web fallback.

generate_json() has a text model write JSON, which the caller must check.
decide() has the decision model pick one option for each question.
web_search() has a Groq model search the web and reply in its own words.
Each makes one call, never retries, and turns every failure into LLMError.
"""

import logging
import ssl
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from functools import lru_cache
from typing import NamedTuple

import httpx
from google import genai
from google.genai import types
from google.genai._interactions import APIError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20
DECISION_TIMEOUT_SECONDS = 10  # it usually answers in about a second
# Some models think at "high" by default, which is slow. "low" is accepted by every
# Gemini text model in the thinking guide (read 27 Dec 2026).
THINKING_LEVEL = "low"

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
WEB_TIMEOUT_SECONDS = 15  # for the whole call, not for each read
WEB_MAX_TOKENS = 700
# A thread is how the whole call gets one deadline: httpx only times each step.
_web_calls = ThreadPoolExecutor(max_workers=2, thread_name_prefix="web")


class LLMError(Exception):
    """A model could not be reached, refused the call, or did not finish."""


class Choice(NamedTuple):
    """One answer from the decision model."""

    choice: str
    confidence: float  # the chance of the winning option, 0 to 1
    probabilities: dict[str, float]  # every option, adding up to 1


def make_client(api_key: str, http_client: httpx.Client | None = None) -> genai.Client:
    """Build a client. Tests pass an http_client that never touches the network."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            api_version="v1beta",  # the Decisions API is only there
            timeout=TIMEOUT_SECONDS * 1000,  # milliseconds here, seconds in create()
            # The SDK retries by default, which could multiply the 20 s wait.
            retry_options=types.HttpRetryOptions(attempts=1),
            httpx_client=http_client,
        ),
    )


@lru_cache
def get_client() -> genai.Client:
    return make_client(get_settings().gemini_api_key.get_secret_value())


def generate_json(system: str, prompt: str, schema: dict) -> str:
    """Ask for JSON that follows `schema` and return the raw text."""
    try:
        interaction = get_client().interactions.create(
            model=get_settings().gemini_model,
            system_instruction=system,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
            generation_config={"thinking_level": THINKING_LEVEL},
            store=False,  # Google keeps interactions by default
            automatic_continuation=False,
            timeout=TIMEOUT_SECONDS,
        )
    except APIError as error:
        # The error body can repeat the question, so only its kind is kept.
        kind = type(error).__name__
        logger.warning("Gemini call failed: %s", kind)
        raise LLMError(kind) from None
    if interaction.status != "completed":
        logger.warning("Gemini reply not finished: %s", interaction.status)
        raise LLMError(f"reply status {interaction.status}")
    return interaction.output_text or ""


def decide(text: str, questions: dict[str, dict]) -> dict[str, Choice]:
    """Put every question to the decision model in one request.

    The Decisions API has no `store` switch. The docs do not say how long text is
    kept, and on the free tier Google may use it to improve its products.
    """
    try:
        reply = get_client().decisions.create(
            model=get_settings().gemini_decision_model,
            input=text,
            questions=questions,
            timeout=DECISION_TIMEOUT_SECONDS,
        )
    except APIError as error:
        kind = type(error).__name__
        logger.warning("Decision call failed: %s", kind)
        raise LLMError(kind) from None
    answers = reply.answers or {}
    found = {}
    for name, question in questions.items():
        answer = answers.get(name)
        options = set(question["criteria"])
        chances = getattr(answer, "probabilities", None)
        picked = getattr(answer, "choice", None)
        # The SDK does not check the reply against the options, so we do.
        if picked not in options or not chances or not set(chances) <= options:
            logger.warning("Decision reply was incomplete")
            raise LLMError("incomplete decision reply")
        every = {option: chances.get(option, 0.0) for option in options}
        found[name] = Choice(picked, every[picked], every)
    return found


def make_web_client() -> httpx.Client:
    # The system's certificates: an antivirus may re-sign TLS on this computer.
    return httpx.Client(
        verify=ssl.create_default_context(), timeout=WEB_TIMEOUT_SECONDS
    )


def web_search(
    messages: list[dict],
    *,
    api_key: str,
    model: str,
    http_client: httpx.Client | None = None,
) -> dict:
    """One Groq reply that had to use web search: its message, unchecked.

    Tests pass an http_client that never touches the network.
    """
    body = {
        "model": model,
        "tools": [{"type": "browser_search"}],
        "tool_choice": "required",
        "reasoning_effort": "low",
        "max_completion_tokens": WEB_MAX_TOKENS,
        "messages": messages,
    }

    def post() -> httpx.Response:
        opened = nullcontext(http_client) if http_client else make_web_client()
        with opened as client:
            headers = {"Authorization": f"Bearer {api_key}"}
            return client.post(GROQ_URL, json=body, headers=headers)

    call = None
    try:
        call = _web_calls.submit(post)
        response = call.result(timeout=WEB_TIMEOUT_SECONDS)
        if response.status_code != 200:
            kind = f"status {response.status_code}"
        else:
            return response.json()["choices"][0]["message"]
    except Exception as error:  # noqa: BLE001
        kind = type(error).__name__
        if call:  # a call still waiting must not send the question later
            call.cancel()
    # Only the kind: the error body and the request hold the question and the key.
    logger.warning("Web search call failed: %s", kind)
    raise LLMError(kind)
