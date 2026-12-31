"""Question in, checked plan out.

The PLANNER setting picks how a plan is drafted: from fixed choices (decision.py) or
as JSON written by a text model (prompt.py). Either way this file matches its places
to the database, and refuses or asks when we do not hold what was asked for.
"""

import json
import logging
import re
from collections.abc import Callable
from typing import Literal

from pydantic import ValidationError

from app.core import llm, local_llm
from app.core.config import get_settings
from app.core.schema import CODE_METRICS, Language, Place, QueryPlan
from app.features.places.matcher import Match, PlaceIndex, match_place
from app.features.places.scan import DISTRICT_WORDS, UNIT_WORDS, scan
from app.features.planner import filters, messages
from app.features.planner.decision import Decide, by_code, draft_plan
from app.features.planner.explain import explain
from app.features.planner.messages import say
from app.features.planner.prompt import HELD_YEARS, SYSTEM, ocean_years
from app.features.planner.result import PlanResult, stop, suggestions_for
from app.features.planner.words import YEAR, spoken_years, years

logger = logging.getLogger(__name__)

Generate = Callable[[str, str, dict], str]


def plan_schema() -> dict:
    """The JSON schema sent to the model, with every field required."""
    schema = QueryPlan.model_json_schema()
    for option in schema["properties"]["metric"]["anyOf"]:
        if "enum" in option:
            option["enum"] = [m for m in option["enum"] if m not in CODE_METRICS]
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
    asked: int | None = None,
) -> PlanResult:
    """Plan one question. Raises LLMError if the model cannot be reached.

    Passing `generate` or `decide` picks that way of planning. Otherwise the PLANNER
    setting does. `asked` is set when we just asked which place `previous` means, and
    then a reply that is only a place needs no model.
    """
    question = spoken_years(question)
    chosen = None if language == "auto" else language
    if plain := explain(question, chosen, previous):
        return plain
    if previous and asked is not None:
        plan = _fill_place(question, index, previous, asked)
        if plan:
            plan.language = chosen or plan.language
            return _check(PlanResult(plan), question, index)
    if generate is None and decide is None:
        if get_settings().planner == "generate":
            generate = llm.generate_json
        elif get_settings().planner == "local":
            decide = local_llm.decide
        else:
            decide = llm.decide
    if generate:
        if previous and previous.estimate:  # see draft_plan
            previous = None
        plan = _ask_model(question, previous, generate)
        if plan is None:
            return stop("clarify", chosen or "en", messages.UNCLEAR)
        plan.language = chosen or plan.language
        if plan.action != "query":
            return _model_stop(plan)
        plan = by_code(question, index, plan, previous)
        order = filters.lowest_first(question, plan.metric)
        plan.lowest_first = plan.lowest_first if order is None else order
        # "Talukas of Latur" names the district Latur, not Latur taluka. The model
        # may call a bare "Latur" a taluka, unless the last question was about one.
        said_unit = bool(UNIT_WORDS.search(question)) and plan.group_by != "unit"
        if previous and any(p.level == "unit" for p in previous.places):
            said_unit = True
        return _check(PlanResult(plan), question, index, said_unit)
    drafted = draft_plan(question, index, chosen, previous, decide)
    if drafted is None:
        return stop("clarify", chosen or "en", messages.UNCLEAR)
    return _check(drafted, question, index)


def _fill_place(
    question: str, index: PlaceIndex, pending: QueryPlan, asked: int
) -> QueryPlan | None:
    """The waiting plan with the place just named. None if this is no such reply."""
    said = scan(index, question)
    if not said.only_place or len(said.places) != 1:
        return None
    place = said.places[0]
    places = list(pending.places)
    if asked < len(places):
        # "Which Khed?" answered with "Pune" means Khed in Pune, not Pune itself.
        inside = Place(level="unit", name=places[asked].name, district=place.name)
        if place.level == "district" and match_place(index, inside).status == "ok":
            place = inside
        places[asked] = place
    else:
        places.append(place)
    return pending.model_copy(update={"places": places})


