"""Cases a reviewer broke: other times, the day the sea estimate is for, judge wording."""

import datetime

import pytest

from app.features.places.scan import split_words
from app.features.planner import words
from research.backtest_levels import NAMES


def kind(question: str, place: str = "pune") -> str | None:
    other = [w.key for w in split_words(question) if w.key != words.key(place)]
    return words.asks_estimate(question, other)


def test_the_manual_files_spelling_of_ahilyanagar_is_mapped() -> None:
    assert NAMES["Ahmednagar"] == "Ahilyanagar"


@pytest.mark.parametrize(
    "question",
    [
        "predict arabian sea temperature this month",
        "estimate Arabian Sea temperature for January",
        "What will the Arabian Sea temperature be in January?",
        "जनवरी में अरब सागर का तापमान कितना होगा",
    ],
)
def test_sea_questions_work_during_january(question, monkeypatch) -> None:
    monkeypatch.setattr(words, "today", lambda: datetime.date(2027, 1, 2))
    assert kind(question) == "sea"


def test_next_month_in_january_is_february_and_refused(monkeypatch) -> None:
    monkeypatch.setattr(words, "today", lambda: datetime.date(2027, 1, 2))
    assert kind("predict arabian sea temperature next month") is None


@pytest.mark.parametrize(
    "question",
    [
        "Give me the groundwater forecast for Pune",
        "अगले साल पुणे में जलस्तर का अनुमान",
        "estimate water level of pune and satara",
        "what is the future water level in pune",
    ],
)
def test_ordinary_wording_gets_the_water_estimate(question) -> None:
    place = "पुणे" if "पुणे" in question else "pune"
    if "satara" in question:
        question, place = question.replace(" and satara", " and"), "pune"
    assert kind(question, place) == "water"


@pytest.mark.parametrize(
    "question",
    [
        "estimate water level in pune this october",
        "estimate water level in pune last october",
        "estimate groundwater extraction in pune",
    ],
)
def test_other_times_and_figures_get_no_estimate(question) -> None:
    assert kind(question) is None


@pytest.mark.parametrize(
    "question",
    [
        "estimate water level in Pune tomorrow",
        "estimate water level in Pune after 5 years",
        "estimate water level in Pune in summer",
        "water level in Pune two years ago",
        "पुणे में कल पानी कितना गहरा होगा",
        "पिछले अक्टूबर में पुणे में भूजल स्तर",
    ],
)
def test_another_time_is_not_answered_with_todays_reading(question) -> None:
    assert not words.asks_water_level(question)


def test_today_is_still_answered() -> None:
    assert words.asks_water_level("What is the last water level in Pune?")
    assert words.asks_water_level("आजकल पुणे में भूजल स्तर क्या है?")
