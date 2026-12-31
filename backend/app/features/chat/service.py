"""The steps of one question: plan it, run it, shape the reply."""

import logging
import sqlite3
import uuid
from dataclasses import dataclass

from sqlalchemy import Connection, Engine

from app.core.cache import LruCache
from app.core.db import data_version
from app.core.schema import ChatRequest, QueryInfo, QueryPlan, Source
from app.features.answer.templates import CHECKED, say
from app.features.chat.shapes import CellChart, Reply
from app.features.estimate import service as estimates
from app.features.groundwater.executor import execute
from app.features.levels import service as levels
from app.features.places.matcher import PlaceIndex
from app.features.places.native import with_english_names
from app.features.places.queries import load_aliases
from app.features.planner.decision import Decide
from app.features.planner.planner import Generate, PlanResult, make_plan
from app.features.planner.prompt import PROMPT_VERSION
from app.features.planner.words import script_language
from app.features.translate.service import Translator
from app.features.web import service as web

logger = logging.getLogger(__name__)

LANGUAGE_NAMES = {
    "gu": "Gujarati",
    "kn": "Kannada",
    "kok": "Konkani",
    "ml": "Malayalam",
}


@dataclass(frozen=True)
class Turn:
    """What the next message can build on."""

    plan: QueryPlan
    asked: int | None = None  # we asked which place this one in plan.places is


# The last turn per session, and answers already given.
sessions: LruCache[Turn | None] = LruCache(1000)
answers: LruCache[tuple[Reply, QueryPlan]] = LruCache(500)


def reply_to(
    request: ChatRequest,
    engine: Engine,
    generate: Generate | None,
    decide: Decide | None = None,
    translator: Translator | None = None,
    search: web.Search | None = None,
) -> Reply:
    """`generate` is used when it is given, otherwise `decide` (see route.py).

    `search` is the web fallback, or None when it is off.
    """
    session = str(request.session_id)
    last = sessions.get(session)
    with engine.connect() as connection:
        key = (
            " ".join(request.message.casefold().split()),
            request.language,
            (last.plan.model_dump_json(), last.asked) if last else None,
            PROMPT_VERSION,
            data_version(connection),
        )
        cached = answers.get(key)
        if cached:
            sessions.put(session, Turn(cached[1]))
            return cached[0]

        index = PlaceIndex(load_aliases(connection))
        planned = make_plan(
            _readable(request, index),
            index,
            request.language,
            last.plan if last else None,
            generate,
            decide,
            last.asked if last else None,
        )
        reply = _run(planned, connection)
        if planned.plan.action == "query" and planned.plan.language not in CHECKED:
            reply = _in_beta(reply, planned.plan.language, index, translator)
        facts = None  # None: no web answer for this one
        if search and web.wanted(planned):
            language = planned.plan.language
            facts = web.district_facts(request.message, index, language, connection)
    # Outside the block: a slow web call must not hold the database open.
    if facts is not None:
        found = web.answer(request.message, planned.plan.language, facts, search)
        if found:
            reply = reply.model_copy(update={"web": found})
    logger.info("intent=%s type=%s", planned.plan.intent, reply.type)
    sessions.put(session, _next_turn(planned))
    # An estimate expires with its month, so it is not kept.
    if reply.type == "answer" and not planned.plan.estimate:
        answers.put(key, (reply, planned.plan))
    return reply


def _readable(request: ChatRequest, index: PlaceIndex) -> str:
    """The question with place names the planner can read. Only the names change."""
    spoken = script_language(request.message)  # None for Devanagari and Latin
    if spoken is None:
        return request.message
    return with_english_names(index, request.message, spoken) or request.message


def _in_beta(
    reply: Reply, language: str, index: PlaceIndex, translator: Translator | None
) -> Reply:
    """The English reply in a beta language, above the English, if that is safe.

    Figures and place names are hidden from the translator (translate/).
    """
    name = LANGUAGE_NAMES[language]
    translated = None
    if translator and language in translator.languages():
        names = {row.canonical for _, row in index.rows} | {"Arabian Sea"}
        translated = translator.answer(reply.text, language, names)
        note = f"This could not be translated into {name} safely, so it is in English."
    else:
        note = f"{name} is not available yet, so this is in English."
    if translated is None:
        return reply.model_copy(update={"warnings": [note, *reply.warnings]})
    note = (
        f"Machine translated into {name} and not checked by a speaker."
        " The English below is the answer."
    )
    return reply.model_copy(
        update={
            "text": f"{translated}\n{reply.text}",
            "language": language,
            "warnings": [note, *reply.warnings],
        }
    )


