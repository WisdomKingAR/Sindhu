import pytest

from app.features.planner.words import asks_state_report, asks_water_level

ASKED = (
    "give me details about the groundwater reserve of the entire maharashtra district "
    "and which are the district with critical ground water level and abundant ground "
    "water level"
)


def test_a_statewide_question_is_not_taken_for_a_sensor_reading() -> None:
    assert asks_state_report(ASKED, names_state=True)
    assert not asks_water_level(ASKED)


@pytest.mark.parametrize(
    "question",
    [
        "which talukas are critical",
        "how many districts are safe and how many critical",
        "is Maharashtra safe?",
        "trend of the groundwater situation in Maharashtra",
        "what is the status of floats in the sea",
    ],
)
def test_narrower_questions_go_to_the_planner(question: str) -> None:
    assert not asks_state_report(question, names_state="Maharashtra" in question)