def _check(
    drafted: PlanResult, question: str, index: PlaceIndex, said_unit: bool = True
) -> PlanResult:
    """Refuse or ask when we do not hold what the plan needs, then match its places."""
    plan = drafted.plan
    if plan.action != "query":
        return drafted
    plan.years = sorted(set(plan.years or [])) or None
    if plan.domain != "groundwater":
        if plan.years and not set(plan.years) & set(ocean_years()):
            texts, first = messages.OCEAN_YEAR_NOT_HELD, str(ocean_years()[0])
            return stop("refuse", plan.language, texts, pending=plan, years=first)
        return drafted
    region = scan(index, question).region
    if region:
        pending = plan.model_copy(update={"places": []})
        return stop(
            "refuse",
            plan.language,
            messages.REGION,
            pending=pending,
            asked=0,
            name=region,
        )
    # Sensor readings have their own years, which the levels answer checks.
    sensors = plan.metric == "water_level_m"
    if plan.years and not sensors and not set(plan.years) <= set(HELD_YEARS):
        years = ", ".join(str(year) for year in HELD_YEARS)
        texts = messages.YEAR_NOT_HELD
        return stop("refuse", plan.language, texts, pending=plan, years=years)
    if not plan.places and plan.intent != "coverage":
        texts = messages.WHICH_PLACE
        return stop("clarify", plan.language, texts, pending=plan, asked=0)
    result = _match_places(drafted, question, index, said_unit)
    if result.plan.action == "query":
        notes = result.notes + _left_out(question, index, result.plan)
        result = PlanResult(result.plan, notes)
    if result.plan.intent == "compare" and len(result.plan.places) == 1:
        texts = messages.SECOND_PLACE
        return stop("clarify", plan.language, texts, pending=result.plan, asked=1)
    return result


def _left_out(question: str, index: PlaceIndex, plan: QueryPlan) -> list[str]:
    """A typed year the answer does not cover, or a place found and not used."""
    if plan.metric == "water_level_m":  # sensors have their own years
        return []
    notes = []
    covered = plan.years or HELD_YEARS[-1:]
    if not plan.years and plan.intent in ("trend", "category_change", "coverage"):
        covered = HELD_YEARS
    said = filters.without_depths(question)
    missing = []
    for found in YEAR.finditer(said):
        named = years(found.group())  # "2023-24" is one year, written as two
        if named and not any(min(covered) <= y <= max(covered) for y in named):
            missing.append(str(named[0]))
    if missing:
        listed = ", ".join(dict.fromkeys(missing))
        notes.append(say(messages.YEAR_LEFT_OUT, plan.language, years=listed))
    used = {p.name for p in plan.places} | {p.district for p in plan.places}
    for place in scan(index, question).places:
        if place.level == "state":
            continue
        match = match_place(index, place)
        if (
            match.place
            and match.place.level != "state"
            and match.place.name not in used
        ):
            name = match.place.name
            notes.append(say(messages.PLACE_LEFT_OUT, plan.language, name=name))
    return notes


def _ask_model(
    question: str, previous: QueryPlan | None, generate: Generate
) -> QueryPlan | None:
    """Ask, validate, and ask once more if the plan was not valid."""
    # The question travels as a JSON string, so it cannot pose as another field.
    request: dict = {"question": question}
    if previous:
        request["previous_plan"] = previous.model_dump(
            mode="json", exclude={"estimate"}
        )
    for _ in range(2):
        prompt = json.dumps(request, ensure_ascii=False)
        reply = generate(SYSTEM, prompt, plan_schema())
        try:
            plan = QueryPlan.model_validate_json(reply)
            plan.estimate = plan.yearly = False  # only the words may set them
            return plan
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
    return PlanResult(plan, suggestions=suggestions_for(plan.action, plan.language))


def _match_places(
    drafted: PlanResult, question: str, index: PlaceIndex, said_unit: bool
) -> PlanResult:
    """Swap each name for the stored one, or ask about the first that fails."""
    plan = drafted.plan
    matches = [match_place(index, p, said_unit=said_unit) for p in plan.places]
    if any(match.status == "outside" for match in matches):
        return stop("refuse", plan.language, messages.PLACE_NOT_HELD)
    notes = list(drafted.notes)
    for place, match in zip(plan.places, matches, strict=True):
        if match.place:
            notes += _notes(place.name, match, plan, question)
    typed = plan.places
    known = [m.place or p for m, p in zip(matches, typed, strict=True)]
    plan = plan.model_copy(update={"places": known})
    for at, match in enumerate(matches):
        if match.place is None:
            same = match.status == "ambiguous"
            return stop(
                "clarify",
                plan.language,
                messages.SAME_NAME if same else messages.NOT_FOUND,
                match.options,
                pending=plan,
                asked=at,
                notes=notes,
                name=typed[at].name,
            )
    return PlanResult(plan, notes)


def _notes(typed: str, match: Match, plan: QueryPlan, question: str) -> list[str]:
    name = match.place.name
    if match.guessed:
        return [say(messages.READ_AS_PLACE, plan.language, typed=typed, name=name)]
    said_which = DISTRICT_WORDS.search(question) or plan.group_by
    if match.also_unit and not said_which:
        return [say(messages.READ_AS_DISTRICT, plan.language, name=name)]
    return []
