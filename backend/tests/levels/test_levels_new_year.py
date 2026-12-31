"""Sensor answers when the readings run from 2026 into 2027. Made-up readings."""

import sqlite3
from collections.abc import Iterator

import pandas as pd
import pytest

from app.core.schema import Place, QueryPlan
from app.features.levels import service
from app.features.levels.service import summarise


@pytest.fixture
def conn() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE water_reading (station_id, district, day, depth_m)"
    )
    connection.execute("CREATE TABLE source (source_id, title, url, retrieved_on)")
    connection.execute(
        "INSERT INTO source VALUES ('nwdp_gw_telemetry', 't', 'https://x', 'd')"
    )
    yield connection
    connection.close()


def load(conn: sqlite3.Connection, *days: tuple[str, float]) -> None:
    conn.executemany(
        "INSERT INTO water_reading VALUES (?, 'Pune', ?, ?)",
        [(sensor, day, depth) for day, depth in days for sensor in "abc"],
    )


def ask(conn: sqlite3.Connection, *years: int) -> dict:
    plan = QueryPlan(
        action="query",
        language="en",
        domain="groundwater",
        intent="value",
        metric="water_level_m",
        places=[Place(level="district", name="Pune")],
        years=list(years) or None,
    )
    return service.run(plan, "en", conn)


ACROSS = (
    ("2026-05-10", 10.0),
    ("2026-12-20", 8.0),
    ("2027-02-10", 9.0),
)


def test_early_in_a_year_the_comparison_is_with_last_may(conn) -> None:
    load(conn, *ACROSS)
    result = ask(conn)
    assert (
        "May 2026, before the rains, the water is 1.0 metres higher" in result["text"]
    )
    assert result["sources"][0]["period"] == "2026-05-10 to 2027-02-10"


def test_after_may_the_comparison_moves_to_the_new_may(conn) -> None:
    load(conn, *ACROSS, ("2027-05-10", 12.0), ("2027-06-10", 7.0))
    assert "May 2027, before the rains, the water is 5.0" in ask(conn)["text"]


def test_during_may_the_comparison_stays_with_the_may_before(conn) -> None:
    load(conn, *ACROSS, ("2027-05-31", 12.0))
    assert (
        "May 2026, before the rains, the water is 2.0 metres deeper"
        in (ask(conn)["text"])
    )


def test_a_named_year_uses_that_years_readings_only(conn) -> None:
    load(conn, *ACROSS)
    old = ask(conn, 2026)
    assert "about 8.0 metres" in old["text"] and "20-12-2026" in old["text"]
    assert old["chart"]["x"] == ["2026-05-04", "2026-12-14"]
    assert old["sources"][0]["period"] == "2026-05-10 to 2026-12-20"
    new = ask(conn, 2027)
    assert "about 9.0 metres" in new["text"] and "May" not in new["text"]
    assert new["sources"][0]["period"] == "2027-02-10 to 2027-02-10"


def test_a_year_not_held_is_refused_with_the_years_held(conn) -> None:
    load(conn, *ACROSS)
    result = ask(conn, 2025)
    assert result["status"] == "refuse"
    assert result["text"] == "Sensor readings are held for 2026, 2027 only."


def test_a_missing_year_beside_a_held_one_is_said(conn) -> None:
    load(conn, *ACROSS)
    result = ask(conn, 2025, 2026)
    assert result["status"] == "answer"
    assert "Sensor readings are held for 2026, 2027 only." in result["warnings"]


def test_a_sensor_a_week_and_a_half_behind_still_counts() -> None:
    rows = [(f"central{n}", "2027-03-30", 5.0) for n in range(3)]
    rows += [(f"state{n}", "2027-03-20", 20.0) for n in range(4)]
    found = summarise(pd.DataFrame(rows, columns=["station_id", "day", "depth_m"]))
    assert (found["sensors"], found["depth"]) == (7, 20.0)
