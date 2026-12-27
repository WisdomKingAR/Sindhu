"""Question in, checked plan out.

The PLANNER setting picks how a plan is drafted: from fixed choices (decision.py) or
as JSON written by a text model (prompt.py). Either way this file matches its places
to the database, and refuses or asks when we do not hold what was asked for.
"""

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from pydantic import ValidationError

from app.core import llm
from app.core.config import get_settings
from app.core.schema import Language, Place, QueryPlan
from app.features.places.matcher import Match, PlaceIndex, match_place
from app.features.places.scan import DISTRICT_WORDS, UNIT_WORDS
from app.features.planner import messages
from app.features.planner.decision import Decide, draft_plan
from app.features.planner.messages import say
from app.features.planner.prompt import HELD_YEARS, OCEAN_YEARS, SYSTEM

logger = logging.getLogger(__name__)

Generate = Callable[[str, str, dict], str]


@dataclass(frozen=True)
class PlanResult:
    plan: QueryPlan
    notes: list[str] = field(default_factory=list)  # to show beside the answer
    suggestions: list[str] = field(default_factory=list)  # to offer as buttons


def plan_schema() -> dict:
    """The JSON schema sent to the model, with every field required."""
    schema = QueryPlan.model_json_schema()
    for part in (schema, schema["$defs"]["Place"]):
        part["required"] = list(part["properties"])
    return schema


def make_plan(
    question: str,
    index: PlaceIndex,
    language: Literal["auto"] | Language = "auto",
    previous: QueryPlan | None = None,
    generate: Generate | None = None,
    decide: Decide | None = None,
) -> PlanResult:
    """Plan one question. Raises LLMError if the model cannot be reached.

    Passing `generate` or `decide` picks that way of planning. Otherwise the PLANNER
    setting does.
    """
    chosen = None if language == "auto" else language
    if generate is None and decide is None:
        if get_settings().planner == "generate":
            generate = llm.generate_json
        else:
            decide = llm.decide
    if generate:
        plan = _ask_model(question, previous, generate)
    else:
        plan = draft_plan(question, index, chosen, previous, decide)
    if plan is None:
        return _stop("clarify", chosen or "en", messages.UNCLEAR)
    if chosen:
        plan.language = chosen
    if plan.action != "query":
        return _model_stop(plan)
    plan.years = sorted(set(plan.years or [])) or None
    if plan.domain != "groundwater":
        if plan.years and not set(plan.years) & set(OCEAN_YEARS):
            years = ", ".join(str(year) for year in OCEAN_YEARS)
            texts = messages.OCEAN_YEAR_NOT_HELD
            return _stop("refuse", plan.language, texts, years=years)
        return PlanResult(plan)
    if plan.years and not set(plan.years) <= set(HELD_YEARS):
        years = ", ".join(str(year) for year in HELD_YEARS)
        return _stop("refuse", plan.language, messages.YEAR_NOT_HELD, years=years)
    if not plan.places and plan.intent != "coverage":
        return _stop("clarify", plan.language, messages.WHICH_PLACE)
    return _match_places(plan, question, index)


def _ask_model(
    question: str, previous: QueryPlan | None, generate: Generate
) -> QueryPlan | None:
    """Ask, validate, and ask once more if the plan was not valid."""
    # The question travels as a JSON string, so it cannot pose as another field.
    request: dict = {"question": question}
    if previous:
        request["previous_plan"] = previous.model_dump(mode="json")
    for _ in range(2):
        prompt = json.dumps(request, ensure_ascii=False)
        reply = generate(SYSTEM, prompt, plan_schema())
        try:
            return QueryPlan.model_validate_json(reply)
        except ValidationError as error:
            problems = "; ".join(
                f"{'.'.join(str(part) for part in e['loc']) or 'plan'}: {e['msg']}"
                for e in error.errors(include_input=False, include_url=False)
            )
            logger.warning("Plan rejected with %d problems", error.error_count())
            request["error_in_last_plan"] = problems[:500]
    return None


def _model_stop(plan: QueryPlan) -> PlanResult:
    """Keep the model's own refusal or question, unless it holds a number."""
    default = (
        messages.CANNOT_ANSWER if plan.action == "refuse" else messages.WHICH_PLACE
    )
    # \d also matches Devanagari and other Indian digits.
    if not plan.message or re.search(r"\d", plan.message):
        plan.message = say(default, plan.language)
    return PlanResult(plan, suggestions=_suggestions(plan.action, plan.language))


def _suggestions(action: str, language: Language) -> list[str]:
    if action != "refuse":
        return []
    return messages.SUGGESTIONS.get(language, messages.SUGGESTIONS["en"])


def _stop(
    action: Literal["clarify", "refuse"],
    language: Language,
    texts: messages.Texts,
    options: list[Place] | None = None,
    **values: str,
) -> PlanResult:
    plan = QueryPlan(
        action=action, language=language, message=say(texts, language, **values)
    )
    names = [f"{p.name}, {p.district}" if p.district else p.name for p in options or []]
    return PlanResult(plan, suggestions=names or _suggestions(action, language))


def _match_places(plan: QueryPlan, question: str, index: PlaceIndex) -> PlanResult:
    """Swap each name for the stored one, or stop at the first that fails."""
    # "Talukas of Latur" names the district Latur, not Latur taluka.
    said_unit = bool(UNIT_WORDS.search(question)) and plan.group_by != "unit"
    notes = []
    matched = []
    for place in plan.places:
        match = match_place(index, place, said_unit=said_unit)
        if match.status == "outside":
            return _stop("refuse", plan.language, messages.PLACE_NOT_HELD)
        if match.place is None:
            texts = (
                messages.SAME_NAME
                if match.status == "ambiguous"
                else messages.NOT_FOUND
            )
            options = match.options
            return _stop("clarify", plan.language, texts, options, name=place.name)
        matched.append(match.place)
        notes += _notes(place.name, match, plan, question)
    plan.places = matched
    return PlanResult(plan, notes)


def _notes(typed: str, match: Match, plan: QueryPlan, question: str) -> list[str]:
    name = match.place.name
    if match.guessed:
        return [say(messages.READ_AS_PLACE, plan.language, typed=typed, name=name)]
    said_which = DISTRICT_WORDS.search(question) or plan.group_by
    if match.also_unit and not said_which:
        return [say(messages.READ_AS_DISTRICT, plan.language, name=name)]
    return []