def _next_turn(planned: PlanResult) -> Turn | None:
    """A question we did not answer replaces the one before it, or clears it.

    Otherwise "and in 2023?" would quietly be about an older question.
    """
    if planned.plan.action == "query":
        return Turn(planned.plan)
    return Turn(planned.pending, planned.asked) if planned.pending else None


def _run(planned: PlanResult, connection: Connection) -> Reply:
    plan = planned.plan
    if plan.action != "query":
        return _stopped(planned)
    notes = list(planned.notes)
    language = plan.language
    if language not in CHECKED:
        language = "en"  # reply_to translates it, if it can
    if plan.estimate:
        return _estimate(plan, language, notes, connection)
    if plan.domain == "ocean":
        return _ocean(plan, language, notes, connection)
    if plan.intent == "side_by_side":
        return Reply(
            type="refuse",
            language=language,
            text=say("unsupported", language),
            warnings=notes,
        )
    if plan.metric == "water_level_m":
        return _levels(plan, language, notes, connection)
    result = execute(plan, connection)
    info = QueryInfo(
        id=str(uuid.uuid4()), plan=plan, sql=result.sql, row_count=result.row_count
    )
    return Reply(
        type=result.status,
        language=language,
        text=result.text,
        chart=result.chart,
        sources=result.sources,
        query=info if result.status == "answer" else None,
        warnings=notes + result.warnings,
    )


def _stopped(planned: PlanResult) -> Reply:
    """A refusal or a question back to the user."""
    plan = planned.plan
    text = plan.message or say("unsupported", plan.language)
    # Fixed messages fall back to English for languages without a translation.
    return Reply(
        type=plan.action,
        language="en" if text.isascii() else plan.language,
        text=text,
        warnings=planned.notes,
        suggestions=planned.suggestions,
    )


def _estimate(
    plan: QueryPlan, language: str, notes: list[str], connection: Connection
) -> Reply:
    found = estimates.run(plan, language, connection.connection.driver_connection)
    return Reply(
        type=found["status"],
        language=language,
        text=found["text"],
        sources=[Source.model_validate(s) for s in found["sources"]],
        warnings=notes + found["warnings"],
    )


def _levels(
    plan: QueryPlan, language: str, notes: list[str], connection: Connection
) -> Reply:
    """Sensor readings. Their table is missing until ingest_levels has run."""
    try:
        found = levels.run(plan, language, connection.connection.driver_connection)
    except sqlite3.OperationalError as error:
        if "no such table" not in str(error):
            raise
        return Reply(
            type="refuse",
            language=language,
            text=say("unsupported", language),
            warnings=notes,
        )
    chart = found["chart"]
    return Reply(
        type=found["status"],
        language=language,
        text=found["text"],
        chart=CellChart.model_validate(chart) if chart else None,
        sources=[Source.model_validate(s) for s in found["sources"]],
        warnings=notes + found["warnings"],
    )


def _ocean(
    plan: QueryPlan, language: str, notes: list[str], connection: Connection
) -> Reply:
    """Hand an ocean plan to that feature. Its tables may not be loaded.

    Only that is said to be missing data. Any other fault goes to main.py, which logs
    where it happened and reports an error.
    """
    from app.features.ocean import service as ocean

    try:
        found = ocean.run(plan, language, connection.connection.driver_connection)
    except sqlite3.OperationalError as error:
        if "no such table" not in str(error):
            raise
        return Reply(
            type="refuse",
            language=language,
            text=say("ocean_missing", language),
            warnings=notes,
        )
    chart = found["chart"]
    return Reply(
        type=found["status"],
        language=language,
        text=found["text"],
        chart=CellChart.model_validate(chart) if chart else None,
        sources=[Source.model_validate(s) for s in found["sources"]],
        warnings=notes + found["warnings"],
    )
