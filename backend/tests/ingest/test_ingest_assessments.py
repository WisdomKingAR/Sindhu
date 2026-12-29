"""Checks on the Maharashtra load. Each test reads a real database in a temp folder."""

import csv
import sqlite3
from pathlib import Path

import pytest

from ingest import ingest_assessments

YEARS = (2023, 2024, 2025)


def query(db: Path, sql: str, *params: object) -> list[tuple]:
    connection = sqlite3.connect(db)
    try:
        return connection.execute(sql, params).fetchall()
    finally:
        connection.close()


@pytest.fixture(scope="module")
def db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("ingest") / "test.db"
    ingest_assessments.load(path)
    return path


def test_totals_match_state_reports(db: Path) -> None:
    rows = query(
        db,
        "SELECT assessment_year, SUM(extractable_ham) / 100000,"
        " SUM(extract_total_ham) / 100000 FROM gw_assessment"
        " GROUP BY assessment_year",
    )
    got = {year: (round(a, 2), round(b, 2)) for year, a, b in rows}
    assert got == {2023: (30.95, 16.66), 2024: (31.15, 16.50), 2025: (31.99, 16.57)}


def test_category_counts_2024(db: Path) -> None:
    rows = query(
        db,
        "SELECT category, COUNT(*) FROM gw_assessment"
        " WHERE assessment_year = 2024 GROUP BY category",
    )
    assert dict(rows) == {
        "safe": 302,
        "semi_critical": 41,
        "critical": 7,
        "over_exploited": 8,
        "saline": 1,
    }


def test_missing_stays_null(db: Path) -> None:
    sql = (
        "SELECT COUNT(*), COUNT(recharge_ham) FROM gw_assessment"
        " WHERE assessment_year = 2023"
    )
    assert query(db, sql) == [(353, 0)]


def test_saline_unit_keeps_printed_values(db: Path) -> None:
    rows = query(
        db,
        "SELECT extractable_ham, stage_pct, category FROM gw_assessment"
        " WHERE unit_id = 'mh|amravati|daryapur'",
    )
    assert rows == [(0.0, None, "saline")] * 3


def test_2024_and_2025_have_the_same_units(db: Path) -> None:
    sql = "SELECT unit_id FROM gw_assessment WHERE assessment_year = ?"
    ids_2024 = set(query(db, sql, 2024))
    assert len(ids_2024) == 359
    assert ids_2024 == set(query(db, sql, 2025))


def test_category_changes_2024_to_2025(db: Path) -> None:
    rows = query(
        db,
        "SELECT COUNT(*), SUM(a.category <> b.category) FROM gw_assessment a"
        " JOIN gw_assessment b ON b.unit_id = a.unit_id AND b.assessment_year = 2025"
        " WHERE a.assessment_year = 2024 AND a.assessed_as = b.assessed_as",
    )
    assert rows == [(356, 7)]


def test_units_use_2025_district_names(db: Path) -> None:
    districts = {d for (d,) in query(db, "SELECT DISTINCT district FROM unit")}
    assert len(districts) == 36
    assert {"Ahilyanagar", "Chhatrapati Sambhajinagar", "Dharashiv"} <= districts
    assert not districts & {"Ahmednagar", "Aurangabad", "Osmanabad", "Yawatmal"}
    for unit_id, district, name in query(
        db, "SELECT unit_id, district, unit_name FROM unit"
    ):
        assert unit_id == f"mh|{district.lower()}|{name.lower()}"


def test_one_source_per_year_and_no_broken_links(db: Path) -> None:
    rows = query(db, "SELECT url, retrieved_on FROM source ORDER BY source_id")
    assert len(rows) == 3
    assert all(url.startswith("https://") for url, _ in rows)
    assert {day for _, day in rows} == {"2026-12-27"}
    assert query(db, "PRAGMA foreign_key_check") == []
    assert query(db, "SELECT COUNT(*) FROM gw_assessment WHERE source_id IS NULL") == [
        (0,)
    ]


def test_english_alias_for_every_place(db: Path) -> None:
    aliases = set(
        query(
            db,
            "SELECT level, district, canonical FROM place_alias"
            " WHERE lang = 'en' AND alias = canonical",
        )
    )
    assert ("state", "", "Maharashtra") in aliases
    for district, name in query(db, "SELECT district, unit_name FROM unit"):
        assert ("district", district, district) in aliases
        assert ("unit", district, name) in aliases


def test_devanagari_alias_for_state_and_every_district(db: Path) -> None:
    rows = query(
        db,
        "SELECT level, canonical, alias FROM place_alias WHERE lang IN ('hi', 'mr')",
    )
    covered = {(level, name) for level, name, alias in rows if not alias.isascii()}
    assert ("state", "Maharashtra") in covered
    for (district,) in query(db, "SELECT DISTINCT district FROM unit"):
        assert ("district", district) in covered


def test_old_and_common_spellings(db: Path) -> None:
    sql = "SELECT canonical FROM place_alias WHERE alias = ? AND level = 'district'"
    assert query(db, sql, "Nasik") == [("Nashik",)]
    assert query(db, sql, "Ahmednagar") == [("Ahilyanagar",)]


def test_rerun_does_not_duplicate(tmp_path: Path) -> None:
    path = tmp_path / "twice.db"
    tables = ("source", "unit", "gw_assessment", "place_alias")

    def counts() -> list[int]:
        return [query(path, f"SELECT COUNT(*) FROM {t}")[0][0] for t in tables]

    ingest_assessments.load(path)
    first = counts()
    ingest_assessments.load(path)
    assert counts() == first
    assert first[:3] == [3, 359, 1071]


def changed_csv(folder: Path, change) -> Path:
    with ingest_assessments.CSV_PATH.open(encoding="utf-8", newline="") as file:
        rows = [change(row) for row in csv.DictReader(file)]
    path = folder / "changed.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_a_year_without_a_report_stops_the_load(tmp_path: Path) -> None:
    path = changed_csv(
        tmp_path, lambda r: r | {"year": r["year"].replace("2023", "2022")}
    )
    with pytest.raises(ValueError, match="2022"):
        ingest_assessments.read_rows(path)


def test_spaces_around_the_state_do_not_lose_rows(tmp_path: Path) -> None:
    path = changed_csv(tmp_path, lambda r: r | {"state": f" {r['state']} "})
    units, rows = ingest_assessments.read_rows(path)
    assert (len(units), len(rows)) == (359, 1071)


def test_the_load_reports_its_counts() -> None:
    assert ingest_assessments.counts() == (
        "359 talukas. Rows per year: 2023: 353, 2024: 359, 2025: 359"
    )


def test_failed_total_check_rolls_back(tmp_path: Path) -> None:
    path = tmp_path / "rollback.db"
    ingest_assessments.load(path)
    before = query(path, "SELECT * FROM gw_assessment ORDER BY 1, 2")

    with ingest_assessments.CSV_PATH.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    bad = tmp_path / "bad.csv"
    with bad.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows[1:] + [rows[0] | {"extractable_ham": "9999999"}])

    with pytest.raises(ValueError, match="total"):
        ingest_assessments.load(path, csv_path=bad)
    assert query(path, "SELECT * FROM gw_assessment ORDER BY 1, 2") == before
