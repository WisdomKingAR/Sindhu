"""The read aloud routes. The text and the audio are never stored or logged."""

from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.core import models
from app.core.db import public_settings
from app.core.ratelimit import SlidingWindow
from app.features.chat.errors import ApiError
from app.features.speech.service import Busy, Speaker, TooLong, Unavailable
from app.features.speech.text import LANGUAGES, Unspeakable

SPEECH_PATH = "/api/speech"
MAX_CHARS = 600  # of the answer as written
PER_MINUTE = SlidingWindow(limit=5, seconds=60)
NOT_AVAILABLE = "Read aloud is not available."
TOO_LONG = "This answer is too long to read aloud."

router = APIRouter()


@lru_cache
def get_speaker() -> Speaker:
    speaker = Speaker(
        enabled=public_settings().speech_output,
        # The other models are loaded again when next needed.
        before_load=lambda: models.free("voice", "translate"),
    )
    models.register("speech", speaker.release)
    return speaker


SpeakerDep = Annotated[Speaker, Depends(get_speaker)]


class SpeechRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Literal["en", "hi", "mr", "gu", "kn", "kok", "ml"]
    text: str = Field(min_length=1, max_length=MAX_CHARS)


def limit_requests(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not PER_MINUTE.allow(address):
        raise ApiError("RATE_LIMITED", "Too many requests to read aloud. Wait.")


@router.get(SPEECH_PATH)
def capabilities(speaker: SpeakerDep) -> dict:
    """The page shows the button only for the languages listed here."""
    return {
        "languages": list(LANGUAGES) if speaker.ready() else [],
        "max_chars": MAX_CHARS,
    }


@router.post(SPEECH_PATH, dependencies=[Depends(limit_requests)])
def speak(body: SpeechRequest, speaker: SpeakerDep) -> Response:
    try:
        audio = speaker.say(body.text, body.language)
    except Unspeakable:
        raise ApiError("VALIDATION_ERROR", "This cannot be read aloud.") from None
    except TooLong:
        raise ApiError("VALIDATION_ERROR", TOO_LONG) from None
    except Busy:
        raise ApiError("RATE_LIMITED", "Another answer is being read.") from None
    except Unavailable:
        raise ApiError("SPEECH_UNAVAILABLE", NOT_AVAILABLE) from None
    return Response(
        audio, media_type="audio/wav", headers={"Cache-Control": "no-store"}
    )
