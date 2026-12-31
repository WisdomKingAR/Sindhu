"""Which questions get an estimate. Everything else must go on as before."""

import datetime
from pathlib import Path

import pytest

from app.features.places.matcher import PlaceIndex
from app.features.planner import words
from app.features.planner.decision import draft_plan
from app.features.planner.planner import make_plan, plan_schema
from app.features.planner.score import load_rows

TODAY = datetime.date(2026, 12, 31)
TESTS = Path(__file__).resolve().parents[1]


class NeedsModel(Exception):
    """The words alone did not settle it."""


def no_model(*_) -> None:
    raise NeedsModel


@pytest.fixture(autouse=True)
def today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(words, "today", lambda: TODAY)


def estimate_of(question: str, index: PlaceIndex) -> str | None:
    """ "water", "sea", or None when the question is left to the rest of the planner."""
    try:
        planned = make_plan(question, index, decide=no_model)
    except NeedsModel:
        return None
    plan = planned.pending or planned.plan
    if not plan.estimate:
        return None
    return "sea" if plan.domain == "ocean" else "water"


@pytest.mark.parametrize(
    "question",
    [
        "Estimate the water level in Pune",
        "predict the groundwater depth in Pune district next October",
        "Forecast groundwater level for Satara in October 2027",
        "What is the expected water depth in Jalgaon next year?",
        "How deep will the water be in Pune next October?",
        "Can you estimate how deep the groundwater will be in Nashik in Oct 2027?",
        "What will the water level be in Latur next year",
        "estimate water level of Karad taluka",
        "पुणे में अगले साल भूजल स्तर का अनुमान बताओ",
        "अक्टूबर 2027 में सातारा में पानी कितना गहरा होगा?",
        "पुढच्या ऑक्टोबरमध्ये पुण्यात भूजल किती खोल असेल?",
        "पुण्यातील पुढील वर्षीच्या भूजल पातळीचा अंदाज सांगा",
        "सातारा जिल्ह्यात पुढच्या वर्षी पाण्याची पातळी किती असेल",
    ],
)
def test_a_water_estimate(question: str, index: PlaceIndex) -> None:
    assert estimate_of(question, index) == "water"


@pytest.mark.parametrize(
    "question",
    [
        "Estimate the Arabian Sea surface temperature",
        "predict arabian sea temperature next month",
        "How warm will the Arabian Sea be in January 2027?",
        "Forecast the sea surface temperature of the Arabian Sea next January",
        "What is the expected temperature of the Arabian Sea in January?",
        "अगले महीने अरब सागर का तापमान कितना होगा?",
        "जनवरी 2027 में अरब सागर के तापमान का अनुमान",
        "पुढच्या महिन्यात अरबी समुद्राचे तापमान किती असेल?",
        "अरबी समुद्राच्या तापमानाचा अंदाज सांगा",
    ],
)
def test_a_sea_estimate(question: str, index: PlaceIndex) -> None:
    assert estimate_of(question, index) == "sea"


@pytest.mark.parametrize(
    "question",
    [
        "predict the water level in Pune in 2030",
        "predict the water level in Pune next month",
        "How deep will the water be in Pune next summer?",
        "forecast water level in Pune next week",
        "estimate water level in Pune in May 2027",
        "estimate water level in Pune in October 2028",
        "estimate water level in Pune for the next 2 years",
        "What will the stage of extraction be in Pune next year?",
        "predict groundwater recharge in Pune next year",
        "Will Pune run out of water next year?",
        "Why will the water level fall in Pune next year?",
        "estimate water level in my village next year",
        "how deep will the water be in my well next October",
        "forecast borewell water depth in Pune",
        "predict water level in Jaipur next year",
        "predict water level in Gujarat next year",
        "predict water level in Vidarbha next year",
        "estimate water level in Maharashtra",
        "what is the water level in Pune",
        "estimate Arabian Sea salinity next month",
        "estimate Arabian Sea temperature at 100 m next month",
        "estimate Arabian Sea temperature at depth next month",
        "estimate Bay of Bengal temperature next month",
        "estimate Arabian Sea temperature next year",
        "estimate Arabian Sea temperature in 2027",
        "estimate Arabian Sea temperature in February 2027",
        "estimate Arabian Sea temperature next summer",
        "estimate Arabian Sea temperature near Mumbai next month",
        "how warm is the Arabian Sea",
        "पुण्यात अंदाजे पाण्याची पातळी किती आहे",  # "roughly", about today
        "पुणे में अगले महीने भूजल स्तर का अनुमान",
        "पुण्यात पुढच्या आठवड्यात पाण्याची पातळी किती असेल",
        "2030 मध्ये पुण्यात भूजल किती खोल असेल",
        "अगले साल पुणे में भूजल दोहन कितना होगा",
    ],
)
def test_everything_else_is_left_alone(question: str, index: PlaceIndex) -> None:
    assert estimate_of(question, index) is None


def test_next_month_is_counted_from_today(index: PlaceIndex, monkeypatch) -> None:
    monkeypatch.setattr(words, "today", lambda: datetime.date(2027, 1, 5))
    assert estimate_of("predict arabian sea temperature next month", index) is None
    assert estimate_of("predict arabian sea temperature next January", index) is None
    assert estimate_of("predict water level in Pune next year", index) is None
    assert estimate_of("predict water level in Pune next October", index) == "water"


def test_no_listed_question_becomes_an_estimate(index: PlaceIndex) -> None:
    rows = [row for path in TESTS.glob("*.jsonl") for row in load_rows(path)]
    assert len(rows) > 400
    assert [r.q for r in rows if estimate_of(r.q, index)] == []


def test_a_follow_up_is_a_new_question(index: PlaceIndex) -> None:
    first = make_plan("estimate water level in Pune", index, decide=no_model).plan
    seen = {}

    def decide(text: str, questions: dict) -> None:
        seen.update(questions)
        raise NeedsModel

    with pytest.raises(NeedsModel):
        draft_plan("and for Satara?", index, None, first, decide)
    assert "follow_up" not in seen


def test_no_model_is_shown_the_estimate_field(index: PlaceIndex) -> None:
    assert "estimate" not in str(plan_schema())
    first = make_plan("estimate water level in Pune", index, decide=no_model).plan
    prompts = []

    def generate(system: str, prompt: str, schema: dict) -> str:
        prompts.append(system + prompt)
        return '{"action": "refuse", "language": "en", "estimate": true}'

    planned = make_plan("and in 2030?", index, previous=first, generate=generate)
    assert '"estimate"' not in prompts[0]
    assert not planned.plan.estimate
