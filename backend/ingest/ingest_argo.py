"""Load Arabian Sea Argo profiles into the database.

Run from backend/:  python -m ingest.ingest_argo [--start 2023-01] [--end 2025-12]

argopy's "standard" mode does the two ocean rules of docs/02: readings in data mode
A or D use the adjusted values and R uses the raw ones, and only QC flags 1 and 2 are
kept. The flags are checked again here. Each month is saved to data/ocean/ as
Parquet, so a second run needs no network (use --refresh to download again).
It is safe to run again: a month's rows are replaced in one short transaction, and
groundwater rows are never touched. A month we hold is never replaced by an empty one,
because an empty reply is more likely a server fault than floats that vanished.
"""

import argparse
import datetime
import time
from collections.abc import Iterable
from pathlib import Path

import pandas as pd
from sqlalchemy import Connection, create_engine, text

from ingest import argo_files
from ingest.ingest_assessments import BACKEND, DEFAULT_DB, create_tables

OCEAN_DIR = BACKEND.parent / "data" / "ocean"
FILES_DIR = BACKEND.parent / "data" / "argo_files"  # used when ERDDAP is down
BASIN = "Arabian Sea"
BOX = (60, 77, 6, 24)  # longitude west, east, latitude south, north
MAX_PRES_DBAR = 500
QC_GOOD = (1, 2)
QC_COLUMNS = ("PRES_QC", "TEMP_QC", "PSAL_QC", "POSITION_QC", "TIME_QC")
SOURCE_ID = "argo_gdac"
SOURCE_URL = "https://doi.org/10.17882/42182"
SOURCE_TITLE = (
    "Argo float data and metadata from the Global Data Assembly Centre (Argo GDAC)"
)


def next_month(month: str) -> str:
    year, number = map(int, month.split("-"))
    return f"{year + number // 12}-{number % 12 + 1:02d}"


def months(start: str, end: str) -> list[str]:
    """Every "YYYY-MM" from start to end, both included."""
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    found = [start]
    while found[-1] < end:
        found.append(next_month(found[-1]))
    return found


def fetch_month(month: str, attempts: int = 3) -> pd.DataFrame:
    """Download one month. A failure is raised, never skipped."""
    import argopy
    from argopy.errors import DataNotFound

    argopy.set_options(api_timeout=300)
    first, last = f"{month}-01", f"{next_month(month)}-01"
    for attempt in range(1, attempts + 1):
        try:
            fetcher = argopy.DataFetcher(
                src="erddap", mode="standard", parallel=False, progress=False
            ).region([*BOX, 0, MAX_PRES_DBAR, first, last])
            table = fetcher.to_xarray(errors="raise").to_dataframe().reset_index()
            break
        except DataNotFound:
            return pd.DataFrame()
        except Exception as error:  # the server raises many kinds of error
            if attempt == attempts:
                raise RuntimeError(f"Argo download failed for {month}") from error
            time.sleep(10 * attempt)
    # The server includes the end instant, which belongs to the next month.
    return table[table["TIME"] < pd.Timestamp(last)]


def cached_month(month: str, folder: Path, refresh: bool) -> tuple[pd.DataFrame, str]:
    """Return a month's readings and the date they were retrieved."""
    path = folder / f"argo_{month}.parquet"
    if refresh or not path.exists():
        try:
            table = fetch_month(month)
        except RuntimeError:
            print(f"{month}: ERDDAP failed, reading the GDAC's own files", flush=True)
            table = argo_files.fetch(
                FILES_DIR,
                BOX,
                f"{month}-01",
                f"{next_month(month)}-01",
                MAX_PRES_DBAR,
            )
        table = table.assign(retrieved_on=datetime.date.today().isoformat())
        if table.empty and path.exists() and len(pd.read_parquet(path)):
            print(f"{month}: the download is empty, so the saved file is kept")
        else:
            folder.mkdir(parents=True, exist_ok=True)
            table.to_parquet(path, index=False)
    table = pd.read_parquet(path)
    dates = table["retrieved_on"]
    today = datetime.date.today().isoformat()
    return table, dates.iloc[0] if len(dates) else today


