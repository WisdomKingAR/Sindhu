"""The planner after the year turns, with the date faked to 2027."""

import datetime
import json

import pytest

from app.features.planner import prompt
from app.features.planner.planner import make_plan


class In2027(datetime.date):
    @classmethod
    def today(cls) -> "In2027":
        return cls(2027, 1, 2)


@pytest.fixture(autouse=True)
def _in_2027(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prompt.datetime, "date", In2027)


def no_model(*_: object) -> dict:
    raise AssertionError("a water level question needs no model")


@pytest.mark.parametrize("year", [2026, 2027])
def test_a_water_level_year_is_left_to_the_sensor_answer(index, year: int) -> None:
    question = f"water level in Pune in {year}"
    plan = make_plan(question, index, decide=no_model).plan
    assert plan.action == "query" and plan.years == [year]


def ocean_plan(index, **fields: object):
    reply = {
        "action": "query",
        "language": "en",
        "domain": "ocean",
        "intent": "profile",
        "metric": "temp_c",
        "basin": "Arabian Sea",
    } | fields
    return make_plan(
        "sea temperature",
        index,
        generate=lambda *_: json.dumps(reply),
    ).plan


def test_the_new_year_is_an_ocean_year(index) -> None:
    assert ocean_plan(index, years=[2027]).action == "query"


def test_a_year_before_the_data_is_refused_without_claiming_2027(index) -> None:
    plan = ocean_plan(index, years=[2019])
    assert plan.action == "refuse"
    assert "from 2023 up to the latest update" in plan.message
