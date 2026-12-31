"""One figure for each year, years we do not hold, and named places."""

import pytest

from app.features.ocean import service
from tests.ocean.test_service import check_shape, conn, plan  # noqa: F401


def yearly(**fields: object):
    return plan("timeseries", yearly=True, **fields)


def test_one_figure_for_each_year_held(conn) -> None:  # noqa: F811
    result = service.run(yearly(), "en", conn)
    check_shape(result)
    chart = result["chart"]
    assert chart["kind"] == "bar"
    assert chart["x"] == ["2024", "2025"]
    assert [series["y"] for series in chart["series"]] == [[29.0, 32.0], [2, 1]]
    assert chart["series"][1]["table_only"]
    assert "29.00" in result["text"] and "32.00" in result["text"]
    assert any("differs from year to year" in w for w in result["warnings"])
    assert not any("No period" in w for w in result["warnings"])
    assert any("2025-02-01" in w for w in result["warnings"])  # 2025 is not complete


def test_a_year_is_averaged_from_readings_not_months(conn) -> None:  # noqa: F811
    conn.execute(
        "INSERT INTO argo_profile VALUES ('3_001', '3', 1, '2024-03-09T00:00:00Z',"
        " 15.0, 65.0, 'Arabian Sea', 'D', 'argo_gdac')"
    )
    conn.execute("INSERT INTO argo_level VALUES ('3_001', 5, 31.0, 36.0)")
    result = service.run(yearly(years=[2024]), "en", conn)
    assert result["chart"]["series"][0]["y"] == [29.67]  # (28 + 30 + 31) / 3
    assert not any("differs from year" in w for w in result["warnings"])


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_a_year_not_held_is_named(conn, lang: str) -> None:  # noqa: F811
    for asked in (yearly(years=[2020, 2024]), plan("profile", years=[2020, 2024])):
        result = service.run(asked, lang, conn)
        assert result["status"] == "answer"
        assert any("2020" in w for w in result["warnings"])
    none = service.run(yearly(years=[2020]), lang, conn)
    assert none["status"] == "refuse"
    assert any("2020" in w for w in none["warnings"])


def test_a_month_compared_across_years(conn) -> None:  # noqa: F811
    march = yearly(years=[2024, 2025], date_from="2024-03-01", date_to="2025-03-31")
    result = service.run(march, "en", conn)
    assert result["chart"]["x"] == ["2024"]
    assert result["chart"]["series"][0]["y"] == [30.0]  # January 2024 is not March
    assert any("Mar" in w for w in result["warnings"])
    assert any("no sea data" in w and "2025" in w for w in result["warnings"])


def test_a_month_with_no_year_is_taken_from_every_year(conn) -> None:  # noqa: F811
    january = yearly(date_from="2025-01-01", date_to="2025-01-31")
    assert service.run(january, "en", conn)["chart"]["x"] == ["2024"]


def test_pooled_years_are_said(conn) -> None:  # noqa: F811
    pooled = service.run(plan("profile", years=[2024, 2025]), "en", conn)
    assert any("2024, 2025" in w for w in pooled["warnings"])
    one = service.run(plan("profile", years=[2024]), "en", conn)
    assert not any("together" in w for w in one["warnings"])


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_named_place_is_in_the_warning(conn, lang: str) -> None:  # noqa: F811
    near = [{"level": "district", "name": "Mumbai"}]
    for asked in (yearly(places=near), plan("profile", places=near)):
        result = service.run(asked, lang, conn)
        assert any("Mumbai" in w for w in result["warnings"])
