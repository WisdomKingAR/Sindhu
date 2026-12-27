"""Years, dates and limits read from the question by code."""

import datetime

import pytest

from app.features.planner import words


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Pune in 2024", [2024]),
        ("२०२३ मध्ये पुणे", [2023]),
        ("2025मध्ये", [2025]),
        ("2023 and 2025", [2023, 2025]),
        ("2023-24 assessment", [2023, 2024]),
        ("in 2018", [2018]),
        ("float 2902203 position", []),
        ("top 5 talukas", []),
    ],
)
def test_years(question: str, expected: list[int]) -> None:
    assert words.years(question) == expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("change from 2023 to 2025", [2023, 2024, 2025]),
        ("2023 से 2025 तक", [2023, 2024, 2025]),
        ("2023 and 2025", [2023, 2025]),
        ("since 2024", [2024, 2025]),
        ("2024 पासून", [2024, 2025]),
        ("over the years", [2023, 2024, 2025]),
        ("2024 से अब तक", [2024, 2025]),
        ("over the last 2 years", [2024, 2025]),
        ("water taken from Pune in 2023", [2023]),
    ],
)
def test_trend_years(question: str, expected: list[int]) -> None:
    assert words.trend_years(question, (2023, 2024, 2025)) == expected


@pytest.mark.parametrize(
    ("question", "start", "end"),
    [
        ("salinity in June 2024", "2024-06-01", "2024-06-30"),
        ("फरवरी 2024 में", "2024-02-01", "2024-02-29"),
        ("ऑक्टोबर 2025 मध्ये", "2025-10-01", "2025-10-31"),
        ("डिसेंबरमध्ये तापमान", "2025-12-01", "2025-12-31"),
        ("March to June 2024", "2024-03-01", "2024-06-30"),
        ("Nov 2023 to Feb 2024", "2023-11-01", "2024-02-29"),
        ("in 2024", "2024-01-01", "2024-12-31"),
        ("2023 and 2024", "2023-01-01", "2024-12-31"),
    ],
)
def test_ocean_dates(question: str, start: str, end: str) -> None:
    got = words.ocean_dates(question, latest=2025)
    assert got == (datetime.date.fromisoformat(start), datetime.date.fromisoformat(end))


@pytest.mark.parametrize(
    "question", ["how warm is it", "you may see floats", "2023 and 2025", "समुद्र मे"]
)
def test_no_dates(question: str) -> None:
    assert words.ocean_dates(question, latest=2025) is None


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Top 5 districts in 2024", 5),
        ("ten talukas", 10),
        ("पाँच तालुका", 5),
        ("दहा जिल्हे", 10),
        ("१५ तालुके", 15),
        ("which one is highest", 20),
        ("top 5000", 20),
        ("which talukas", 20),
        ("5 most stressed talukas", 5),
        ("पुणे के तालुके बता दो", 20),
        ("talukas above 70%", 20),
        ("top districts over the last 3 years", 20),
        ("the first 2 years", 20),
        ("talukas 2023 in 2 parts", 20),
    ],
)
def test_limit(question: str, expected: int) -> None:
    assert words.limit(question) == expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [("ગુજરાતી", "gu"), ("ಕನ್ನಡ", "kn"), ("മലയാളം", "ml"), ("पुणे", None)],
)
def test_script_language(question: str, expected: str | None) -> None:
    assert words.script_language(question) == expected


def test_two_districts_do_not_limit_a_list_of_talukas() -> None:
    assert words.named_limit("talukas in two districts", "unit") is None
    assert words.named_limit("two districts", "district") == 2