def to_rows(table: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """Turn argopy's one-row-per-reading table into profile and level rows."""
    if table.empty:
        return [], []
    good = table[list(QC_COLUMNS)].isin(QC_GOOD).all(axis=1)
    table = table[good & table["PRES"].notna()].copy()
    down = table["DIRECTION"].eq("D").map({True: "D", False: ""})
    table["profile_id"] = [
        f"{wmo}_{int(cycle):03d}{suffix}"
        for wmo, cycle, suffix in zip(
            table["PLATFORM_NUMBER"], table["CYCLE_NUMBER"], down, strict=True
        )
    ]
    table["pres_dbar"] = table["PRES"].astype(float).round(2)
    table = table.drop_duplicates(["profile_id", "pres_dbar"])

    profiles = [
        {
            "profile_id": row.profile_id,
            "wmo": str(row.PLATFORM_NUMBER),
            "cycle": int(row.CYCLE_NUMBER),
            "time": row.TIME.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lat": float(row.LATITUDE),
            "lon": float(row.LONGITUDE),
            "basin": BASIN,
            "data_mode": row.DATA_MODE,
            "source_id": SOURCE_ID,
        }
        for row in table.drop_duplicates("profile_id").itertuples()
    ]
    levels = [
        {
            "profile_id": row.profile_id,
            "pres_dbar": row.pres_dbar,
            "temp_c": None if pd.isna(row.TEMP) else round(float(row.TEMP), 3),
            "psal": None if pd.isna(row.PSAL) else round(float(row.PSAL), 3),
        }
        for row in table.itertuples()
    ]
    return profiles, levels


def replace_month(
    connection: Connection, month: str, profiles: list[dict], levels: list[dict]
) -> bool:
    """Swap a month's rows. False, and no change, if that would empty the month."""
    window = {
        "source": SOURCE_ID,
        "start": f"{month}-01",
        "end": f"{next_month(month)}-01",
    }
    where = "source_id = :source AND time >= :start AND time < :end"
    if not profiles:
        held = text(f"SELECT COUNT(*) FROM argo_profile WHERE {where}")
        return connection.execute(held, window).scalar() == 0
    connection.execute(
        text(
            "DELETE FROM argo_level WHERE profile_id IN"
            f" (SELECT profile_id FROM argo_profile WHERE {where})"
        ),
        window,
    )
    connection.execute(text(f"DELETE FROM argo_profile WHERE {where}"), window)
    connection.execute(
        text(
            "INSERT INTO argo_profile (profile_id, wmo, cycle, time, lat, lon, basin,"
            " data_mode, source_id) VALUES (:profile_id, :wmo, :cycle, :time, :lat,"
            " :lon, :basin, :data_mode, :source_id)"
        ),
        profiles,
    )
    connection.execute(
        text(
            "INSERT INTO argo_level (profile_id, pres_dbar, temp_c, psal)"
            " VALUES (:profile_id, :pres_dbar, :temp_c, :psal)"
        ),
        levels,
    )
    return True


def save_source(connection: Connection, retrieved_on: str) -> None:
    west, east, south, north = BOX
    note = (
        f"Box {west}-{east} E, {south}-{north} N, 0-{MAX_PRES_DBAR} dbar, via"
        " erddap.ifremer.fr with argopy standard mode, or the GDAC files when ERDDAP"
        " is down (QC 1 and 2 either way)."
    )
    connection.execute(
        text(
            "INSERT INTO source (source_id, title, url, retrieved_on, note)"
            " VALUES (:id, :title, :url, :on, :note) ON CONFLICT (source_id)"
            " DO UPDATE SET retrieved_on = excluded.retrieved_on,"
            " note = excluded.note"
        ),
        {
            "id": SOURCE_ID,
            "title": SOURCE_TITLE,
            "url": SOURCE_URL,
            "on": retrieved_on,
            "note": note,
        },
    )


def load(
    db_path: Path,
    tables: Iterable[tuple[str, pd.DataFrame]],
    retrieved_on: str,
) -> tuple[int, int]:
    """Write each (month, readings) pair. Return profile and level counts."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}", connect_args={"timeout": 30}
    )
    totals = [0, 0]
    try:
        with engine.begin() as connection:
            create_tables(connection)
            save_source(connection, retrieved_on)
        for month, table in tables:
            profiles, levels = to_rows(table)
            with engine.begin() as connection:
                if not replace_month(connection, month, profiles, levels):
                    print(
                        f"{month}: no profiles in this load, so the old rows are kept"
                    )
            totals[0] += len(profiles)
            totals[1] += len(levels)
    finally:
        engine.dispose()
    return totals[0], totals[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--start", default="2023-01")
    parser.add_argument("--end", default="2025-12")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    # Download everything first, so a failed download leaves the database as it was.
    fetched = []
    for month in months(args.start, args.end):
        table, retrieved_on = cached_month(month, OCEAN_DIR, args.refresh)
        fetched.append((month, table, retrieved_on))
        print(f"{month}: {len(table)} readings", flush=True)

    profiles, levels = load(
        args.db,
        ((month, table) for month, table, _ in fetched),
        max(on for *_, on in fetched),
    )
    print(f"Loaded {profiles} profiles and {levels} levels into {args.db}")


if __name__ == "__main__":
    main()
