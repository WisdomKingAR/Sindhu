"""The HTTP routes. They parse, call and return."""

from functools import lru_cache, partial
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import ValidationError
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core import llm, local_llm, models
from app.core.config import get_settings
from app.core.db import get_engine, public_settings
from app.core.ratelimit import SlidingWindow
from app.core.schema import ChatRequest
from app.features.answer.templates import CHECKED
from app.features.chat import queries, service
from app.features.chat.errors import ApiError
from app.features.chat.shapes import Reply
from app.features.groundwater.queries import held_years
from app.features.planner.decision import Decide
from app.features.planner.planner import Generate
from app.features.translate.service import Translator
from app.features.web import service as web

PER_MINUTE = SlidingWindow(limit=10, seconds=60)
LLM_PER_DAY = SlidingWindow(limit=500, seconds=24 * 60 * 60)
NO_KEY = "The Gemini key is not set. Add GEMINI_API_KEY and GEMINI_MODEL to .env."

router = APIRouter()
EngineDep = Annotated[Engine, Depends(get_engine)]


def reset_state() -> None:
    """Forget sessions, cached answers and counts. Used by tests."""
    for store in (service.sessions, service.answers, PER_MINUTE, LLM_PER_DAY):
        store.clear()
    web.reset()


def key_is_set() -> bool:
    try:
        get_settings()
    except ValidationError:
        return False
    return True


def _check_model_use() -> None:
    if not key_is_set():
        raise ApiError("LLM_UNAVAILABLE", NO_KEY)
    if not LLM_PER_DAY.allow("all"):
        raise ApiError("DAILY_LIMIT", "The daily question limit is reached.")


def _call_model(system: str, prompt: str, schema: dict) -> str:
    _check_model_use()
    return llm.generate_json(system, prompt, schema)


def _call_decisions(text: str, questions: dict) -> dict[str, llm.Choice]:
    _check_model_use()
    return llm.decide(text, questions)


def get_generate() -> Generate | None:
    """The text model, only when PLANNER=generate."""
    if key_is_set() and get_settings().planner == "generate":
        return _call_model
    return None


def get_decide() -> Decide:
    if key_is_set() and get_settings().planner == "local":
        # The hosted model, behind the local one, still counts against the limits.
        return partial(local_llm.decide, hosted=_call_decisions)
    return _call_decisions


def get_web() -> web.Search | None:
    """The web search, only when it is switched on and has its key."""
    if not key_is_set():
        return None
    settings = get_settings()
    if not settings.web_fallback or not settings.web_api_key:
        return None
    return partial(
        llm.web_search,
        api_key=settings.web_api_key.get_secret_value(),
        model=settings.web_model,
    )


@lru_cache
def get_translator() -> Translator:
    translator = Translator(enabled=public_settings().translation)
    models.register("translate", translator.release)
    return translator


TranslatorDep = Annotated[Translator, Depends(get_translator)]


def limit_requests(request: Request) -> None:
    address = request.client.host if request.client else "unknown"
    if not PER_MINUTE.allow(address):
        raise ApiError("RATE_LIMITED", "Too many questions. Wait a minute.")


@router.post("/api/chat", dependencies=[Depends(limit_requests)])
def chat(
    body: ChatRequest,
    engine: EngineDep,
    generate: Annotated[Generate | None, Depends(get_generate)],
    decide: Annotated[Decide, Depends(get_decide)],
    translator: TranslatorDep,
    search: Annotated[web.Search | None, Depends(get_web)],
) -> Reply:
    try:
        return service.reply_to(body, engine, generate, decide, translator, search)
    except llm.LLMError:
        raise ApiError(
            "LLM_UNAVAILABLE", "The language model is not reachable. Try again."
        ) from None


@router.get("/api/catalog")
def catalog(engine: EngineDep, translator: TranslatorDep) -> dict:
    with engine.connect() as connection:
        basins, date_range = queries.ocean_coverage(connection)
        return {
            "states": queries.states(connection),
            "years": held_years(connection),
            "basins": basins,
            "date_range": date_range,
            "languages": list(CHECKED),
            "beta_languages": translator.languages(),
        }


@router.get("/health")
def health(engine: EngineDep) -> dict:
    try:
        with engine.connect() as connection:
            database = bool(queries.states(connection))
    except SQLAlchemyError:
        database = False
    return {"status": "ok", "database": database, "llm_configured": key_is_set()}
