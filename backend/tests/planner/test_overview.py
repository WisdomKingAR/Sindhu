import pytest

from app.features.planner import words


@pytest.mark.parametrize(
    "rest",
    [
        "give other details of",
        "give water details of district",
        "tell me about",
        "बारे में जानकारी दो",
        "बद्दल माहिती द्या",
    ],
)
def test_a_general_request_asks_for_an_overview(rest: str) -> None:
    assert words.asks_overview([words.key(word) for word in rest.split()])


@pytest.mark.parametrize(
    "rest",
    [
        "rainfall details of",
        "water quality of",
        "give details of borewell permits in",
        "what about",
        "and about",
        "give me",
        "",
    ],
)
def test_other_requests_do_not(rest: str) -> None:
    assert not words.asks_overview([words.key(word) for word in rest.split()])
