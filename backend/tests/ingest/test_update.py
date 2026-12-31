"""The weekly update, with made up tables, temporary databases and no network."""

import datetime
import json
import sqlite3
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine

from app.core import updater
from app.core.config import Settings
from ingest import argo_files, ingest_argo, ingest_levels, update
from ingest.ingest_assessments import BACKEND, create_tables

FIRST_FILE = next(iter(ingest_levels.FILES))


def readings(sensors: int = 5, days: int = 4, last: str = "2026-12-20") -> list[dict]:
    """Raw portal rows: every sensor read once on each of the days up to last."""
    end = datetime.date.fromisoformat(last)
    return [
        {
            "Agency": "CGWB",
            "Station": f"S{sensor}",
            "Latitude": 19.0,
            "Longitude": 73.0 + sensor,
            "District": "Pune",
            ingest_levels.TIME: f"{end - datetime.timedelta(back):%d-%m-%Y} 06:00",
            ingest_levels.DEPTH: -5.0,
        }
        for sensor in range(sensors)
        for back in range(days)
    ]


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Temporary files, and a portal and ocean server made of plain lists."""
    db = tmp_path / "sindhu.db"
    engine = create_engine(f"sqlite:///{db.as_posix()}")
    with engine.begin() as connection:
        create_tables(connection)
    engine.dispose()
    for name, value in {
        "DB": db,
        "STATUS": tmp_path / "update_status.json",
        "LOCK": tmp_path / "update.lock",
        "LEVEL_DIR": tmp_path / "levels",
        "OCEAN_DIR": tmp_path / "ocean",
    }.items():
        monkeypatch.setattr(update, name, value)
    state = {"portal": readings(), "ocean": {}, "calls": [], "db": db, "tmp": tmp_path}

    def download(name: str, folder: Path) -> None:
        state["calls"].append(name)
        if state["portal"] is None:
            raise OSError("portal is down")
        folder.mkdir(parents=True, exist_ok=True)
        rows = state["portal"] if name == FIRST_FILE else []
        columns = list(readings(1, 1)[0])
        pd.DataFrame(rows, columns=columns).to_csv(folder / name, index=False)

    def fetch_month(month: str) -> pd.DataFrame:
        state["calls"].append(month)
        if state["ocean"] is None:
            raise RuntimeError("ERDDAP is down")
        return state["ocean"].get(month, pd.DataFrame())

    def offline(*_args, **_kwargs):
        raise RuntimeError("no network in tests")

    monkeypatch.setattr(ingest_levels, "download", download)
    monkeypatch.setattr(ingest_argo, "fetch_month", fetch_month)
    monkeypatch.setattr(argo_files, "fetch", offline)
    monkeypatch.setattr(urllib.request, "urlopen", offline)
    monkeypatch.setattr(urllib.request, "urlretrieve", offline)
    return state


def query(db: Path, sql: str) -> tuple:
    connection = sqlite3.connect(db)
    try:
        return connection.execute(sql).fetchone()
    finally:
        connection.close()


def held(world: dict) -> tuple:
    return query(
        world["db"],
        "SELECT COUNT(DISTINCT station_id), COUNT(*), MAX(day) FROM water_reading",
    )


def test_sensor_readings_are_replaced_and_the_old_database_is_kept(world) -> None:
    assert update.main([]) == 0
    world["portal"] = readings(last="2026-12-27")
    assert update.main([]) == 0
    assert held(world) == (5, 20, "2026-12-27")
    backup = world["db"].with_name("sindhu.db.bak")
    assert query(backup, "SELECT MAX(day) FROM water_reading") == ("2026-12-20",)


@pytest.mark.parametrize(
    "bad",
    [
        readings(last="2026-12-19"),  # ends earlier
        readings(sensors=3, days=8, last="2026-12-27"),  # 60% of the sensors
        readings(days=3, last="2026-12-27"),  # 75% of the rows
        [],  # nothing at all
        None,  # the portal is down
    ],
)
def test_a_bad_or_failed_download_changes_nothing(world, bad) -> None:
    assert update.main([]) == 0
    saved = (update.LEVEL_DIR / FIRST_FILE).read_bytes()
    world["portal"] = bad
    assert update.main([]) == 1
    assert held(world) == (5, 20, "2026-12-20")
    assert (update.LEVEL_DIR / FIRST_FILE).read_bytes() == saved


def test_an_agency_lost_from_the_download_is_refused(world) -> None:
    other = [{**row, "Agency": "State", "Station": "T"} for row in readings(1)]
    world["portal"] = readings() + other
    assert update.main([]) == 0
    world["portal"] = readings(last="2026-12-27", days=12)  # more rows, no State
    assert update.main([]) == 1
    assert held(world) == (6, 24, "2026-12-20")


def test_a_future_dated_reading_is_left_out(world) -> None:
    world["portal"] = readings() + readings(1, 1, "2999-01-01")
    assert update.main([]) == 0
    assert held(world) == (5, 20, "2026-12-20")


def test_missed_ocean_months_are_filled(world) -> None:
    today = datetime.date(2027, 3, 5)
    world["ocean"] = {"2026-12": profiles("2026-12", 1)}
    with create_engine(f"sqlite:///{world['db'].as_posix()}").begin() as connection:
        ingest_argo.save_source(connection, "2026-12-27")
        ingest_argo.replace_month(
            connection, "2026-12", *ingest_argo.to_rows(world["ocean"]["2026-12"])
        )
    assert update.ocean_months(today) == ["2026-12", "2027-01", "2027-02", "2027-03"]


def months_now() -> tuple[str, str]:
    today = datetime.date.today()
    previous = today.replace(day=1) - datetime.timedelta(1)
    return f"{previous:%Y-%m}", f"{today:%Y-%m}"


def profiles(month: str, count: int) -> pd.DataFrame:
    """One good reading from each of count floats on the first of the month."""
    return pd.DataFrame(
        [
            {
                "PLATFORM_NUMBER": 2900000 + number,
                "CYCLE_NUMBER": int(month[-2:]),
                "DIRECTION": "A",
                "DATA_MODE": "R",
                "TIME": pd.Timestamp(f"{month}-01 10:00"),
                "LATITUDE": 15.0,
                "LONGITUDE": 65.0,
                "PRES": 10.0,
                "TEMP": 28.0,
                "PSAL": 36.0,
                **{flag: 1 for flag in ingest_argo.QC_COLUMNS},
            }
            for number in range(count)
        ]
    )


def held_profiles(world: dict) -> int:
    return query(world["db"], "SELECT COUNT(*) FROM argo_profile")[0]


def test_both_ocean_months_are_loaded(world) -> None:
    previous, current = months_now()
    world["ocean"] = {previous: profiles(previous, 10), current: profiles(current, 2)}
    assert update.main([]) == 0
    assert held_profiles(world) == 12


@pytest.mark.parametrize("bad", [8, 0, None])  # 80% of a month, empty, server down
def test_a_shrunken_or_failed_ocean_month_changes_nothing(world, bad) -> None:
    previous, current = months_now()
    world["ocean"] = {previous: profiles(previous, 10), current: profiles(current, 2)}
    assert update.main([]) == 0
    saved = (update.OCEAN_DIR / f"argo_{previous}.parquet").read_bytes()
    world["portal"] = readings(last="2026-12-27")
    world["ocean"] = (
        None
        if bad is None
        else {previous: profiles(previous, bad), current: profiles(current, 5)}
    )
    assert update.main([]) == 1
    assert held_profiles(world) == 12
    assert (update.OCEAN_DIR / f"argo_{previous}.parquet").read_bytes() == saved
    assert held(world)[2] == "2026-12-27"  # the sensors still updated


def test_sensors_failing_does_not_stop_the_ocean(world) -> None:
    previous, _ = months_now()
    world["portal"] = None
    world["ocean"] = {previous: profiles(previous, 3)}
    assert update.main([]) == 1
    assert held_profiles(world) == 3


def status() -> dict:
    return json.loads(update.STATUS.read_text(encoding="utf-8"))


def age(days: float = 0, hours: float = 0) -> None:
    """Move every recorded time into the past."""
    back = datetime.timedelta(days=days, hours=hours)
    moved = {
        name: {
            key: (datetime.datetime.fromisoformat(value) - back).isoformat()
            if key.startswith("last_") and value
            else value
            for key, value in entry.items()
        }
        for name, entry in status().items()
    }
    update.STATUS.write_text(json.dumps(moved), encoding="utf-8")


def test_if_due_runs_only_after_a_week(world) -> None:
    assert update.main(["--if-due"]) == 0  # never run, so due
    assert status()["levels"]["last_success"] == status()["levels"]["last_attempt"]
    world["calls"].clear()
    age(days=6)
    assert update.main(["--if-due"]) == 0
    assert world["calls"] == []
    age(days=2)
    assert update.main(["--if-due"]) == 0
    assert world["calls"]


def test_a_failure_is_retried_after_six_hours_not_before(world) -> None:
    world["portal"] = None
    assert update.main(["--if-due"]) == 1
    assert status()["levels"]["last_success"] is None
    assert "portal is down" in status()["levels"]["error"]
    assert status()["ocean"]["last_success"]
    world["calls"].clear()
    age(hours=5)
    assert update.main(["--if-due"]) == 0
    assert world["calls"] == []
    world["portal"] = readings()
    age(hours=2)
    assert update.main(["--if-due"]) == 0
    assert world["calls"] == list(ingest_levels.FILES)  # the ocean is not due
    assert status()["levels"]["error"] is None


@pytest.mark.parametrize("text", ["not json", "[1]", '{"levels": 3}', ""])
def test_a_damaged_status_file_counts_as_never_run(world, text) -> None:
    update.STATUS.write_text(text, encoding="utf-8")
    assert update.main(["--if-due"]) == 0
    assert status()["levels"]["last_success"]


def test_a_second_run_waits_and_a_killed_run_does_not_block(world) -> None:
    holder = (
        "import sqlite3, sys, time\n"
        "lock = sqlite3.connect(sys.argv[1])\n"
        "lock.execute('BEGIN EXCLUSIVE')\n"
        "print('locked', flush=True)\n"
        "time.sleep(60)"
    )
    running = subprocess.Popen(
        [sys.executable, "-c", holder, str(update.LOCK)], stdout=subprocess.PIPE
    )
    try:
        assert running.stdout.readline().strip() == b"locked"
        assert update.main([]) == 0
        assert world["calls"] == []
    finally:
        running.kill()
        running.communicate()
    assert update.main([]) == 0
    assert world["calls"]


def test_no_gemini_key_is_needed(world, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args, **_kwargs):
        raise AssertionError("Settings needs a Gemini key")

    monkeypatch.setattr(Settings, "__init__", refuse)
    assert update.main([]) == 0


def test_the_app_timer_starts_only_when_asked_and_never_in_tests(monkeypatch) -> None:
    assert Settings.model_fields["auto_update"].default is False
    assert updater.start(True) is None  # this is a test run
    monkeypatch.setattr(updater, "in_tests", lambda: False)
    assert updater.start(False) is None


def test_the_app_timer_runs_the_update_apart_and_survives_errors(monkeypatch) -> None:
    ran = []
    twice = threading.Event()

    def run(command, **options):
        ran.append((command, options["cwd"]))
        if len(ran) == 2:
            twice.set()
        raise OSError("could not start")

    monkeypatch.setattr(updater, "in_tests", lambda: False)
    monkeypatch.setattr(updater.subprocess, "run", run)
    monkeypatch.setattr(updater, "FIRST_CHECK_S", 0.01)
    monkeypatch.setattr(updater, "EVERY_S", 0.01)
    stop = updater.start(True)
    try:
        assert twice.wait(5)
    finally:
        stop.set()
    command = [sys.executable, "-m", "ingest.update", "--if-due"]
    assert ran[0] == (command, BACKEND)
