"""Build a plan from fixed choices.

The decision model picks one option for each question in choices.py, in one request.
Code reads the places, years, dates, order and limit from the words, and settles
anything that can be counted: two places are a comparison whatever the model says.
What the user said but we cannot apply is refused, asked about or noted, never dropped.
"""

import calendar
import datetime
import logging
import re
from collections.abc import Callable
from dataclasses import replace

from pydantic import ValidationError

from app.core.llm import Choice
from app.core.schema import Language, Place, QueryPlan
from app.features.answer.templates import say as say_word
from app.features.places.matcher import PlaceIndex, match_place
from app.features.places.scan import (
    DISTRICT_WORDS,
    UNIT_WORDS,
    Found,
    names_unit,
    scan,
    split_words,
)
from app.features.planner import choices, filters, messages, words
from app.features.planner.explain import devanagari_language
from app.features.planner.messages import say
from app.features.planner.prompt import HELD_STATE, HELD_YEARS, ocean_years
from app.features.planner.result import PlanResult, stop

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
# A refusal with real doubt for one of these is never given a web answer.
RISKY = ("forecast", "cause", "advice", "unrelated")
WEB_SURE = 0.7
STATE_WIDE = {"rank", "category_count", "category_change"}
WITH_METRIC = {"value", "compare", "trend", "rank"}


def draft_plan(
    question: str,
    index: PlaceIndex,
    chosen: Language | None,
    previous: QueryPlan | None,
    decide: Decide,
) -> PlanResult | None:
    """A plan with names as typed. None when the question is not clear enough."""
    if previous and previous.estimate:  # "and in 2023?" must not stay a guess
        previous = None
    found = scan(index, question)
    if estimate := _estimate(question, chosen, index, found):  # no model needed
        return estimate
    if report := _state_report(question, chosen, found):  # no model needed
        return report
    if words.asks_water_level(question):  # no model needed
        spoken = (
            chosen
            or words.script_language(question)
            or _devanagari_or_english(question)
        )
        return _water_level(question, spoken, found, previous)
    answers = decide(question, choices.questions(follow_up=previous is not None))
    language = chosen or words.script_language(question) or answers["language"].choice

    # A name we do not hold ("jaipur ka pani") stays with the model's refusal.
    ours = found.known or not found.places or _wants_data(answers["request"])
    if ours and (plan := _overview(question, language, found, previous)):
        return plan
    ocean = answers["domain"].choice == "ocean"
    kind, reason = _request(answers["request"], found.known, ocean)
    said_by_model = kind == "refuse"
    if OTHER_SEAS.search(question) and kind != "refuse":
        kind, reason = "refuse", "other_sea"
    if kind == "refuse":
        refused = stop("refuse", language, messages.REASONS[reason])
        if not said_by_model:
            return refused
        chances = answers["request"].probabilities
        # Doubt: the share given to the risky reasons, or all of it when the
        # model is not sure that the measurement is simply one we do not hold.
        sure = chances.get("other_data", 0.0) >= WEB_SURE
        risk = sum(chances.get(name, 0.0) for name in RISKY) if sure else 1.0
        return replace(refused, reason=reason, risk=risk)
    if found.places and kind == "missing":
        kind = "data"  # the place is there, and an unnamed figure means the stage

    follows = previous and (
        kind == "missing" or answers["follow_up"].choice == "continues"
    )
    if words.sector_ranked(question, found):  # a whole question, not a follow-up
        follows = False
    if follows and filters.names_other_data(question, previous.domain == "ocean"):
        follows = False
        kind = "data"
    if blocked := _unsupported(question, found, previous if follows else None):
        return stop("refuse", language, blocked)
    if follows:
        fields = _follow_up(question, index, found, previous, answers)
        if fields is None:  # keep the last question, so it can be asked again
            return stop("clarify", language, messages.UNCLEAR, pending=previous)
    elif kind is None:
        return None
    else:
        fields = _new_plan(question, index, found, answers)
        if kind == "missing":
            pending = _build(language, fields | {"places": []}) if fields else None
            return stop(
                "clarify", language, messages.WHICH_PLACE, pending=pending, asked=0
            )
    plan = _build(language, fields) if fields else None
    return PlanResult(plan, _notes(question, found, plan)) if plan else None


