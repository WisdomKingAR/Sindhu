"""The estimate table, built from made up readings."""

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from ingest import build_estimates


def wells(last: int = 2025) -> tuple[pd.DataFrame, pd.Series]:
    """Six wells, each 1 m deeper every year, so an average is always too shallow."""
    years = range(1985, last + 1)
    table = pd.DataFrame(
        {f"w{n}": [float(year - 1980 + n) for year in years] for n in range(6)},
        index=pd.Index(years, name="year"),
    )
    return table, pd.Series("Pune", index=table.columns)


def flat_wells() -> tuple[pd.DataFrame, pd.Series]:
    """Depth swings from year to year around 10 m, so the average beats the last one."""
    years = range(1985, 2026)
    swing = [10 + (2 if year % 4 < 2 else -2) for year in years]
    table = pd.DataFrame(
        {f"w{n}": [float(v) for v in swing] for n in range(6)},
        index=pd.Index(years, name="year"),
    )
    return table, pd.Series("Pune", index=table.columns)


def test_the_likely_range_is_the_measured_value_not_the_miss() -> None:
    """Every past estimate fell 6.5 m short, so the range lies above the estimate."""
    low, high = build_estimates.likely_range(100.0, np.array([-6.5, -6.5, -6.5]))
    assert (low, high) == (106.5, 106.5)
    # A miss is estimate minus measured: from 1 m too deep to 3 m too shallow.
    low, high = build_estimates.likely_range(10.0, np.linspace(-3.75, 1.25, 11))
    assert low == pytest.approx(9.25) and high == pytest.approx(13.25)


def test_a_district_row_is_two_years_ahead_from_the_last_ten() -> None:
    table, district = flat_wells()
    (row,) = build_estimates.water_rows(table, district, "2026-12-31")
    assert (row["place"], row["target"], row["used"]) == ("Pune", "2027-10", 6)
    assert row["value"] == pytest.approx(table.loc[2016:2025, "w0"].mean())
    assert (row["data_from"], row["data_to"]) == ("2016", "2025")
    assert row["low"] <= row["value"] <= row["high"]
    assert row["tested_miss"] < row["naive_miss"]
    assert 0 <= row["inside"] <= 1


def test_a_method_no_better_than_the_last_reading_is_not_published() -> None:
    table, district = wells()  # steadily deeper: the last reading wins
    with pytest.raises(ValueError, match="not better"):
        build_estimates.water_rows(table, district, "2026-12-31")


def test_too_few_wells_gives_no_district() -> None:
    table, district = flat_wells()
    district.iloc[:2] = "Satara"
    with pytest.raises(ValueError, match="no district"):
        build_estimates.water_rows(table, district, "2026-12-31")


def profiles(months: int = 264, floats: int = 6) -> pd.DataFrame:
    """One profile per float per month from January 2005, with a yearly cycle."""
    noise = np.random.default_rng(1).normal(0, 0.1, months)
    rows = []
    for at, month in enumerate(pd.period_range("2005-01", periods=months, freq="M")):
        temp = 27 + 2 * np.sin(month.month / 12 * 2 * np.pi) + noise[at]
        rows += [
            {
                "platform_number": n,
                "cycle_number": at,
                "t": temp,
                "time": f"{month}-15T00:00:00Z",
            }
            for n in range(floats)
        ]
    return pd.DataFrame(rows).set_index(["platform_number", "cycle_number"])


def test_the_sea_row_is_for_january_2027_from_data_to_december_2026() -> None:
    row = build_estimates.sea_row(profiles(), "2026-12-31")
    assert (row["target"], row["data_from"], row["data_to"]) == (
        "2027-01",
        "2005-01-15",
        "2026-12-15",
    )
    assert row["used"] == 6
    assert row["low"] <= row["value"] <= row["high"]
    assert row["tested_miss"] < row["naive_miss"]


def test_a_missing_december_stops_the_sea_estimate() -> None:
    with pytest.raises(ValueError, match="2026-12"):
        build_estimates.sea_row(profiles(months=263), "2026-12-31")


def test_the_build_replaces_its_old_rows_and_nothing_else(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 't.db').as_posix()}")
    table, district = flat_wells()
    rows = build_estimates.water_rows(table, district, "2026-12-31")
    sea = build_estimates.sea_row(profiles(), "2026-12-31")
    on = {"water": "2026-12-30", "sea": "2026-12-31"}
    for _ in range(2):
        with engine.begin() as connection:
            build_estimates.save(connection, [*rows, sea], on)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM estimate")).scalar() == 2
        sources = connection.execute(
            text("SELECT source_id, url, retrieved_on FROM source ORDER BY 1")
        ).all()
    assert [s[0] for s in sources] == ["argo_surface", "nwdp_gw_manual"]
    assert all(url.startswith("https://") for _, url, _ in sources)
    with engine.begin() as connection, pytest.raises(ValueError):
        build_estimates.save(connection, [], on)  # an empty build keeps the old
    engine.dispose()


@pytest.mark.parametrize(
    "reply", [OSError("down"), b"platform_number\nunits\n"], ids=["fails", "empty"]
)
def test_a_bad_refresh_keeps_the_saved_month(tmp_path, monkeypatch, reply) -> None:
    saved = tmp_path / "surface_2026-12.csv"
    saved.write_bytes(b"platform_number\nunits\n1\n2\n")

    def request(first: str, last: str) -> bytes:
        assert (first, last) == ("2026-12-01", "2027-01-01")
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(build_estimates.backtest_sea, "FOLDER", tmp_path)
    monkeypatch.setattr(build_estimates.backtest_sea, "request", request)
    build_estimates.refresh_latest()
    assert saved.read_bytes() == b"platform_number\nunits\n1\n2\n"
