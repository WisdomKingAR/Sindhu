"""Refresh the sensor water levels and the recent Argo ocean months.

The old data is kept unless the new data passes its checks.
Run from backend/:  python -m ingest.update [--if-due]
"""

import argparse
import datetime
import functools
import json
import socket
import sqlite3
import sys
import tempfile
from pathlib import Path

import pandas as pd
from sqlalchemy import Connection, create_engine, text

from ingest import ingest_argo, ingest_levels
from ingest.ingest_assessments import BACKEND, DEFAULT_DB

DATA = BACKEND.parent / "data"
DB = DEFAULT_DB
STATUS = DATA / "update_status.json"
LOCK = DATA / "update.lock"
DUE_AFTER = datetime.timedelta(days=7)
RETRY_AFTER = datetime.timedelta(hours=6)
LEVEL_DIR = ingest_levels.LEVEL_DIR
OCEAN_DIR = ingest_argo.OCEAN_DIR


def backup() -> None:
    """Copy the database aside. A half made copy never replaces the last good one."""
    target = DB.with_name(DB.name + ".bak")
    part = DB.with_name(DB.name + ".part.bak")
    source, copy = sqlite3.connect(DB), sqlite3.connect(part)
    try:
        source.backup(copy)
    finally:
        source.close()
        copy.close()
    part.replace(target)


def write(change, save_old) -> None:
    """Run change(connection) in one transaction. Raising in it rolls all back."""
    if not DB.exists():
        raise FileNotFoundError(f"no database at {DB}")
    save_old()
    engine = create_engine(f"sqlite:///{DB.as_posix()}", connect_args={"timeout": 30})
    try:
        with engine.begin() as connection:
            # Holds the changes in memory until the commit, so a run killed half way
            # leaves the database readable and questions are barely kept waiting.
            connection.exec_driver_sql("PRAGMA cache_size=-600000")
            change(connection)
    finally:
        engine.dispose()


def recover() -> None:
    """Finish off a run that was killed while saving.

    It leaves a journal that only a connection which may write can roll back; until
    then the app's read only connection cannot answer.
    """
    if DB.exists():
        connection = sqlite3.connect(DB, timeout=30)
        try:
            connection.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
        finally:
            connection.close()


def held_readings(connection: Connection) -> dict:
    """(sensors, rows, last day) for each agency."""
    rows = connection.execute(
        text(
            "SELECT agency, COUNT(DISTINCT station_id), COUNT(*), MAX(day)"
            " FROM water_reading GROUP BY agency"
        )
    )
    return {agency: tuple(found) for agency, *found in rows}


def update_levels(save_old) -> None:
    today = datetime.date.today().isoformat()
    LEVEL_DIR.mkdir(parents=True, exist_ok=True)
    # Downloaded aside: the saved files are replaced only if the new ones pass.
    with tempfile.TemporaryDirectory(dir=LEVEL_DIR) as aside:
        tables = []
        for name in ingest_levels.FILES:
            ingest_levels.download(name, Path(aside))
            tables.append(pd.read_csv(Path(aside) / name, low_memory=False))
        days, _ = ingest_levels.clean(pd.concat(tables, ignore_index=True))

        # A sensor with a wrong clock must not stop every later update.
        days = days[days["day"] <= today]

        def change(connection: Connection) -> None:
            before = held_readings(connection)
            ingest_levels.replace_readings(connection, days, today)
            after = held_readings(connection)
            # The portal's files only grow, so each agency must keep nearly all.
            for agency, (sensors, rows, end) in before.items():
                new_sensors, new_rows, new_end = after.get(agency, (0, 0, ""))
                if new_sensors < 0.98 * sensors:
                    raise ValueError(
                        f"{agency}: only {new_sensors} of {sensors} sensors"
                    )
                if new_rows < 0.99 * rows:
                    raise ValueError(f"{agency}: only {new_rows} of {rows} rows")
                if new_end < end:
                    raise ValueError(f"{agency}: ends {new_end}, earlier than {end}")

        write(change, save_old)
        for name in ingest_levels.FILES:
            (Path(aside) / name).replace(LEVEL_DIR / name)