def _wants_data(request: Choice) -> bool:
    return request.choice in ("data", "missing")


def _overview(
    question: str,
    language: Language,
    found: Found,
    previous: QueryPlan | None,
) -> PlanResult | None:
    """The stage of a place and its other figures, for "details of Satara"."""
    if not words.asks_overview(found.other_words) or found.region:
        return None
    places = found.places
    if not places and previous and previous.domain == "groundwater":
        places = previous.places  # "give other details" after an answer
    if not places:
        return None
    plan = _build(
        language,
        {
            "domain": "groundwater",
            "intent": "value",
            "metric": "stage_pct",
            "places": places,
            "years": words.asked_years(question, HELD_YEARS) or None,
            "overview": True,
        },
    )
    return PlanResult(plan, _notes(question, found, plan)) if plan else None


def _state_report(
    question: str, chosen: Language | None, found: Found
) -> PlanResult | None:
    """The whole state: its figures, and the districts at each end."""
    if found.region or any(p.level != "state" for p in found.places):
        return None
    if any(p.name != HELD_STATE for p in found.places):
        return None
    if not words.asks_state_report(question, bool(found.places)):
        return None
    language = chosen or words.script_language(question)
    language = language or _devanagari_or_english(question)
    plan = _build(
        language,
        {
            "domain": "groundwater",
            "intent": "value",
            "metric": "stage_pct",
            "places": [Place(level="state", name=HELD_STATE, state=HELD_STATE)],
            "years": words.asked_years(question, HELD_YEARS) or None,
            "overview": True,
        },
    )
    return PlanResult(plan, _notes(question, found, plan)) if plan else None


def _devanagari_or_english(question: str) -> Language:
    return devanagari_language(tuple(word.key for word in split_words(question)))


def _water_level(
    question: str,
    language: Language,
    found: Found,
    previous: QueryPlan | None,
) -> PlanResult | None:
    places = found.places
    if not places and previous and previous.domain == "groundwater":
        places = previous.places
    fields = {
        "domain": "groundwater",
        "intent": "compare" if len(places) > 1 else "value",
        "metric": "water_level_m",
        "places": places,
        "years": words.years(question) or None,
    }
    if not places:
        pending = _build(language, fields)
        return stop("clarify", language, messages.WHICH_PLACE, pending=pending, asked=0)
    plan = _build(language, fields)
    return PlanResult(plan, _notes(question, found, plan)) if plan else None


def _estimate(
    question: str, chosen: Language | None, index: PlaceIndex, found: Found
) -> PlanResult | None:
    """A guess for the sea, or for districts we hold. None leaves the question be."""
    places, other = [], list(found.other_words)
    for place in found.places:
        if words.estimate_word(place.name):
            other += [word.key for word in split_words(place.name)]
        else:
            places.append(place)
    unread = [name for name in found.ignored if not words.estimate_word(name)]
    kind = words.asks_estimate(question, other)
    if not kind or found.region or unread:
        return None
    language = chosen or words.script_language(question)
    language = language or _devanagari_or_english(question)
    if kind == "sea":
        if places:  # there is no estimate for one part of the sea
            return None
        fields = {"domain": "ocean", "metric": "temp_c", "basin": BASIN}
    else:
        held = ("ok", "ambiguous")
        if any(p.level == "state" for p in places):
            return None
        if any(match_place(index, p).status not in held for p in places):
            return None
        fields = {"domain": "groundwater", "metric": "water_level_m", "places": places}
    fields |= {"intent": "compare" if len(places) > 1 else "value", "estimate": True}
    plan = _build(language, fields)
    if kind == "water" and not places:
        return stop("clarify", language, messages.WHICH_PLACE, pending=plan, asked=0)
    return PlanResult(plan)


