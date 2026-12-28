import pandas as pd
import pytest

from app.features.levels.service import summarise
from app.features.planner.words import asks_water_level
from ingest.ingest_levels import DEPTH, TIME, clean


def _raw(station: str, when: str, value: float) -> dict:
    return {
        "Agency": "CGWB",
        "Station": station,
        "Latitude": 18.5,
        "Longitude": 73.8,
        "District": "Ahmadnagar",
        TIME: when,
        DEPTH: value,
    }


def test_faulty_and_repeated_readings_are_left_out() -> None:
    days, left_out = clean(
        pd.DataFrame(
            [
                _raw("a", "01-12-2026 00:00", -5.0),
                _raw("a", "01-12-2026 00:00", -5.0),
                _raw("a", "01-12-2026 06:00", -7.0),
                _raw("a", "01-12-2026 12:00", 40.0),  # above ground
                _raw("a", "01-12-2026 18:00", -1792.0),
            ]
        )
    )
    assert days[["district", "day", "depth_m"]].values.tolist() == [
        ["Ahilyanagar", "2026-12-01", 6.0]
    ]
    assert left_out["outside 0 to 100 m below ground"] == 2
    assert left_out["repeated"] == 1


def test_the_change_since_may_compares_the_same_sensors() -> None:
    rows = [(s, "2026-05-10", 10.0) for s in "abc"]
    rows += [(s, "2026-12-20", 8.0) for s in "abc"]
    rows += [("new", "2026-12-20", 50.0)]  # not there in May
    found = summarise(pd.DataFrame(rows, columns=["station_id", "day", "depth_m"]))
    assert found["sensors"] == 4 and found["compared"] == 3
    assert found["change"] == 2.0  # the water came up
    assert found["depth"] == 8.0


def test_a_week_with_few_sensors_is_not_drawn() -> None:
    rows = [(s, "2026-12-07", 8.0) for s in "abcd"]
    rows += [("a", "2026-12-14", 30.0)]
    rows += [(s, "2026-12-21", 8.0) for s in "abcd"]
    found = summarise(pd.DataFrame(rows, columns=["station_id", "day", "depth_m"]))
    assert list(found["weekly"].index) == ["2026-12-07", "2026-12-21"]


def test_two_sensors_are_too_few() -> None:
    rows = [("a", "2026-12-20", 8.0), ("b", "2026-12-20", 9.0)]
    frame = pd.DataFrame(rows, columns=["station_id", "day", "depth_m"])
    assert summarise(frame) is None


@pytest.mark.parametrize(
    "question",
    [
        "water level in Pune",
        "पुण्यात भूजल पातळी किती आहे",
        "जळगाव मधील पाण्याची पातळी",
        "नागपुर में जलस्तर",
    ],
)
def test_water_level_questions_are_recognised(question: str) -> None:
    assert asks_water_level(question)


@pytest.mark.parametrize(
    "question",
    [
        "पुण्यात भूजल उपशाची पातळी किती होती?",
        "भूजल पातळी इतकी का घसरत आहे?",
        "what will the water level be next year in Pune",
        "water level in my village",
        "stage of extraction in Pune",
    ],
)
def test_other_questions_are_left_to_the_planner(question: str) -> None:
    assert not asks_water_level(question)
