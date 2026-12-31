"""Load groundwater sensor readings from the National Water Data Portal.

Run from backend/:  python -m ingest.ingest_levels [--refresh]

The portal publishes one file per agency with a reading every six hours. Depth is
written as a negative number of metres (below ground). Cleaning rule:
a reading is kept only if it is between 0 and 100 metres below ground, and a repeated
sensor and time is counted once. Positive values and very deep ones are sensor faults.
What is kept becomes one row per sensor per day (that day's middle value).
"""

import argparse
import datetime
import urllib.request
from pathlib import Path

import pandas as pd
from sqlalchemy import Connection, create_engine, text

from ingest.ingest_assessments import BACKEND, DEFAULT_DB, create_tables, insert

LEVEL_DIR = BACKEND.parent / "data" / "levels"
PORTAL = "https://nwdp.nwic.gov.in/dataset"
FILES = {
    "gwl_tel_6_hourly_cgwb_mh_2026_2030.csv": (
        "3782ba15-9b12-46a8-ae44-410b1f84020e/resource/"
        "53d52a41-1853-449a-b54c-566054a5ad58"
    ),
    "gwl_tel_6_hourly_maharashtra_gw_mh_2026_2030.csv": (
        "3e0f97ab-5bf6-498f-96c5-7b23dfdb9a70/resource/"
        "7a821ef4-b73b-4243-9a42-4f1a6f300230"
    ),
}
SOURCE_ID = "nwdp_gw_telemetry"
SOURCE_TITLE = (
    "National Water Data Portal: groundwater level telemetry, Maharashtra (CGWB and"
    " state groundwater department)"
)
SOURCE_URL = (
    "https://nwdp.nwic.gov.in/dataset/ground-water-level-telemetry-daily-maharashtra-gw"
)
DEPTH = "Groundwater Level Telemetry 6 Hourly (meter)"
TIME = "Data Acquisition Time"
MAX_DEPTH_M = 100
# The portal's district names, where ours differ.
DISTRICTS = {
    "Ahmadnagar": "Ahilyanagar",
    "Aurangabad": "Chhatrapati Sambhajinagar",
    "Buldana": "Buldhana",
    "Osmanabad": "Dharashiv",
    "Sindudurg": "Sindhudurg",
}


def download(name: str, folder: Path) -> None:
    """Fetch one file. It is written aside first, so a broken download changes nothing."""
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / f"{name}.part"
    urllib.request.urlretrieve(f"{PORTAL}/{FILES[name]}/download/{name}", part)
    part.replace(folder / name)


def clean(table: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """One row per sensor per day, and a count of what was left out and why."""
    table = table.assign(
        when=pd.to_datetime(table[TIME], format="%d-%m-%Y %H:%M", errors="coerce"),
        depth_m=-pd.to_numeric(table[DEPTH], errors="coerce"),
        district=table["District"].str.strip().replace(DISTRICTS),
        # Some names are shared by different wells, so the position is part of the id.
        # Joined by column: row by row took minutes and 3.7 GB on a laptop.
        station_id=table["Agency"]
        .astype(str)
        .str.cat(table[["Station", "Latitude", "Longitude"]].astype(str), sep="|"),
    )
    unreadable = table["when"].isna() | table["depth_m"].isna()
    faulty = ~unreadable & ~table["depth_m"].between(0, MAX_DEPTH_M, inclusive="right")
    kept = table[~unreadable & ~faulty]
    repeated = kept.duplicated(["station_id", "when"])
    kept = kept[~repeated].assign(day=lambda t: t["when"].dt.strftime("%Y-%m-%d"))
    days = (
        kept.groupby(["station_id", "day"], as_index=False)
        .agg(
            station=("Station", "first"),
            agency=("Agency", "first"),
            district=("district", "first"),
            depth_m=("depth_m", "median"),
        )
        .assign(source_id=SOURCE_ID)
    )
    left_out = {
        "unreadable": int(unreadable.sum()),
        "outside 0 to 100 m below ground": int(faulty.sum()),
        "repeated": int(repeated.sum()),
    }
    return days.round({"depth_m": 3}), left_out


def replace_readings(connection: Connection, days: pd.DataFrame, on: str) -> None:
    """Swap every reading. An empty load changes nothing."""
    if days.empty:
        raise ValueError("no readings to load, so the old ones are kept")
    connection.execute(
        text(
            "INSERT INTO source (source_id, title, url, retrieved_on, note)"
            " VALUES (:id, :title, :url, :on, :note) ON CONFLICT (source_id)"
            " DO UPDATE SET retrieved_on = excluded.retrieved_on"
        ),
        {
            "id": SOURCE_ID,
            "title": SOURCE_TITLE,
            "url": SOURCE_URL,
            "on": on,
            "note": "Licence shown on the portal: Other (Open). Faulty readings removed.",
        },
    )
    connection.execute(text("DELETE FROM water_reading"))
    insert(connection, "water_reading", days.to_dict("records"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--refresh", action="store_true", help="download again")
    refresh = parser.parse_args().refresh
    tables = []
    for name in FILES:
        if refresh or not (LEVEL_DIR / name).exists():
            download(name, LEVEL_DIR)
        tables.append(pd.read_csv(LEVEL_DIR / name, low_memory=False))
    days, left_out = clean(pd.concat(tables, ignore_index=True))
    oldest = min((LEVEL_DIR / name).stat().st_mtime for name in FILES)
    on = datetime.date.fromtimestamp(oldest).isoformat()
    engine = create_engine(f"sqlite:///{DEFAULT_DB}")
    with engine.begin() as connection:
        create_tables(connection)
        replace_readings(connection, days, on)
    print(
        f"{len(days)} sensor days from {days.station_id.nunique()} sensors in"
        f" {days.district.nunique()} districts, {days.day.min()} to {days.day.max()}"
    )
    print("readings left out:", left_out)


if __name__ == "__main__":
    main()
