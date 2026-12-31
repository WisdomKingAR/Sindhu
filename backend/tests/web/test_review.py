"""Faults a review found in the web answer."""

import pytest

from app.features.web import service


@pytest.mark.parametrize(
    "question",
    ["why is rainfall low in Latur", "Latur में बारिश क्यों कम है", "will it rain in Pune"],
)
def test_why_and_will_are_never_searched(question: str) -> None:
    def search(messages: list[dict]) -> dict:
        raise AssertionError("searched")

    assert service.answer(question, "en", [], search) is None


def test_a_half_character_cannot_break_the_reply() -> None:
    service._clean("rain \ud800").encode("utf-8")


@pytest.mark.parametrize(
    "question",
    [
        "What is the nitrate level in Nagpur's water?",
        "Is the water in Latur safe to drink?",
        "नागपूरच्या पाण्यात नायट्रेट किती आहे",
    ],
)
def test_water_safety_is_never_searched(question: str) -> None:
    def search(messages: list[dict]) -> dict:
        raise AssertionError("searched")

    assert service.answer(question, "en", [], search) is None