def _build(language: Language, fields: dict) -> QueryPlan | None:
    try:
        return QueryPlan(action="query", language=language, **fields)
    except ValidationError as error:
        # Pydantic's message can repeat the question, so only the count is kept.
        logger.warning("Choices gave an invalid plan: %d", error.error_count())
        return None


def _unsupported(
    question: str, found: Found, previous: QueryPlan | None
) -> messages.Texts | None:
    """What we can read but not do. Doing something close instead would mislead."""
    lists = found.lists_talukas or found.lists_districts
    lists = lists or bool(previous and previous.intent in STATE_WIDE)
    if lists and filters.share_limit(question) == filters.UNSUPPORTED:
        return messages.SHARE_FILTER
    if found.lists_districts and filters.ranks_by_count(question):
        return messages.COUNT_RANK
    return None


def _notes(question: str, found: Found, plan: QueryPlan) -> list[str]:
    """What the answer must say about words it did not use, or read its own way."""
    if plan.domain == "ocean":
        several = len(filters.depths(question)) > 1
        return [say(messages.ONE_DEPTH, plan.language)] if several else []
    notes = [say(messages.NOT_READ, plan.language, name=n) for n in found.ignored]
    if words.near_coast(question) and plan.places == _coast():
        notes.append(say(messages.COAST_READ, plan.language))
    if plan.category and filters.share_limit(question) == plan.category:
        name = say_word(plan.category, plan.language)
        notes.append(say(messages.SHARE_READ, plan.language, name=name))
    return notes


def _request(answer: Choice, has_place: bool, ocean: bool) -> tuple[str | None, str]:
    """data, missing, refuse or None (unclear), and the likeliest refusal reason.

    The reasons are added up: "forecast 0.3, cause 0.3" is a sure refusal.
    """
    chances = dict(answer.probabilities)
    if ocean:  # a town by the sea is no reason to refuse: the answer says so
        chances["data"] += chances.pop("outside")
    elif has_place and chances["outside"] < OUTSIDE_CONFIDENCE:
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
    question: str, index: PlaceIndex, found: Found, answers: Answers
) -> dict | None:
    domain = _pick(answers["domain"])
    if domain == "ocean":
        return _ocean(question, found, answers)
    if domain == "both":
        return {
            "domain": "groundwater",
            "intent": "side_by_side",
            "places": found.places,
            "basin": BASIN,
            "years": words.years(question) or None,
        }
    if domain is None:
        return None

    years = words.asked_years(question, HELD_YEARS)
    sector = words.sector_ranked(question, found)
    intent = "rank" if sector else _intent(index, found, years, answers["intent"])
    if intent is None:
        return None
    category = None if sector else _category(question, intent, answers)
    metric = sector or _metric(intent, category, answers["metric"])
    if intent in WITH_METRIC and not category and words.asks_left(question):
        metric = "left_ham"
    if metric is None and intent in WITH_METRIC:
        return None
    places = _as_talukas(found, intent)
    if not places and intent in STATE_WIDE and words.near_coast(question):
        places = _coast()
    if not places and intent in STATE_WIDE:
        places = [Place(level="state", name=HELD_STATE, state=HELD_STATE)]
    group = _group_by(question, places, intent, answers["group_by"])
    lists = intent in ("rank", "category_count")
    limit = words.limit(question, group or "unit") if intent == "rank" else None
    return {
        "domain": "groundwater",
        "intent": intent,
        "metric": metric,
        "places": places,
        "years": _years(question, intent),
        "category": category,
        "group_by": group,
        "limit": limit or words.DEFAULT_LIMIT,
        "lowest_first": lists and bool(filters.lowest_first(question, metric)),
    }


def _coast() -> list[Place]:
    return [Place(level="district", name=n, state=HELD_STATE) for n in words.COASTAL]


