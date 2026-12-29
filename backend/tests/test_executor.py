"""The executor on the real Maharashtra rows, loaded into a temporary database."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Connection, text

from app.core.db import make_engine
from app.core.schema import Place, QueryPlan
from app.features.groundwater.executor import execute
from ingest import ingest_assessments

STATE = "Maharashtra"
MH = Place(level="state", name=STATE, state=STATE)


@pytest.fixture(scope="module")
def path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    db = tmp_path_factory.mktemp("executor") / "test.db"
    ingest_assessments.load(db)
    return db


@pytest.fixture
def conn(path: Path) -> Iterator[Connection]:
    engine = make_engine(f"sqlite:///file:{path.as_posix()}?mode=ro&uri=true")
    with engine.connect() as connection:
        yield connection
    engine.dispose()


def district(name: str) -> Place:
    return Place(level="district", name=name, state=STATE)


def unit(name: str, in_district: str) -> Place:
    return Place(level="unit", name=name, state=STATE, district=in_district)


def plan(intent: str, *places: Place, **fields: object) -> QueryPlan:
    base = {"action": "query", "language": "en", "domain": "groundwater"}
    base |= {"metric": "stage_pct", "intent": intent, "places": list(places)}
    return QueryPlan(**(base | fields))


def column(result, index: int) -> list:
    return result.chart["series"][index]["y"]


def test_over_exploited_talukas_of_jalgaon(conn: Connection) -> None:
    result = execute(
        plan(
            "rank",
            district("Jalgaon"),
            group_by="unit",
            category="over_exploited",
            years=[2025],
        ),
        conn,
    )
    assert result.status == "answer"
    assert "2 of 15 talukas" in result.text
    assert "Raver (135.34%), Yawal (109.48%)" in result.text
    assert result.chart["x"] == ["Raver", "Yawal"]
    assert column(result, 0) == [135.34, 109.48]
    assert result.chart["thresholds"] == [70, 90, 100]
    assert [s["period"] for s in result.sources] == ["2025 assessment"]
    assert result.sources[0]["url"].startswith("https://")
    assert result.row_count == 15


def test_latest_year_is_used_and_said(conn: Connection) -> None:
    result = execute(plan("value", district("Nashik")), conn)
    assert "2025" in result.text and "latest" in result.text
    assert result.chart["kind"] == "stat"
    assert result.chart["x"] == ["Nashik district"]


def test_district_stage_is_recomputed_from_sums(conn: Connection) -> None:
    sql = text(
        "SELECT 100.0 * SUM(g.extract_total_ham) / SUM(g.extractable_ham),"
        " AVG(g.stage_pct) FROM gw_assessment g JOIN unit u ON u.unit_id = g.unit_id"
        " WHERE u.district = 'Jalgaon' AND g.assessment_year = 2025"
        " AND g.extractable_ham > 0"
    )
    from_sums, average = conn.execute(sql).one()
    value = column(execute(plan("value", district("Jalgaon")), conn), 0)[0]
    assert value == round(from_sums, 2) != round(average, 2)


def test_saline_unit_is_not_zero(conn: Connection) -> None:
    result = execute(plan("value", unit("Daryapur", "Amravati")), conn)
    assert column(result, 0) == [None]
    assert "not computed" in result.text and "Saline" in result.text


def test_missing_volume_is_not_zero(conn: Connection) -> None:
    result = execute(
        plan("value", district("Pune"), metric="recharge_ham", years=[2023]), conn
    )
    assert column(result, 0) == [None]
    assert "not given" in result.text


def test_count_gives_number_and_list(conn: Connection) -> None:
    result = execute(
        plan("category_count", MH, category="over_exploited", group_by="unit"), conn
    )
    assert result.chart["kind"] == "table"
    assert set(column(result, 0)) == {"over_exploited"}
    assert f"{len(result.chart['x'])} of 359 talukas" in result.text
    assert any("different ways" in w for w in result.warnings)


def test_count_of_every_category(conn: Connection) -> None:
    result = execute(plan("category_count", MH, years=[2024]), conn)
    assert result.chart["kind"] == "bar"
    # The 2024 report: safe 302, semi critical 41, critical 7, over 8, saline 1.
    assert column(result, 0) == [302, 41, 7, 8, 1]


def test_compare_two_districts(conn: Connection) -> None:
    result = execute(plan("compare", district("Pune"), district("Nashik")), conn)
    assert result.chart["kind"] == "bar"
    assert result.chart["x"] == ["Pune district", "Nashik district"]


def test_compare_leaves_out_a_different_assessment_unit(conn: Connection) -> None:
    sql = text(
        "SELECT u.district, u.unit_name, g.assessed_as FROM gw_assessment g"
        " JOIN unit u ON u.unit_id = g.unit_id WHERE g.assessment_year = 2025"
        " AND g.assessed_as = 'urban_area' LIMIT 1"
    )
    urban_district, urban_name, _ = conn.execute(sql).one()
    result = execute(
        plan(
            "compare",
            unit("Raver", "Jalgaon"),
            unit("Yawal", "Jalgaon"),
            unit(urban_name, urban_district),
        ),
        conn,
    )
    assert len(result.chart["x"]) == 2
    assert any(urban_name in w and "not compared" in w for w in result.warnings)


def test_trend_uses_every_year(conn: Connection) -> None:
    result = execute(plan("trend", district("Nashik")), conn)
    assert result.chart["kind"] == "line"
    assert result.chart["x"] == ["2023", "2024", "2025"]
    assert len(result.sources) == 3


def test_rank_lowest_first(conn: Connection) -> None:
    query = plan("rank", MH, group_by="district", limit=3)
    low = column(execute(query.model_copy(update={"lowest_first": True}), conn), 0)
    high = column(execute(query, conn), 0)
    assert low == sorted(low) and high == sorted(high, reverse=True)
    assert low[0] < high[0]


def test_sector_split(conn: Connection) -> None:
    result = execute(
        plan("sector_split", district("Latur"), metric="extract_total_ham"), conn
    )
    assert result.chart["kind"] == "stacked"
    assert len(result.chart["series"]) == 3


def test_category_change_table(conn: Connection) -> None:
    result = execute(plan("category_change", MH, metric=None, years=[2024, 2025]), conn)
    assert result.chart["kind"] == "table"
    assert len(result.chart["x"]) == 7
    assert "7 of 356" in result.text
    assert [s["name"] for s in result.chart["series"]][:2] == [
        "2024 category",
        "2025 category",
    ]


def test_no_rows_is_a_refusal(conn: Connection) -> None:
    result = execute(plan("value", unit("Nowhere", "Pune")), conn)
    assert result.status == "refuse" and result.chart is None


def test_hindi_and_marathi_templates(conn: Connection) -> None:
    for language, word in (("hi", "आकलन"), ("mr", "मूल्यांकन")):
        query = plan("value", district("Nashik"), language=language)
        assert word in execute(query, conn).text


def test_database_is_read_only(conn: Connection) -> None:
    with pytest.raises(Exception, match="readonly"):
        conn.execute(text("DELETE FROM unit"))


def test_details_of_a_place_are_said_in_plain_words(conn: Connection) -> None:
    text = execute(plan("value", district("Amravati"), overview=True), conn).text
    assert "crore litres" in text and "ham" not in text
    assert "Of every 100 litres" in text and ", are pumped" not in text
    assert "• Actually pumped out: " in text