def held_profiles(connection: Connection, month: str) -> int:
    return connection.execute(
        text(
            "SELECT COUNT(*) FROM argo_profile WHERE source_id = :source"
            " AND substr(time, 1, 7) = :month"
        ),
        {"source": ingest_argo.SOURCE_ID, "month": month},
    ).scalar()


def ocean_months(today: datetime.date) -> list[str]:
    """Last month and this one, and any missed since the newest profile held."""
    start = f"{today.replace(day=1) - datetime.timedelta(days=1):%Y-%m}"
    if DB.exists():
        connection = sqlite3.connect(DB, timeout=30)
        try:
            (last,) = connection.execute(
                "SELECT substr(MAX(time), 1, 7) FROM argo_profile"
            ).fetchone()
        finally:
            connection.close()
        start = min(start, last or start)
    return ingest_argo.months(start, f"{today:%Y-%m}")


def update_ocean(save_old) -> None:
    today = datetime.date.today()
    OCEAN_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OCEAN_DIR) as aside:
        fetched = []
        for month in ocean_months(today):
            table, _ = ingest_argo.cached_month(month, Path(aside), refresh=True)
            fetched.append((month, ingest_argo.to_rows(table)))

        def change(connection: Connection) -> None:
            ingest_argo.save_source(connection, today.isoformat())
            for month, (profiles, levels) in fetched:
                before = held_profiles(connection, month)
                ingest_argo.replace_month(connection, month, profiles, levels)
                # replace_month leaves a month alone when the load is empty.
                after = len(profiles)
                if after < 0.9 * before:
                    raise ValueError(f"{month}: only {after} of {before} profiles")

        write(change, save_old)
        for path in Path(aside).glob("*.parquet"):
            path.replace(OCEAN_DIR / path.name)


def read_status() -> dict:
    """What was recorded. A missing or damaged file counts as never run."""
    try:
        found = json.loads(STATUS.read_text(encoding="utf-8"))
        return {k: v for k, v in found.items() if isinstance(v, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def save_status(status: dict) -> None:
    part = STATUS.with_name(STATUS.name + ".part")
    part.write_text(json.dumps(status, indent=2), encoding="utf-8")
    part.replace(STATUS)


def is_due(entry: dict, now: datetime.datetime) -> bool:
    def when(key: str) -> datetime.datetime | None:
        try:
            return datetime.datetime.fromisoformat(entry[key])
        except (KeyError, TypeError, ValueError):
            return None

    attempt, success = when("last_attempt"), when("last_success")
    if attempt and attempt != success and now - attempt < RETRY_AFTER:
        return False
    return success is None or now - success > DUE_AFTER


def run_updates(only_due: bool) -> int:
    status = read_status()
    failed = False
    save_old = functools.cache(backup)  # once a run, before its first write
    for name, run in (("levels", update_levels), ("ocean", update_ocean)):
        entry = status.setdefault(name, {"last_success": None})
        now = datetime.datetime.now()
        if only_due and not is_due(entry, now):
            continue
        # Recorded first, so a killed run also waits before it is tried again.
        entry["last_attempt"] = now.isoformat()
        save_status(status)
        try:
            run(save_old)
            entry.update(last_success=entry["last_attempt"], error=None)
            print(f"{name}: updated")
        except Exception as error:  # noqa: BLE001 - one set must not stop the other
            entry["error"] = str(error)[:300]
            print(f"{name}: failed, the old data is kept: {error}")
            failed = True
        save_status(status)
    return int(failed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--if-due", action="store_true", help="only what is a week old or has failed"
    )
    only_due = parser.parse_args(argv).if_due
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    # An exclusive SQLite lock: the system drops it if the run is killed.
    lock = sqlite3.connect(LOCK, timeout=0)
    try:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError:
            print("another update is running")
            return 0
        # The loaders set no time limit, and a silent server must not hang the run.
        socket.setdefaulttimeout(300)
        recover()
        return run_updates(only_due)
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
