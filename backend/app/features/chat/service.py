"""The steps of one question: plan it, run it, shape the reply."""

import logging
import re
import uuid

from sqlalchemy import Connection, Engine

from app.core.cache import LruCache
from app.core.schema import ChatRequest, QueryInfo, QueryPlan, Source
from app.features.answer.templates import CHECKED, say
from app.features.chat.shapes import CellChart, Reply
from app.features.groundwater.executor import execute
from app.features.places.matcher import PlaceIndex
from app.features.places.queries import load_aliases
from app.features.planner.decision import Decide
from app.features.planner.planner import Generate, PlanResult, make_plan
from app.features.planner.prompt import PROMPT_VERSION

logger = logging.getLogger(__name__)

# The plan has no field for direction, so "least" questions are read from the words.
LOWEST_WORDS = re.compile(
    r"\b(least|lowest|smallest|fewest|bottom|safest)\b|सबसे कम|सब से कम|सर्वात कमी|"
    r"कमीत कमी|\bsabse kam\b|\bsarvat kami\b",
    re.IGNORECASE,
)
LANGUAGE_NAMES = {
    "gu": "Gujarati",
    "kn": "Kannada",
    "kok": "Konkani",
    "ml": "Malayalam",
}

# Last good plan per session, and answers already given.
sessions: LruCache[QueryPlan] = LruCache(1000)
answers: LruCache[tuple[Reply, QueryPlan]] = LruCache(500)


def reply_to(
    request: ChatRequest,
    engine: Engine,
    generate: Generate | None,
    decide: Decide | None = None,
) -> Reply:
    """`generate` is used when it is given, otherwise `decide` (see route.py)."""
    session = str(request.session_id)
    previous = sessions.get(session)
    key = (
        " ".join(request.message.casefold().split()),
        request.language,
        previous.model_dump_json() if previous else "",
        PROMPT_VERSION,
    )
    cached = answers.get(key)
    if cached:
        sessions.put(session, cached[1])
        return cached[0]

    with engine.connect() as connection:
        index = PlaceIndex(load_aliases(connection))
        planned = make_plan(
            request.message, index, request.language, previous, generate, decide
        )
        reply = _run(planned, request.message, connection)
    logger.info("intent=%s type=%s", planned.plan.intent, reply.type)
    if reply.type == "answer":
        sessions.put(session, planned.plan)
        answers.put(key, (reply, planned.plan))
    return reply


def _run(planned: PlanResult, question: str, connection: Connection) -> Reply:
    plan = planned.plan
    if plan.action != "query":
        return _stopped(planned)
    notes = list(planned.notes)
    language = plan.language
    if language not in CHECKED:
        notes.append(
            f"{LANGUAGE_NAMES[language]} is not available yet, so this is in English."
        )
        language = "en"
    if plan.domain == "ocean":
        return _ocean(plan, language, notes, connection)
    if plan.intent == "side_by_side":
        return Reply(
            type="refuse",
            language=language,
            text=say("unsupported", language),
            warnings=notes,
        )
    ascending = bool(LOWEST_WORDS.search(question))
    result = execute(plan, connection, ascending)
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


def _ocean(
    plan: QueryPlan, language: str, notes: list[str], connection: Connection
) -> Reply:
    """Hand an ocean plan to that feature. It may not be built or loaded."""
    try:
        from app.features.ocean import service as ocean

        found = ocean.run(plan, language, connection.connection.driver_connection)
        chart = found["chart"]
        return Reply(
            type=found["status"],
            language=language,
            text=found["text"],
            chart=CellChart.model_validate(chart) if chart else None,
            sources=[Source.model_validate(s) for s in found["sources"]],
            warnings=notes + found["warnings"],
        )
    except Exception as error:  # noqa: BLE001 - any ocean fault must stay plain
        logger.warning("Ocean feature failed: %s", type(error).__name__)
        return Reply(
            type="refuse",
            language=language,
            text=say("ocean_missing", language),
            warnings=notes,
        )
