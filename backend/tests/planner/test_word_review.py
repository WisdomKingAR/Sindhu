"""Faults a review found in the new word rules."""

from types import SimpleNamespace

import pytest

from app.core.schema import Place
from app.features.planner import decision, words


@pytest.mark.parametrize(
    "question",
    [
        "Does Latur district remain safe?",
        "लातूर में हम पानी कैसे बचा सकते हैं",
        "Latur madhe paani kasa bacha sakte hain",
    ],
)
def test_other_senses_of_left(question: str) -> None:
    assert not words.asks_left(question)


@pytest.mark.parametrize(
    "question",
    ["how much water is left in Latur", "paani kitna bacha hai Satara mein"],
)
def test_left_still_read(question: str) -> None:
    assert words.asks_left(question)


@pytest.mark.parametrize(
    "question",
    [
        "compare sea temperature at 500 m in 2024 and 2025",
        "temperature depth profile of the sea in 2024 and 2025",
    ],
)
def test_a_depth_is_not_the_yearly_surface_view(question: str) -> None:
    assert not words.asks_yearly(question)


def test_metres_are_not_a_year() -> None:
    assert words.years("sea temperature at 2000 m in 2024") == [2024]


def test_an_order_is_not_a_place_at_sea() -> None:
    found = SimpleNamespace(places=[Place(level="district", name="Draw")], region=None)
    found.ignored = []
    assert decision._named_at_sea(found, "Draw the sea temperature profile") == []
