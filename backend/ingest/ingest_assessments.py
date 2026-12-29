"""Load Maharashtra groundwater assessments into the database.

Run from backend/:  python -m ingest.ingest_assessments [--db PATH]

Figures come from tables extracted from the published report PDFs. It is safe to
run again: the Maharashtra rows are replaced inside one transaction, and nothing
changes if a total does not match the state report.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

from sqlalchemy import Connection, create_engine, text

from app.core.config import Settings

BACKEND = Path(__file__).resolve().parents[1]
CSV_PATH = BACKEND.parent / "data" / "tables" / "all_states_taluka.csv"
ALIASES_PATH = Path(__file__).with_name("aliases.csv")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")

# Read the default only. Building Settings() would demand a Gemini key.
DEFAULT_URL: str = Settings.model_fields["ingest_database_url"].default
DEFAULT_DB = BACKEND / DEFAULT_URL.removeprefix("sqlite:///")

STATE = "Maharashtra"
STATE_CODE = "mh"
RETRIEVED_ON = "2026-12-27"

# (title on the report's cover, download link from data/README.txt)
REPORTS = {
    2023: (
        "Report on the Dynamic Groundwater Resources of Maharashtra 2023",
        (
            "https://gsda.maharashtra.gov.in/wp-content/uploads/2025/02/"
            "GWRE-State-Report-2022-23_compressed.pdf"
        ),
    ),
    2024: (
        "Report on Dynamic Ground Water Resources of Maharashtra 2024",
        (
            "https://gsda.maharashtra.gov.in/wp-content/uploads/2025/11/"
            "Maharashtra-GWRE-2024.pdf"
        ),
    ),
    2025: (
        "Dynamic Ground Water Resources of Maharashtra State 2025",
        "https://cgwb.gov.in/cgwbpnm/download/2114",
    ),
}

# State report totals in bcm: (extractable, extraction). 1 bcm = 100,000 ham.
EXPECTED_BCM = {2023: (30.95, 16.66), 2024: (31.15, 16.50), 2025: (31.99, 16.57)}
HAM_PER_BCM = 100_000

# Older spellings in the 2023 and 2024 reports -> the 2025 names.
DISTRICT_RENAMES = {
    "Ahmednagar": "Ahilyanagar",
    "Aurangabad": "Chhatrapati Sambhajinagar",
    "Osmanabad": "Dharashiv",
    "Yawatmal": "Yavatmal",
}
UNIT_RENAMES = {
    "aurangabad": "Chhatrapati Sambhajinagar",
    "osmanabad": "Dharashiv",
    "nsolapur": "N.Solapur",
    "ssolapur": "S.Solapur",
}
# Written as "Sub Andheri" under district Mumbai before 2025.
SUBURBAN_UNITS = {
    "sub andheri": "Andheri",
    "sub borivali": "Borivali",
    "sub kurla": "Kurla",
}

# Database column -> CSV column.
NUMBER_COLUMNS = {
    "recharge_ham": "recharge_total_ham",
    "extractable_ham": "extractable_ham",
    "extract_irrigation_ham": "extract_irrigation_ham",
    "extract_domestic_ham": "extract_domestic_ham",
    "extract_industrial_ham": "extract_industrial_ham",
    "extract_total_ham": "extract_total_ham",
    "stage_pct": "stage_pct",
}


def place_names(district: str, unit: str) -> tuple[str, str]:
    """Return the 2025 district and unit names for a row from any year."""
    key = unit.strip().lower()
    if key in SUBURBAN_UNITS:
        return "Mumbai Sub", SUBURBAN_UNITS[key]
    district = district.strip()
    return (
        DISTRICT_RENAMES.get(district, district),
        UNIT_RENAMES.get(key, unit.strip()),
    )


def to_number(value: str) -> float | None:
    """An empty cell is missing, which is not the same as zero."""
    return float(value) if value.strip() else None


def read_rows(csv_path: Path) -> tuple[list[dict], list[dict]]:
    """Turn the CSV into unit rows and assessment rows for Maharashtra."""
    with csv_path.open(encoding="utf-8-sig", newline="") as file:
        source_rows = [r for r in csv.DictReader(file) if r["state"].strip() == STATE]
    unknown = sorted({r["year"].strip() for r in source_rows} - set(map(str, REPORTS)))
    if unknown:
        raise ValueError(f"No report is listed for the year {', '.join(unknown)}")

    units: dict[str, dict] = {}
    assessments = []
    # Newest year first, so a unit is shown with its 2025 spelling.
    for row in sorted(source_rows, key=lambda r: int(r["year"]), reverse=True):
        year = int(row["year"])
        district, name = place_names(row["district"], row["unit"])
        unit_id = f"{STATE_CODE}|{district.lower()}|{name.lower()}"
        units.setdefault(
            unit_id,
            {
                "unit_id": unit_id,
                "state": STATE,
                "district": district,
                "unit_name": name,
                "unit_type": "taluka",
            },
        )
        assessments.append(
            {
                "unit_id": unit_id,
                "assessment_year": year,
                "assessed_as": row["assessed_as"] or None,
                "category": row["category"] or None,
                "source_id": f"gw_{STATE_CODE}_{year}",
                **{col: to_number(row[src]) for col, src in NUMBER_COLUMNS.items()},
            }
        )
    return list(units.values()), assessments


def read_aliases(aliases_path: Path, units: list[dict]) -> list[dict]:
    """Read place spellings and reject any that point at a place not loaded."""
    with aliases_path.open(encoding="utf-8-sig", newline="") as file:
        aliases = list(csv.DictReader(file))

    known = {("state", "", STATE)}
    for unit in units:
        known.add(("district", unit["district"], unit["district"]))
        known.add(("unit", unit["district"], unit["unit_name"]))
    for row in aliases:
        place = (row["level"], row["district"], row["canonical"])
        if row["state"] != STATE or place not in known:
            raise ValueError(f"Alias points at an unknown place: {row}")
    return aliases


def create_tables(connection: Connection) -> None:
    """Run schema.sql, skipping anything that already exists."""
    lines = SCHEMA_PATH.read_text(encoding="utf-8").splitlines()
    sql = "\n".join(line.split("--")[0] for line in lines)
    for statement in filter(str.strip, sql.split(";")):
        for kind in ("CREATE TABLE ", "CREATE INDEX "):
            statement = statement.replace(kind, f"{kind}IF NOT EXISTS ")
        connection.execute(text(statement))


def insert(connection: Connection, table: str, rows: list[dict]) -> None:
    """Insert rows. Table and column names come from this file, never from input."""
    columns = list(rows[0])
    sql = (
        f"INSERT INTO {table} ({', '.join(columns)})"
        f" VALUES ({', '.join(':' + c for c in columns)})"
    )
    connection.execute(text(sql), rows)


def delete_old_rows(connection: Connection) -> None:
    """Remove earlier Maharashtra groundwater rows. Other data is left alone."""
    state = {"state": STATE}
    connection.execute(
        text(
            "DELETE FROM gw_assessment WHERE unit_id IN"
            " (SELECT unit_id FROM unit WHERE state = :state)"
        ),
        state,
    )
    connection.execute(text("DELETE FROM unit WHERE state = :state"), state)
    connection.execute(text("DELETE FROM place_alias WHERE state = :state"), state)
    for year in REPORTS:
        connection.execute(
            text("DELETE FROM source WHERE source_id = :id"),
            {"id": f"gw_{STATE_CODE}_{year}"},
        )


def check_totals(connection: Connection) -> None:
    """Raise if the loaded rows do not add up to the state report."""
    sql = text(
        "SELECT SUM(g.extractable_ham), SUM(g.extract_total_ham)"
        " FROM gw_assessment g JOIN unit u ON u.unit_id = g.unit_id"
        " WHERE u.state = :state AND g.assessment_year = :year"
    )
    for year, expected in EXPECTED_BCM.items():
        sums = connection.execute(sql, {"state": STATE, "year": year}).one()
        got = tuple(round((value or 0) / HAM_PER_BCM, 2) for value in sums)
        if got != expected:
            raise ValueError(
                f"{year} total check failed: got {got} bcm, expected {expected}"
            )


def load(
    db_path: Path = DEFAULT_DB,
    csv_path: Path = CSV_PATH,
    aliases_path: Path = ALIASES_PATH,
) -> int:
    """Load the data and return the number of assessment rows written."""
    units, assessments = read_rows(csv_path)
    aliases = read_aliases(aliases_path, units)
    sources = [
        {
            "source_id": f"gw_{STATE_CODE}_{year}",
            "title": title,
            "url": url,
            "retrieved_on": RETRIEVED_ON,
            "note": "Figures extracted from the report PDF.",
        }
        for year, (title, url) in REPORTS.items()
    ]

    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        with engine.begin() as connection:
            create_tables(connection)
        # Everything below is one transaction: any error undoes all of it.
        with engine.begin() as connection:
            delete_old_rows(connection)
            insert(connection, "source", sources)
            insert(connection, "unit", units)
            insert(connection, "gw_assessment", assessments)
            insert(connection, "place_alias", aliases)
            check_totals(connection)
    finally:
        engine.dispose()
    return len(assessments)


def counts(csv_path: Path = CSV_PATH) -> str:
    """How many talukas each year has, to compare with the report by eye."""
    units, assessments = read_rows(csv_path)
    years = Counter(row["assessment_year"] for row in assessments)
    listed = ", ".join(f"{year}: {years[year]}" for year in sorted(years))
    return f"{len(units)} talukas. Rows per year: {listed}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    db_path = parser.parse_args().db
    print(f"Loaded {load(db_path)} assessment rows into {db_path}")
    print(counts())


if __name__ == "__main__":
    main()
