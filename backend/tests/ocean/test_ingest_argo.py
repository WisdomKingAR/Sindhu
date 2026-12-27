"""The Argo load, checked with a tiny made-up table. No network."""

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from ingest import ingest_argo


def point(**changes: object) -> dict:
    """One measurement in the shape argopy's standard mode returns."""
    row = {
        "PLATFORM_NUMBER": 1111,
        "CYCLE_NUMBER": 7,
        "DIRECTION": "A",
        "DATA_MODE": "D",
        "TIME": pd.Timestamp("2024-01-15 06:30:00"),
        "LATITUDE": 15.0,
        "LONGITUDE": 65.0,
        "PRES": 5.0,
        "TEMP": 27.0,
        "PSAL": 36.0,
        "PRES_QC": 1,
        "TEMP_QC": 1,
        "PSAL_QC": 1,
        "POSITION_QC": 1,
        "TIME_QC": 1,
    }
    return row | changes


def frame(*rows: dict) -> pd.DataFrame:
    return pd.DataFrame(list(rows))


def test_bad_qc_points_are_dropped() -> None:
    table = frame(
        point(),
        point(PRES=10.0, TEMP_QC=4),
        point(PRES=20.0, PSAL_QC=3),
        point(PRES=30.0, POSITION_QC=4),
        point(PRES=40.0, TEMP_QC=2),
    )
    _, levels = ingest_argo.to_rows(table)
    assert [level["pres_dbar"] for level in levels] == [5.0, 40.0]


def test_missing_value_stays_missing() -> None:
    _, levels = ingest_argo.to_rows(frame(point(PSAL=float("nan"))))
    assert levels[0]["psal"] is None


def test_descending_profile_is_kept_apart_and_repeats_dropped() -> None:
    table = frame(point(), point(), point(DIRECTION="D"))
    profiles, levels = ingest_argo.to_rows(table)
    assert sorted(p["profile_id"] for p in profiles) == ["1111_007", "1111_007D"]
    assert len(levels) == 2
    assert profiles[0]["time"] == "2024-01-15T06:30:00Z"
    assert profiles[0]["basin"] == "Arabian Sea"


def test_load_twice_keeps_one_copy_and_other_rows(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    table = frame(point(), point(PRES=10.0))
    ingest_argo.load(db, [("2024-01", table)], retrieved_on="2026-01-01")
    with sqlite3.connect(db) as connection:
        connection.execute(
            "INSERT INTO source VALUES ('gw', 't', 'https://x', '2026-01-01', NULL)"
        )
    ingest_argo.load(db, [("2024-01", table)], retrieved_on="2026-02-02")

    connection = sqlite3.connect(db)
    count = "SELECT COUNT(*) FROM "
    assert connection.execute(count + "argo_profile").fetchone() == (1,)
    assert connection.execute(count + "argo_level").fetchone() == (2,)
    assert dict(connection.execute("SELECT source_id, retrieved_on FROM source")) == {
        "gw": "2026-01-01",
        "argo_gdac": "2026-02-02",
    }
    connection.close()


def test_an_empty_month_does_not_erase_a_full_one(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    db = tmp_path / "t.db"
    ingest_argo.load(db, [("2024-01", frame(point()))], retrieved_on="2026-01-01")
    empty = [("2024-01", pd.DataFrame()), ("2024-02", pd.DataFrame())]
    ingest_argo.load(db, empty, retrieved_on="2026-02-02")
    connection = sqlite3.connect(db)
    assert connection.execute("SELECT COUNT(*) FROM argo_level").fetchone() == (1,)
    connection.close()
    said = capsys.readouterr().out
    assert "2024-01" in said and "2024-02" not in said


def test_an_empty_refresh_keeps_the_saved_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(ingest_argo, "fetch_month", lambda month: frame(point()))
    ingest_argo.cached_month("2024-01", tmp_path, refresh=False)
    monkeypatch.setattr(ingest_argo, "fetch_month", lambda month: pd.DataFrame())
    table, _ = ingest_argo.cached_month("2024-01", tmp_path, refresh=True)
    assert len(table) == 1
    assert "kept" in capsys.readouterr().out


def test_month_bounds() -> None:
    assert ingest_argo.months("2023-11", "2024-02") == [
        "2023-11",
        "2023-12",
        "2024-01",
        "2024-02",
    ]
    assert ingest_argo.next_month("2024-12") == "2025-01"
    with pytest.raises(ValueError):
        ingest_argo.months("2024-02", "2024-01")
