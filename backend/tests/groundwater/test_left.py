"""Water left and use by one sector, worked out from a made up table."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, create_engine, text

from app.core.schema import Place, QueryPlan
from app.features.groundwater.executor import execute

UNITS = [("u1", "Alpha", "One"), ("u2", "Alpha", "Two"), ("u3", "Beta", "Three")]
# unit, extractable, pumped, industry
ROWS = [("u1", 100, 40, 1), ("u2", 50, None, 2), ("u3", 30, 45, 9)]


@pytest.fixture
def conn() -> Iterator[Connection]:
    engine = create_engine("sqlite://")
    with engine.connect() as connection:
        for sql in (
            "CREATE TABLE unit (unit_id, state, district, unit_name)",
            "CREATE TABLE source (source_id, title, url, retrieved_on)",
            (
                "CREATE TABLE gw_assessment (unit_id, assessment_year, recharge_ham,"
                " extractable_ham, extract_irrigation_ham, extract_domestic_ham,"
                " extract_industrial_ham, extract_total_ham, assessed_as, stage_pct,"
                " category, source_id)"
            ),
            "INSERT INTO source VALUES ('s', 't', 'https://x', '2026-01-01')",
        ):
            connection.execute(text(sql))
        for unit, district, name in UNITS:
            connection.execute(
                text("INSERT INTO unit VALUES (:u, 'Maharashtra', :d, :n)"),
                {"u": unit, "d": district, "n": name},
            )
        for unit, usable, pumped, industry in ROWS:
            connection.execute(
                text(
                    "INSERT INTO gw_assessment VALUES (:u, 2025, 1, :e, 1, 1, :i,"
                    " :p, 'taluka', 1, 'safe', 's')"
                ),
                {"u": unit, "e": usable, "p": pumped, "i": industry},
            )
        yield connection
    engine.dispose()


def district(name: str) -> Place:
    return Place(level="district", name=name, state="Maharashtra")


def run(conn: Connection, places: list[Place], language: str = "en", **fields):
    fields = {"intent": "value", "metric": "left_ham"} | fields
    plan = QueryPlan(
        action="query",
        language=language,
        domain="groundwater",
        places=places,
        **fields,
    )
    return execute(plan, conn)


def test_left_is_usable_minus_pumped_over_rows_with_both(conn: Connection) -> None:
    got = run(conn, [district("Alpha")])
    assert got.chart["series"][0]["y"] == [60]  # 100 - 40, not 150 - 40
    assert "usable water minus water pumped" in got.text
    assert "60.00" in got.text
    assert any("not water stored underground" in w for w in got.warnings)
    assert any("no value" in w for w in got.warnings)


@pytest.mark.parametrize(
    ("language", "words"),
    [("en", "more was pumped"), ("hi", "अधिक निकाला"), ("mr", "जास्त उपसले")],
)
def test_a_negative_amount_reads_as_more_pumped(
    conn: Connection, language: str, words: str
) -> None:
    got = run(conn, [district("Beta")], language)
    assert words in got.text and "15.00" in got.text
    assert "-15" not in got.text
    assert got.chart["series"][0]["y"] == [-15]


def test_least_left_ranks_the_overdrawn_district_first(conn: Connection) -> None:
    state = Place(level="state", name="Maharashtra", state="Maharashtra")
    got = run(
        conn,
        [state],
        intent="rank",
        group_by="district",
        lowest_first=True,
    )
    assert got.chart["x"] == ["Beta", "Alpha"]


def test_a_sector_is_ranked_by_its_own_figure(conn: Connection) -> None:
    state = Place(level="state", name="Maharashtra", state="Maharashtra")
    got = run(
        conn,
        [state],
        intent="rank",
        group_by="district",
        metric="extract_industrial_ham",
    )
    assert got.chart["x"] == ["Beta", "Alpha"]
    assert got.chart["series"][0]["y"] == [9, 3]
    assert "industry" in got.text
