import pytest

from app.core.schema import Place, QueryPlan
from app.features.planner.explain import explain


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("hello", "I am Sindhu"),
        ("What can you do?", "I am Sindhu"),
        ("what is semi critical?", "Semi-critical:"),
        ("what does over exploited mean", "Over-exploited:"),
        ("meaning of safe", "not about whether the water is clean to drink"),
        ("what is groundwater", "stored under the ground"),
        ("explain in simple words", "Out of every 100 litres"),
        ("सेमी क्रिटिकल म्हणजे काय", "वापर वाढत आहे"),
    ],
)
def test_a_naive_question_gets_a_plain_answer(question: str, expected: str) -> None:
    result = explain(question, None, None)
    assert result and expected in result.plan.message
    assert len(result.plan.message) < 500


@pytest.mark.parametrize(
    "question",
    [
        "which talukas are critical",
        "how many safe talukas are there",
        "is Pune safe",
        "what is the recharge of Satara",
        "what is the rainfall",
        "what is the sea temperature",
    ],
)
def test_data_questions_go_to_the_planner(question: str) -> None:
    assert explain(question, None, None) is None


PREVIOUS = QueryPlan(
    action="query",
    language="mr",
    domain="groundwater",
    intent="value",
    metric="stage_pct",
    places=[Place(level="district", name="Pune", state="Maharashtra")],
)


@pytest.mark.parametrize(
    ("question", "language"),
    [
        ("translate it to english", "en"),
        ("trnslate it to english", "en"),
        ("translate the above answer in english", "en"),
        ("in hindi please", "hi"),
        ("इंग्रजीत सांगा", "en"),
        ("translate", "en"),
    ],
)
def test_a_translate_request_repeats_the_last_answer(
    question: str, language: str
) -> None:
    result = explain(question, None, PREVIOUS)
    assert result and result.plan.language == language
    assert result.plan.places == PREVIOUS.places


@pytest.mark.parametrize(
    "question",
    ["the above", "show me that", "stage of extraction in Pune in english"],
)
def test_other_requests_are_not_translations(question: str) -> None:
    assert explain(question, None, PREVIOUS) is None
