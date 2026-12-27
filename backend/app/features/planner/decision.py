"""Build a plan from fixed choices.

The decision model picks one option for each question in choices.py, in one request.
Code reads the places, years, dates and limit from the words, and settles anything
that can be counted: two places are a comparison whatever the model says.
"""

import logging
import re
from collections.abc import Callable
from typing import Literal

from pydantic import ValidationError

from app.core.llm import Choice
from app.core.schema import Language, Place, QueryPlan
from app.features.places.matcher import PlaceIndex
from app.features.places.scan import (
    DISTRICT_WORDS,
    PLURAL,
    UNIT_WORDS,
    find_places,
    names_unit,
)
from app.features.planner import choices, messages, words
from app.features.planner.messages import say
from app.features.planner.prompt import HELD_STATE, HELD_YEARS, OCEAN_YEARS

logger = logging.getLogger(__name__)

Decide = Callable[[str, dict], dict[str, Choice]]
Answers = dict[str, Choice]

BASIN = "Arabian Sea"
# Below this the model is guessing, so we ask the user instead.
MIN_CONFIDENCE = 0.5
# "Outside Maharashtra" needs this much when the question names a place we hold.
OUTSIDE_CONFIDENCE = 0.8

OTHER_SEAS = re.compile(
    r"bay of bengal|indian ocean|pacific|atlantic|red sea|bangal ki khadi|"
    r"बंगाल की खाड़ी|बंगालचा उपसागर|बंगालच्या उपसागर|हिंद महासागर|हिंदी महासागर|"
    r"प्रशांत महासागर|अटलांटिक",
    re.IGNORECASE,
)
STATE_WIDE = {"rank", "category_count", "category_change"}
WITH_METRIC = {"value", "compare", "trend", "rank"}


def draft_plan(
    question: str,
    index: PlaceIndex,
    chosen: Language | None,
    previous: QueryPlan | None,
    decide: Decide,
) -> QueryPlan | None:
    """A plan with names as typed. None when the question is not clear enough."""
    answers = decide(question, choices.questions(follow_up=previous is not None))
    language = chosen or words.script_language(question) or answers["language"].choice
    places = find_places(index, question)

    kind, reason = _request(answers["request"], bool(places))
    if OTHER_SEAS.search(question) and kind != "refuse":
        kind, reason = "refuse", "other_sea"
    if kind == "refuse":
        return _stop("refuse", language, messages.REASONS[reason])

    if places and kind == "missing":
        kind = "data"  # the place is there, and an unnamed figure means the stage
    if previous and (kind == "missing" or answers["follow_up"].choice == "continues"):
        fields = _follow_up(question, index, places, previous, answers)
    elif kind == "missing":
        return _stop("clarify", language, messages.WHICH_PLACE)
    elif kind is None:
        return None
    else:
        fields = _new_plan(question, index, places, answers)
    if fields is None:
        return None
    if fields.get("intent") == "compare" and len(fields["places"]) < 2:
        return _stop("clarify", language, messages.SECOND_PLACE)
    try:
        return QueryPlan(action="query", language=language, **fields)
    except ValidationError as error:
        # Pydantic's message can repeat the question, so only the count is kept.
        logger.warning("Choices gave an invalid plan: %d", error.error_count())
        return None


def _stop(
    action: Literal["clarify", "refuse"], language: Language, texts: messages.Texts
) -> QueryPlan:
    return QueryPlan(action=action, language=language, message=say(texts, language))


def _request(answer: Choice, has_place: bool) -> tuple[str | None, str]:
    """data, missing, refuse or None (unclear), and the likeliest refusal reason.

    The reasons are added up: "forecast 0.3, cause 0.3" is a sure refusal.
    """
    chances = dict(answer.probabilities)
    if has_place and chances["outside"] < OUTSIDE_CONFIDENCE:
        del chances["outside"]
    total = sum(chances.values()) or 1
    reasons = {k: v for k, v in chances.items() if k not in ("data", "missing")}
    kinds = {
        "data": chances["data"] / total,
        "missing": chances["missing"] / total,
        "refuse": sum(reasons.values()) / total,
    }
    kind = max(kinds, key=kinds.get)
    sure = kinds[kind] >= MIN_CONFIDENCE
    return kind if sure else None, max(reasons, key=reasons.get)


def _pick(answer: Choice) -> str | None:
    return answer.choice if answer.confidence >= MIN_CONFIDENCE else None


def _new_plan(
    question: str, index: PlaceIndex, places: list[Place], answers: Answers
) -> dict | None:
    domain = _pick(answers["domain"])
    if domain == "ocean":
        return _ocean(question, answers)
    if domain == "both":
        return {
            "domain": "groundwater",
            "intent": "side_by_side",
            "places": places,
            "basin": BASIN,
            "years": words.years(question) or None,
        }
    if domain is None:
        return None

    years = words.years(question)
    intent = _intent(question, index, places, years, answers["intent"])
    if intent is None:
        return None
    category = _pick(answers["category"])
    if category == "none" or intent not in STATE_WIDE:
        category = None
    metric = _metric(intent, category, answers["metric"])
    if metric is None and intent in WITH_METRIC:
        return None
    if not places and intent in STATE_WIDE:
        places = [Place(level="state", name=HELD_STATE, state=HELD_STATE)]
    return {
        "domain": "groundwater",
        "intent": intent,
        "metric": metric,
        "places": places,
        "years": _years(question, intent),
        "category": category,
        "group_by": _group_by(question, index, places, intent, answers["group_by"]),
        "limit": words.limit(question) if intent == "rank" else words.DEFAULT_LIMIT,
    }