def _intent(
    index: PlaceIndex, found: Found, years: list[int], answer: Choice
) -> str | None:
    """Correct each option by what can be counted, then add up the equal ones."""
    chances: dict[str, float] = {}
    for option, chance in answer.probabilities.items():
        settled = _settle(option, index, found, found.places, years)
        chances[settled] = chances.get(settled, 0) + chance
    best = max(chances, key=chances.get)
    return best if chances[best] >= MIN_CONFIDENCE else None


def _settle(
    intent: str,
    index: PlaceIndex,
    found: Found,
    places: list[Place],
    years: list[int],
) -> str:
    if len(places) > 1 and intent in ("rank", "value", "compare"):
        # "Talukas in Pune and Satara" is a list of talukas. "Karad and Miraj
        # talukas" are two places, and so are two districts.
        inside = found.lists_talukas and not all(names_unit(index, p) for p in places)
        if found.both_talukas and intent != "rank":
            inside = False
        return "rank" if inside else "compare"
    if intent == "rank" and len(places) == 1 and names_unit(index, places[0]):
        return "value"
    if intent in ("value", "compare") and len(places) == 1 and len(years) > 1:
        return "trend"
    if intent == "compare" and len(places) < 2:
        whole_state = not places or places[0].level == "state"
        return "rank" if found.lists_talukas or whole_state else "compare"
    return intent


def _as_talukas(found: Found, intent: str) -> list[Place]:
    """ "Compare Latur and Nanded talukas" means the talukas of those names."""
    if intent != "compare" or not found.both_talukas:
        return found.places
    return [
        p if p.level == "state" else p.model_copy(update={"level": "unit"})
        for p in found.places
    ]


def _category(question: str, intent: str, answers: Answers) -> str | None:
    if intent not in STATE_WIDE:
        return None
    limit = filters.share_limit(question)
    if limit and intent != "category_change":
        return limit
    if intent == "rank" and filters.is_superlative(question):
        return None
    category = _pick(answers["category"])
    return None if category == "none" else category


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
    question: str, places: list[Place], intent: str, answer: Choice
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
    named = words.asked_years(question, HELD_YEARS)
    if intent != "category_change":
        return named or None
    return sorted({named[0], named[-1]}) if named else list(HELD_YEARS[-2:])


def _ocean(question: str, found: Found, answers: Answers) -> dict | None:
    intent = _pick(answers["ocean_intent"])
    metric = _pick(answers["ocean_metric"])
    if intent is None or (metric is None and intent != "float_map"):
        return None
    depth = _one_depth(question)
    period = _ocean_period(question, ocean_years()[-1])
    first, last = period["date_from"], period["date_to"]
    one_month = first and last and (first.year, first.month) == (last.year, last.month)
    if intent == "timeseries" and depth and one_month:
        intent = "profile"  # one month at one depth has no change to show
    fields = {
        "domain": "ocean",
        "intent": intent,
        "metric": None if intent == "float_map" else metric,
        "basin": BASIN,
        "places": _named_at_sea(found, question),
        "depth_dbar": depth,
    } | period
    return fields | (_yearly(question) if intent != "float_map" else {})


def _yearly(question: str) -> dict:
    """One figure for each year, for a trend or for years compared."""
    held = tuple(ocean_years())
    if not words.asks_yearly(question):
        return {}
    years = words.asked_years(question, held)
    if len(years) > 10:  # all a plan can hold
        years = words.years(question)[:10]
    fields = {"yearly": True, "years": years or None}
    if not words.names_month(question):  # a month's dates say which month
        fields |= {"date_from": None, "date_to": None}
    return fields


def _said_as_place(name: str, question: str) -> bool:
    """An unread word is a place only when it is used as one: "near Alibag"."""
    if name.endswith("जवळ"):  # Marathi writes "near" on the end of the name
        return True
    said = re.escape(name)
    before = rf"\b(near|off|at|around|in)\s+(the\s+)?{said}"
    after = rf"{said}\s*(के पास|के निकट|जवळ|पास|में|मध्ये)"
    return bool(re.search(f"{before}|{after}", question, re.IGNORECASE))


