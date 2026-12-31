"""Which refusals say why, so that the web fallback can tell them apart."""

import pytest
from fakes import FakeDecide

from app.features.places.matcher import PlaceIndex
from app.features.planner.planner import PlanResult, make_plan


def plan(index: PlaceIndex, question: str, **picks: object) -> PlanResult:
    return make_plan(question, index, decide=FakeDecide(**picks))


def test_the_models_refusal_says_why(index: PlaceIndex) -> None:
    result = plan(index, "rainfall in Latur", request="other_data")
    assert result.plan.action == "refuse"
    assert result.reason == "other_data" and result.risk == 0


def test_doubt_about_forecast_advice_or_topic_is_added_up(index: PlaceIndex) -> None:
    split = {"other_data": 0.7, "forecast": 0.1, "advice": 0.08, "unrelated": 0.12}
    result = plan(index, "rainfall", request=split)
    assert result.reason == "other_data" and result.risk == pytest.approx(0.3)


@pytest.mark.parametrize(
    ("question", "picks"),
    [
        ("rainfall in the Bay of Bengal", {}),  # refused by our words, not the model
        ("Pune", {"request": {"data": 0.4, "missing": 0.3, "cause": 0.3}}),  # asks
        ("Which talukas in Pune are over-exploited?", {}),
    ],
)
def test_other_stops_give_no_reason(
    index: PlaceIndex, question: str, picks: dict
) -> None:
    assert plan(index, question, **picks).reason is None
