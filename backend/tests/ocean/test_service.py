"""Ocean answers from a tiny made-up database. No network."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.core.schema import Chart, QueryPlan, Source
from app.features.ocean import service
from ingest.ingest_assessments import create_tables


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    path = tmp_path / "t.db"
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with engine.begin() as connection:
        create_tables(connection)
    engine.dispose()

    connection = sqlite3.connect(path)
    connection.execute(
        "INSERT INTO source VALUES ('argo_gdac', 'Argo GDAC',"
        " 'https://doi.org/10.17882/42182', '2026-12-27', NULL)"
    )
    # (profile, float, time, temperature offset)
    for profile, wmo, time, offset in [
        ("1_001", "1", "2024-01-10T00:00:00Z", 0.0),
        ("2_001", "2", "2024-03-05T00:00:00Z", 2.0),
        ("1_002", "1", "2025-02-01T00:00:00Z", 4.0),
    ]:
        connection.execute(
            "INSERT INTO argo_profile VALUES (?, ?, 1, ?, 15.0, 65.0,"
            " 'Arabian Sea', 'D', 'argo_gdac')",
            (profile, wmo, time),
        )
        for pres, temp in [(5, 28.0), (15, 27.0), (25, 26.0), (200, 15.0)]:
            connection.execute(
                "INSERT INTO argo_level VALUES (?, ?, ?, ?)",
                (profile, pres, temp + offset, 36.0),
            )
    connection.commit()
    yield connection
    connection.close()


def plan(intent: str, **fields: object) -> QueryPlan:
    base = {
        "action": "query",
        "language": "en",
        "domain": "ocean",
        "intent": intent,
        "metric": None if intent == "float_map" else "temp_c",
        "basin": "Arabian Sea",
    }
    return QueryPlan(**(base | fields))


def check_shape(result: dict) -> None:
    assert set(result) == {"status", "text", "chart", "sources", "warnings"}
    Chart(**result["chart"])
    for source in result["sources"]:
        Source(**source)


def test_profile_is_one_average_on_standard_levels(conn: sqlite3.Connection) -> None:
    result = service.run(plan("profile", years=[2024]), "en", conn)
    check_shape(result)
    chart = result["chart"]
    assert chart["kind"] == "profile" and chart["invert_y"]
    # 10 and 20 dbar lie between readings. 50 to 150 sit in a 175 dbar hole.
    assert chart["series"][0]["y"] == [10, 20, 200]
    assert chart["x"] == [28.5, 27.5, 16.0]
    assert "2 readings" in result["text"] and "2 floating" in result["text"]
    assert result["sources"][0]["period"] == "2024-01-10 to 2024-03-05"


def test_timeseries_leaves_empty_months_empty(conn: sqlite3.Connection) -> None:
    result = service.run(plan("timeseries", years=[2024]), "en", conn)
    check_shape(result)
    chart = result["chart"]
    assert chart["kind"] == "line"
    assert chart["x"][:3] == ["2024-01", "2024-02", "2024-03"]
    assert chart["series"][0]["y"][:3] == [28.0, None, 30.0]
    assert chart["series"][1]["y"][:3] == [1, 0, 1]
    # A count of readings must not be drawn on the temperature axis.
    assert [series.get("table_only", False) for series in chart["series"]] == [
        False,
        True,
    ]


def test_float_map_is_a_table(conn: sqlite3.Connection) -> None:
    result = service.run(plan("float_map", years=[2024]), "en", conn)
    check_shape(result)
    chart = result["chart"]
    assert chart["kind"] == "table"
    assert chart["x"] == ["1 (2024-01-10)", "2 (2024-03-05)"]
    assert [series["y"] for series in chart["series"]] == [
        [1, 1],
        [15.0, 15.0],
        [65.0, 65.0],
    ]


def test_no_date_means_latest_year(conn: sqlite3.Connection) -> None:
    result = service.run(plan("float_map"), "en", conn)
    assert result["chart"]["x"] == ["1 (2025-02-01)"]
    assert any("2025" in warning for warning in result["warnings"])


def test_dates_and_separate_years(conn: sqlite3.Connection) -> None:
    march = plan("float_map", date_from="2024-03-05", date_to="2024-03-05")
    assert service.run(march, "en", conn)["chart"]["x"] == ["2 (2024-03-05)"]
    both = service.run(plan("timeseries", years=[2025, 2023]), "en", conn)
    assert all(month.startswith("2025") for month in both["chart"]["x"])
    assert any("2024-01-10" in warning for warning in both["warnings"])


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_local_templates_fill_the_same_numbers(
    conn: sqlite3.Connection, lang: str
) -> None:
    result = service.run(plan("profile", years=[2024]), lang, conn)
    assert "28.50" in result["text"] and "200" in result["text"]
    assert not result["text"].isascii()


def test_beta_language_gets_english_and_a_warning(conn: sqlite3.Connection) -> None:
    result = service.run(plan("profile", years=[2024]), "gu", conn)
    assert result["text"].isascii() or "°" in result["text"]
    assert any("English" in warning for warning in result["warnings"])


@pytest.mark.parametrize(
    "bad",
    [
        {"intent": "profile", "years": [2019]},
        {"intent": "value"},
    ],
)
def test_refusals(conn: sqlite3.Connection, bad: dict) -> None:
    result = service.run(plan(**bad), "en", conn)
    assert result["status"] == "refuse"
    assert result["chart"] is None and result["sources"] == []


def test_empty_database_refuses(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM argo_profile")
    assert service.run(plan("profile"), "en", conn)["status"] == "refuse"


def test_faulty_float_salinity_is_left_out_but_not_its_temperature(
    conn: sqlite3.Connection,
) -> None:
    bad = service.BAD_SALINITY_WMO
    conn.execute(
        "INSERT INTO argo_profile VALUES ('bad', ?, 1, '2024-02-01T00:00:00Z',"
        " 15.0, 65.0, 'Arabian Sea', 'D', 'argo_gdac')",
        (bad,),
    )
    conn.execute("INSERT INTO argo_level VALUES ('bad', 10, 40.0, 20.0)")
    salt = service.run(plan("profile", metric="psal", years=[2024]), "en", conn)
    assert salt["chart"]["x"][0] == 36.0
    assert any(bad in w for w in salt["warnings"])
    heat = service.run(plan("profile", years=[2024]), "en", conn)
    assert "3 readings" in heat["text"]
    assert not any(bad in w for w in heat["warnings"])


def test_temperature_at_15_dbar(conn: sqlite3.Connection) -> None:
    result = service.run(plan("profile", years=[2024], depth_dbar=15), "en", conn)
    assert (
        "about 15 metres down, the water temperature (°C) is 28.00. Based on 2"
        in result["text"]
    )
    assert result["chart"]["series"][0]["y"] == [10, 20, 200]  # the chart is unchanged


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_a_depth_we_cannot_give_is_said(conn: sqlite3.Connection, lang: str) -> None:
    deep = service.run(plan("profile", years=[2024], depth_dbar=100), lang, conn)
    monthly = service.run(plan("timeseries", years=[2024], depth_dbar=100), lang, conn)
    assert any("100 " in w for w in deep["warnings"])
    assert any("100 " in w for w in monthly["warnings"])


def test_a_named_place_gets_the_whole_sea_note(conn: sqlite3.Connection) -> None:
    near = [{"level": "district", "name": "Ratnagiri"}]
    result = service.run(plan("profile", years=[2024], places=near), "en", conn)
    assert any("whole Arabian Sea" in w for w in result["warnings"])


def test_the_deepest_reading_counts_only_at_the_end_of_our_data(
    conn: sqlite3.Connection,
) -> None:
    for profile in ("1_001", "2_001", "1_002"):
        conn.execute("INSERT INTO argo_level VALUES (?, 498, 10.0, 36.0)", (profile,))
    edge = service.run(plan("profile", years=[2024], depth_dbar=500), "en", conn)
    assert "about 500 metres down, the water temperature (°C) is 10.00" in edge["text"]
    assert any("stop at about 500 metres" in w for w in edge["warnings"])
    deeper = service.run(plan("profile", years=[2024], depth_dbar=600), "en", conn)
    assert any("no average for 600 metres" in w for w in deeper["warnings"])