# The place reader can take the first word of an order for a town.
_COMMANDS = frozenset(
    [
        "draw",
        "plot",
        "chart",
        "graph",
        "visualise",
        "visualize",
        "display",
        "show",
        "give",
        "tell",
        "explain",
        "describe",
        "summarise",
        "summarize",
        "list",
        "find",
        "get",
        "compare",
    ]
)


def _named_at_sea(found: Found, question: str) -> list[Place]:
    """Any place named, so the answer can say that it covers the whole sea.

    Names we could not read are kept too: they are never looked up at sea.
    """
    names = [found.region] if found.region else []
    if found.region in [p.name for p in found.places]:  # "Konkan" is read as both
        names = []
    names += [
        n
        for n in found.ignored
        if not words.estimate_word(n) and _said_as_place(n, question)
    ]
    other = [Place(level="district", name=n) for n in names]
    places = [p for p in found.places if p.name.casefold() not in _COMMANDS]
    return (places + other)[:10]


def _one_depth(question: str) -> int | None:
    depths = filters.depths(question)
    return min(depths[0], 2000) if len(depths) == 1 else None


def _ocean_period(question: str, default_year: int) -> dict:
    first, last = words.ocean_dates(question, default_year) or (None, None)
    return {
        "years": words.years(question) or None,
        "date_from": first,
        "date_to": last,
    }


def _follow_up(
    question: str,
    index: PlaceIndex,
    found: Found,
    previous: QueryPlan,
    answers: Answers,
) -> dict | None:
    """Keep the last plan and change only what this question names.

    It can change the place, year, month, depth, figure, category, order or number of
    rows. It cannot change the kind of answer ("and the trend?"). None means nothing
    was named, or something was that does not fit the last question, so we ask.
    """
    kind = filters.kind_named(question)
    if kind and kind != previous.intent and previous.intent != "timeseries":
        return None
    if previous.domain == "ocean":
        changes = _ocean_changes(question, found, previous)
    else:
        changes = _land_changes(question, found, previous, answers)
    if not changes:
        return None
    fields = previous.model_dump(exclude={"action", "language", "message"}) | changes
    fields["places"] = changes.get("places", previous.places)
    if previous.domain == "ocean":
        return fields
    if previous.intent in ("value", "compare", "trend", "rank"):
        fields["intent"] = _next_intent(index, found, previous, changes, fields)
        if fields["intent"] != "rank":
            fields |= {"group_by": None, "category": None, "lowest_first": False}
    if any(p.level != "state" for p in fields["places"]) and fields["group_by"]:
        # "Which districts?" then "and in Pune?" is about the talukas of Pune.
        fields["group_by"] = None if fields["intent"] == "category_count" else "unit"
    return fields


def _next_intent(
    index: PlaceIndex, found: Found, previous: QueryPlan, changes: dict, fields: dict
) -> str:
    places = fields["places"]
    if previous.intent == "rank" and not all(names_unit(index, p) for p in places):
        return "rank"  # a list stays a list, of whichever districts are named
    if previous.intent == "compare" and len(places) == 1:
        return "value"
    if previous.intent == "trend" and len(changes.get("years") or []) == 1:
        return "value" if len(places) == 1 else "compare"
    return _settle(previous.intent, index, found, places, fields["years"] or [])


