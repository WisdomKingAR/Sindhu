"""The voice routes. The recording and its text are never stored or logged."""

from functools import lru_cache, partial
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core import models
from app.core.db import public_settings
from app.core.ratelimit import SlidingWindow
from app.features.chat.errors import ApiError
from app.features.planner.words import spoken_years
from app.features.voice.audio import MAX_SECONDS, BadAudio, is_silent, read_wav
from app.features.voice.recognizer import (
    BETA_LANGUAGES,
    LANGUAGES,
    Recognizer,
    Transcribe,
    Unavailable,
    load_model,
)

TRANSCRIBE_PATH = "/api/voice/transcribe"
PER_MINUTE = SlidingWindow(limit=10, seconds=60)
NOT_AVAILABLE = "Voice input is not available. Type the question."

router = APIRouter()


@lru_cache
def get_recognizer() -> Recognizer:
    settings = public_settings()
    load = partial(load_model, decoding=settings.voice_decoding)

    def make_room(*args: object) -> Transcribe:
        models.free("speech")  # both together do not fit in memory
        return load(*args)

    recognizer = Recognizer(enabled=settings.voice_input, load=make_room)
    models.register("voice", recognizer.release)
    return recognizer


RecognizerDep = Annotated[Recognizer, Depends(get_recognizer)]


def limit_requests(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not PER_MINUTE.allow(address):
        raise ApiError("RATE_LIMITED", "Too many recordings. Wait a minute.")


async def read_body(request: Request) -> bytes:
    """main.py has already refused anything over audio.MAX_AUDIO_BYTES."""
    kind = request.headers.get("content-type", "").split(";")[0].strip()
    if kind != "audio/wav":
        raise ApiError("VALIDATION_ERROR", "Send the recording as audio/wav.")
    return await request.body()


@router.get("/api/voice")
def capabilities(recognizer: RecognizerDep) -> dict:
    """The page shows a microphone only for the languages listed here."""
    ready = recognizer.ready()
    return {
        "languages": list(LANGUAGES) if ready else [],
        "beta_languages": list(BETA_LANGUAGES) if ready else [],
        "max_seconds": MAX_SECONDS,
    }


@router.post(TRANSCRIBE_PATH, dependencies=[Depends(limit_requests)])
def transcribe(
    response: Response,
    recognizer: RecognizerDep,
    body: Annotated[bytes, Depends(read_body)],
    language: str = "",
) -> dict:
    if language not in LANGUAGES + BETA_LANGUAGES:
        raise ApiError("VALIDATION_ERROR", "Voice input does not take that language.")
    try:
        pcm = read_wav(body)
    except BadAudio as error:
        raise ApiError("VALIDATION_ERROR", str(error)) from None
    try:
        text = (
            "" if is_silent(pcm) else spoken_years(recognizer.transcribe(pcm, language))
        )
    except Unavailable:
        raise ApiError("VOICE_UNAVAILABLE", NOT_AVAILABLE) from None
    response.headers["Cache-Control"] = "no-store"
    return {"language": language, "text": text}