def _intent(
    question: str,
    index: PlaceIndex,
    places: list[Place],
    years: list[int],
    answer: Choice,
) -> str | None:
    """Correct each option by what can be counted, then add up the equal ones."""
    chances: dict[str, float] = {}
    for option, chance in answer.probabilities.items():
        settled = _settle(option, question, index, places, years)
        chances[settled] = chances.get(settled, 0) + chance
    best = max(chances, key=chances.get)
    return best if chances[best] >= MIN_CONFIDENCE else None


def _settle(
    intent: str,
    question: str,
    index: PlaceIndex,
    places: list[Place],
    years: list[int],
) -> str:
    several = len(places) > 1
    lists = bool(PLURAL.search(question))  # "talukas", so not one place
    if intent == "rank" and several and not lists:
        return "compare"
    if intent == "rank" and len(places) == 1 and names_unit(index, places[0]):
        return "value"
    if intent == "value" and several:
        return "compare"
    if intent in ("value", "compare") and len(places) == 1 and len(years) > 1:
        return "trend"
    if intent == "compare" and not several:
        whole_state = not places or places[0].level == "state"
        return "rank" if lists or whole_state else "compare"
    return intent


def _metric(intent: str, category: str | None, answer: Choice) -> str | None:
    if intent == "sector_split":
        return "extract_total_ham"
    if intent not in WITH_METRIC:
        return None
    if category:
        return "stage_pct"  # categories come from the stage
    metric = _pick(answer)
    return "stage_pct" if metric == "not_said" else metric


def _group_by(
    question: str,
    index: PlaceIndex,
    places: list[Place],
    intent: str,
    answer: Choice,
) -> str | None:
    if intent == "category_change":
        return "unit"
    if intent not in ("rank", "category_count"):
        return None
    says_unit = bool(UNIT_WORDS.search(question))
    says_district = bool(DISTRICT_WORDS.search(question))
    if any(p.level != "state" for p in places):
        group = "unit"  # inside a district there are only talukas
    elif says_unit != says_district:
        group = "unit" if says_unit else "district"
    else:
        group = answer.choice
    # A count is of talukas unless the question says districts (docs/02 section 5).
    return None if intent == "category_count" and group == "unit" else group


def _years(question: str, intent: str) -> list[int] | None:
    if intent == "trend":
        return words.trend_years(question, HELD_YEARS)
    if intent != "category_change":
        return words.years(question) or None
    if not words.years(question):
        return list(HELD_YEARS[-2:])
    span = words.trend_years(question, HELD_YEARS)
    return sorted({span[0], span[-1]})


def _ocean(question: str, answers: Answers) -> dict | None:
    intent = _pick(answers["ocean_intent"])
    metric = _pick(answers["ocean_metric"])
    if intent is None or (metric is None and intent != "float_map"):
        return None
    return {
        "domain": "ocean",
        "intent": intent,
        "metric": None if intent == "float_map" else metric,
        "basin": BASIN,
        "places": [],
    } | _ocean_period(question)


def _ocean_period(question: str) -> dict:
    first, last = words.ocean_dates(question, OCEAN_YEARS[-1]) or (None, None)
    return {
        "years": words.years(question) or None,
        "date_from": first,
        "date_to": last,
    }


def _follow_up(
    question: str,
    index: PlaceIndex,
    places: list[Place],
    previous: QueryPlan,
    answers: Answers,
) -> dict | None:
    """Keep the last plan and change only what this question names.

    Works for a new place, year, month, figure or category. It does not change the
    kind of answer ("and the trend?") or move between groundwater and the sea.
    """
    changes: dict = {}
    ocean = previous.domain == "ocean"
    metric = _pick(answers["ocean_metric" if ocean else "metric"])
    if ocean:
        period = _ocean_period(question)
        changes |= period if any(period.values()) else {}
    elif words.years(question):
        changes["years"] = words.years(question)
    if places and not ocean:
        changes["places"] = places
    category = _pick(answers["category"])
    if category not in (None, "none") and previous.intent in STATE_WIDE:
        changes["category"] = category
    # The sea question has no "not said" option. Its figure is used only when nothing
    # else was named, so "and in July?" keeps the last figure.
    named = metric not in (None, "not_said") and not (ocean and changes)
    if named and previous.metric and not previous.category:
        changes["metric"] = metric
    if all(getattr(previous, name) == value for name, value in changes.items()):
        return None  # nothing new was understood, so ask
    fields = previous.model_dump(exclude={"action", "language", "message"}) | changes
    if not ocean and previous.intent in ("value", "compare", "trend", "rank"):
        fields["places"] = changes.get("places", previous.places)
        if previous.intent == "compare" and len(fields["places"]) == 1:
            fields["intent"] = "value"
        elif previous.intent == "trend" and len(changes.get("years", [])) == 1:
            fields["intent"] = "value" if len(fields["places"]) == 1 else "compare"
        else:
            years = fields["years"] or []
            fields["intent"] = _settle(
                previous.intent, question, index, fields["places"], years
            )
        if fields["intent"] != "rank":
            fields["group_by"] = fields["category"] = None
    return fields