def _land_changes(
    question: str, found: Found, previous: QueryPlan, answers: Answers
) -> dict | None:
    changes: dict = {}
    if words.asked_years(question, HELD_YEARS):
        changes["years"] = _years(question, previous.intent)
    if found.places:
        changes["places"] = found.places

    in_categories = previous.intent in ("category_count", "category_change")
    in_categories = in_categories or bool(previous.category)
    metric = _pick(answers["metric"])
    takes_left = previous.intent in WITH_METRIC and not in_categories
    if takes_left and words.asks_left(question):
        metric = "left_ham"
    if metric not in (None, "not_said", previous.metric):
        if in_categories and metric != "stage_pct":
            return None  # categories come from the stage only
        if previous.intent == "sector_split":
            return None
        if previous.metric:
            changes["metric"] = metric

    category = _category(question, previous.intent, answers)
    if category and category != previous.category:
        changes["category"] = category
        if previous.intent == "rank":
            changes["metric"] = "stage_pct"

    lists = previous.intent in ("rank", "category_count")
    has_order = previous.intent == "rank" or (
        lists and bool(category or previous.category)
    )
    order = filters.lowest_first(question, changes.get("metric", previous.metric))
    group = previous.group_by or "unit"
    if found.lists_districts != found.lists_talukas:
        group = "unit" if found.lists_talukas else "district"
        inside = any(p.level != "state" for p in found.places or previous.places)
        if not lists or (group == "district" and inside):
            return None
        changes["group_by"] = (
            None if previous.intent == "category_count" and group == "unit" else group
        )
    limit = words.named_limit(question, group)
    if (order is not None or limit) and not has_order:
        return None
    if order is not None:
        changes["lowest_first"] = order
    if limit:
        changes["limit"] = limit
    return changes


def _ocean_changes(question: str, found: Found, previous: QueryPlan) -> dict | None:
    changes: dict = {}
    if words.names_month(question):
        changes |= _ocean_period(question, _last_year(previous))
    elif years := words.years(question):
        changes |= _same_months(previous, years) or _ocean_period(
            question, ocean_years()[-1]
        )
    metric = filters.sea_figure(question)
    if metric and previous.metric is None:
        return None  # float positions have no figure
    if metric:
        changes["metric"] = metric
    if places := _named_at_sea(found, question):
        changes["places"] = places
    if depth := _one_depth(question):
        changes["depth_dbar"] = depth
    if previous.intent != "float_map":
        if yearly := _yearly(question):
            changes |= yearly
        elif "years" in changes:
            changes["yearly"] = False
    return changes


def by_code(
    question: str, index: PlaceIndex, plan: QueryPlan, previous: QueryPlan | None
) -> QueryPlan:
    """What the words settle, applied to a plan a text model wrote."""
    found = scan(index, question)
    changes: dict = {}
    if plan.domain == "ocean" and plan.intent != "float_map":
        changes = _yearly(question)
        if _one_depth(question):  # "and at 500 m?" leaves the yearly view
            changes["yearly"] = False
    if plan.domain == "ocean" and not plan.places:
        changes["places"] = _named_at_sea(found, question)
    if plan.domain == "groundwater":
        if sector := words.sector_ranked(question, found):
            places = plan.places or [
                Place(level="state", name=HELD_STATE, state=HELD_STATE)
            ]
            inside = any(p.level != "state" for p in places)
            group = "unit" if inside or found.lists_talukas else "district"
            changes = {"intent": "rank", "metric": sector, "category": None}
            changes |= {"places": places, "group_by": group}
        elif plan.intent in WITH_METRIC and not plan.category:
            # The model cannot write left_ham, so a follow-up may fall back.
            kept = previous and previous.metric == "left_ham"
            if words.asks_left(question) or (kept and plan.metric == "extractable_ham"):
                changes["metric"] = "left_ham"
    return plan.model_copy(update=changes)


def _last_year(previous: QueryPlan) -> int:
    """ "And in July?" after June 2024 is July 2024."""
    if previous.date_to:
        return previous.date_to.year
    return (previous.years or ocean_years())[-1]


def _same_months(previous: QueryPlan, years: list[int]) -> dict | None:
    """ "And in 2023?" after June 2024 is June 2023."""
    first, last = previous.date_from, previous.date_to
    if not first or not last or len(years) != 1 or first.year != last.year:
        return None
    end = calendar.monthrange(years[0], last.month)[1]
    return {
        "years": years,
        "date_from": datetime.date(years[0], first.month, 1),
        "date_to": datetime.date(years[0], last.month, end),
    }
