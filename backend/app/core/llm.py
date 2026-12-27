"""The only file that calls Gemini.

It sends one question, gets JSON text back, and turns every failure into LLMError.
Checking the JSON is the caller's job.
"""

import logging
from functools import lru_cache

import httpx
from google import genai
from google.genai import types
from google.genai._interactions import APIError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20
# Some models think at "high" by default, which is slow. "low" is accepted by every
# Gemini text model in the thinking guide (read 27 Dec 2026).
THINKING_LEVEL = "low"


class LLMError(Exception):
    """Gemini could not be reached, refused the call, or did not finish."""


def make_client(api_key: str, http_client: httpx.Client | None = None) -> genai.Client:
    """Build a client. Tests pass an http_client that never touches the network."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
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
