"""Figures, sea years and notes that code sets from the words."""

import datetime

import pytest
from fakes import FakeDecide

from app.core.schema import QueryPlan
from app.features.places.matcher import PlaceIndex
from app.features.planner import messages, words
from app.features.planner.planner import PlanResult, make_plan, plan_schema


def plan(
    index: PlaceIndex,
    question: str,
    previous: QueryPlan | None = None,
    **picks: object,
) -> PlanResult:
    return make_plan(question, index, "auto", previous, decide=FakeDecide(**picks))


@pytest.mark.parametrize(
    "question",
    [
        "how much water is left in Latur",
        "how much water remains in Latur",
        "paani kitna bacha hai Satara mein",
        "सातारा में कितना पानी बचा है",
        "लातूरमध्ये किती पाणी शिल्लक आहे",
        "लातूर जिल्ह्यात किती पाणी उरले आहे",
    ],
)
def test_water_left_is_set_by_code(index: PlaceIndex, question: str) -> None:
    got = plan(index, question, metric="extractable_ham").plan
    assert (got.intent, got.metric) == ("value", "left_ham")


@pytest.mark.parametrize(
    "question",
    [
        "how much water is available in Latur",
        "पानी कैसे बचाएं Satara",
        "which villages are on the left bank in Latur",
    ],
)
def test_other_words_are_not_water_left(question: str) -> None:
    assert not words.asks_left(question)


def test_water_left_in_a_follow_up(index: PlaceIndex) -> None:
    first = plan(index, "stage of Latur district").plan
    got = plan(index, "and how much is left?", first, follow_up="continues").plan
    assert got.metric == "left_ham"


def test_least_water_left_is_lowest_first(index: PlaceIndex) -> None:
    got = plan(index, "which district has the least water left", intent="rank").plan
    assert (got.metric, got.lowest_first) == ("left_ham", True)


@pytest.mark.parametrize(
    ("question", "metric"),
    [
        ("which district uses the most water for industry", "extract_industrial_ham"),
        ("किस ज़िले में सिंचाई के लिए सबसे ज़्यादा पानी निकलता है", "extract_irrigation_ham"),
        ("घरगुती वापरासाठी सर्वात जास्त पाणी कोणत्या जिल्ह्यात", "extract_domestic_ham"),
        ("top 5 talukas in Pune for industrial use", "extract_industrial_ham"),
    ],
)
def test_a_sector_ranking_is_set_by_code(
    index: PlaceIndex, question: str, metric: str
) -> None:
    got = plan(index, question, intent="sector_split").plan
    assert (got.intent, got.metric) == ("rank", metric)


@pytest.mark.parametrize(
    "question",
    [
        "How much water does industry use the most in Pune district?",
        "irrigation, domestic and industry split of Latur district",
        "which sector uses the most water in Satara",
    ],
)
def test_a_named_place_split_stays(index: PlaceIndex, question: str) -> None:
    got = plan(index, question, intent="sector_split").plan
    assert got.intent == "sector_split"


def test_the_model_is_not_offered_the_new_figures() -> None:
    text = str(plan_schema())
    assert "extractable_ham" in text
    assert "left_ham" not in text and "extract_industrial_ham" not in text


def sea(index: PlaceIndex, question: str, **picks: object) -> QueryPlan:
    picks = {"domain": "ocean", "ocean_intent": "timeseries"} | picks
    return plan(index, question, **picks).plan


@pytest.mark.parametrize(
    "question",
    [
        "is the arabian sea getting warmer",
        "is the sea temperature rising?",
        "क्या अरब सागर गर्म हो रहा है",
        "अरबी समुद्राचे तापमान वाढत आहे का",
    ],
)
def test_warming_is_yearly(index: PlaceIndex, question: str) -> None:
    got = sea(index, question)
    assert got.yearly and got.years is None
    assert got.date_from is None and got.date_to is None


def test_two_years_compared_are_yearly(index: PlaceIndex) -> None:
    got = sea(index, "compare sea temperature in 2020 and 2025")
    assert got.yearly and got.years == [2020, 2025]
    assert got.date_from is None


def test_a_year_not_held_is_kept(index: PlaceIndex) -> None:
    got = sea(index, "compare sea temperature in 2012 and 2025")
    assert got.years == [2012, 2025]


def test_one_month_across_years_keeps_its_dates(index: PlaceIndex) -> None:
    got = sea(index, "compare sea temperature in March 2024 and March 2025")
    assert got.yearly and got.years == [2024, 2025]
    assert got.date_from == datetime.date(2024, 3, 1)
    assert got.date_to == datetime.date(2025, 3, 31)


@pytest.mark.parametrize(
    "question",
    [
        "sea temperature in 2024",
        "did the sea warm in 2024",
        "month by month sea temperature from 2024 to 2025",
        "sea temperature from June 2024 to August 2025",
        "how does the sea get colder with depth",
        "अरबी समुद्र खाली जाताना किती थंड होतो ते दाखवा",
        "sea temperature near Mumbai",
    ],
)
def test_other_sea_questions_are_not_yearly(index: PlaceIndex, question: str) -> None:
    assert not sea(index, question).yearly


def test_a_follow_up_can_start_and_stop_yearly(index: PlaceIndex) -> None:
    first = sea(index, "sea temperature in 2024")
    got = plan(index, "is it getting warmer?", first, follow_up="continues").plan
    assert got.yearly and got.years is None
    after = plan(index, "and in 2023?", got, follow_up="continues").plan
    assert not after.yearly and after.years == [2023]


@pytest.mark.parametrize("name", ["Mumbai", "Ratnagiri", "Kochi"])
def test_a_place_at_sea_is_carried(index: PlaceIndex, name: str) -> None:
    got = sea(index, f"sea temperature near {name}")
    assert name in [p.name for p in got.places]


def generated(index: PlaceIndex, question: str, **fields: object) -> PlanResult:
    reply = QueryPlan(action="query", language="en", **fields).model_dump_json()
    return make_plan(question, index, generate=lambda *_: reply)


def test_a_generated_plan_gets_the_same_figures(index: PlaceIndex) -> None:
    got = generated(
        index,
        "how much water is left in Latur district",
        domain="groundwater",
        intent="value",
        metric="extractable_ham",
        places=[{"level": "district", "name": "Latur"}],
    )
    assert got.plan.metric == "left_ham"


def test_a_year_and_a_place_left_out_are_noted(index: PlaceIndex) -> None:
    got = generated(
        index,
        "stage of Latur district and Satara district in 2023",
        domain="groundwater",
        intent="value",
        metric="stage_pct",
        places=[{"level": "district", "name": "Latur"}],
    )
    years = messages.YEAR_LEFT_OUT["en"].replace("{years}", "2023")
    place = messages.PLACE_LEFT_OUT["en"].replace("{name}", "Satara")
    assert got.plan.action == "query"
    assert got.notes == [years, place]


@pytest.mark.parametrize(
    "question",
    [
        "stage of Latur district in 2025",
        "stage of Latur district 2024-25",
        "stage of Latur district since 2023",
        "stage of Latur district, 2000 m away",
    ],
)
def test_nothing_is_noted_when_all_is_used(index: PlaceIndex, question: str) -> None:
    got = generated(
        index,
        question,
        domain="groundwater",
        intent="value",
        metric="stage_pct",
        places=[{"level": "district", "name": "Latur"}],
        years=[y for y in words.asked_years(question, (2023, 2024, 2025)) if y > 2000]
        or None,
    )
    assert got.notes == []
