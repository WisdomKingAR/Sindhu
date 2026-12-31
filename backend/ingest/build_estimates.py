"""Build the two estimates the app may give, each with how wrong it was in past tests.

Run from backend/:  python -m ingest.build_estimates [--refresh]

Plain averaging of past measurements, no AI. The methods are the ones tested in
research/backtest_sea.py and research/backtest_levels.py. The sea uses
data/ocean_history, the wells the hand measured file in data/levels.
--refresh downloads the latest month of sea readings again.
"""

import argparse
import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import Connection, create_engine, text

from app.features.planner.words import SEA_TARGET, WATER_TARGET
from ingest import ingest_argo
from ingest.ingest_assessments import DEFAULT_DB, create_tables, insert
from research import backtest_levels, backtest_sea

SEA_METHOD = "usual plus half the latest surprise"
SEA_NAIVE = "same month last year"
WATER_METHOD = "average of 10 years"
WATER_NAIVE = "same as last year"
YEARS_AVERAGED = 10
SOURCES = {
    "sea": {
        "source_id": "argo_surface",
        "title": ingest_argo.SOURCE_TITLE,
        "url": ingest_argo.SOURCE_URL,
        "note": "Readings in the top 10 dbar of the Arabian Sea since 2005, QC 1 and 2.",
    },
    "water": {
        "source_id": "nwdp_gw_manual",
        "title": (
            "National Water Data Portal: groundwater level, hand measured every"
            " quarter, Maharashtra"
        ),
        "url": "https://nwdp.nwic.gov.in/dataset",
        "note": "September and October depths from 0 to 100 m below ground.",
    },
}
CREATE = """
CREATE TABLE IF NOT EXISTS estimate (
  kind TEXT NOT NULL,  -- 'sea' or 'water'
  place TEXT NOT NULL, target TEXT NOT NULL,  -- "YYYY-MM"
  value REAL NOT NULL, low REAL NOT NULL, high REAL NOT NULL,
  data_from TEXT NOT NULL, data_to TEXT NOT NULL,
  used INTEGER NOT NULL,  -- wells, or floats in the latest month
  tested_miss REAL NOT NULL, naive_miss REAL NOT NULL,
  inside REAL NOT NULL,  -- share of later results inside the range, 0 to 1
  source_id TEXT NOT NULL REFERENCES source(source_id), built_on TEXT NOT NULL,
  PRIMARY KEY (kind, place, target)
)
"""


def likely_range(value: float, misses: np.ndarray) -> tuple[float, float]:
    """Where the measured value is expected, from the past misses.

    A miss is estimate minus measured, so the high miss gives the low end.
    """
    low_miss, high_miss = np.quantile(misses, [0.1, 0.9])
    return value - float(high_miss), value - float(low_miss)


def _scores(chosen_on: pd.Series, tested_on: pd.Series, naive: pd.Series) -> dict:
    tested, simple = tested_on.abs().mean(), naive.abs().mean()
    if not tested < simple:  # the answer says it beats the simple guess
        raise ValueError(f"the method is not better: missed {tested} against {simple}")
    low, high = np.quantile(chosen_on, [0.1, 0.9])
    return {
        "tested_miss": float(tested),
        "naive_miss": float(simple),
        "inside": float(tested_on.between(low, high).mean()),
    }


def water_rows(table: pd.DataFrame, district: pd.Series, built_on: str) -> list[dict]:
    """One row per district, from each well's last 10 Octobers."""
    year, month = WATER_TARGET
    last = int(table.index.max())
    ahead = year - last
    method = backtest_levels.METHODS[WATER_METHOD]
    chosen_on = backtest_levels.errors(table, district, backtest_levels.CHOOSE, ahead)
    tested_on = backtest_levels.errors(table, district, backtest_levels.TEST, ahead)
    # The same wells as in the test: read in the last year and 5 times up to then.
    wells = table.columns[table.loc[last].notna() & (table.notna().sum() >= 5)]
    by_district = method(table[wells]).groupby(district.reindex(wells))
    middle = by_district.median()[by_district.size() >= backtest_levels.MIN_WELLS]
    if middle.empty:
        raise ValueError("no district has enough wells")
    scores = _scores(
        chosen_on[WATER_METHOD], tested_on[WATER_METHOD], tested_on[WATER_NAIVE]
    )
    rows = []
    for name, value in middle.items():
        low, high = likely_range(value, chosen_on[WATER_METHOD])
        rows.append(
            {
                "kind": "water",
                "place": name,
                "target": f"{year}-{month:02d}",
                "value": float(value),
                "low": max(low, 0.0),  # water cannot stand above the ground here
                "high": high,
                "data_from": str(table.index[-YEARS_AVERAGED:][0]),
                "data_to": str(last),
                "used": int(by_district.size()[name]),
                "source_id": SOURCES["water"]["source_id"],
                "built_on": built_on,
                **scores,
            }
        )
    return rows


def sea_row(profiles: pd.DataFrame, built_on: str) -> dict:
    """The whole sea, one month after the last month of readings."""
    target = pd.Period(f"{SEA_TARGET[0]}-{SEA_TARGET[1]:02d}", freq="M")
    series = backtest_sea.monthly(profiles)
    if np.isnan(series.get(target - 1, np.nan)):
        raise ValueError(
            f"too few floats in {target - 1}, so this would not be one month ahead."
            " Try --refresh."
        )
    series = series.reindex(pd.period_range(series.index.min(), target))
    table = backtest_sea.estimates(series, 1)
    miss = table.sub(series.reindex(table.index), axis=0).dropna()
    chosen_on = miss[miss.index.year.isin(backtest_sea.CHOOSE)][SEA_METHOD]
    tested_on = miss[miss.index.year.isin(backtest_sea.TEST)]
    scores = _scores(chosen_on, tested_on[SEA_METHOD], tested_on[SEA_NAIVE])
    value = float(table.loc[target, SEA_METHOD])
    low, high = likely_range(value, chosen_on)
    days = profiles["time"].str[:10]
    latest = days.str[:7] == str(target - 1)
    floats = profiles.index.get_level_values("platform_number")[latest]
    return {
        "kind": "sea",
        "place": ingest_argo.BASIN,
        "target": str(target),
        "value": value,
        "low": low,
        "high": high,
        "data_from": days.min(),
        "data_to": days[latest].max(),
        "used": int(floats.nunique()),
        "source_id": SOURCES["sea"]["source_id"],
        "built_on": built_on,
        **scores,
    }


def save(connection: Connection, rows: list[dict], retrieved_on: dict) -> None:
    """Replace every estimate. An empty build changes nothing."""
    if not rows:
        raise ValueError("no estimates to save, so the old ones are kept")
    create_tables(connection)
    connection.execute(text(CREATE))
    for kind in sorted({row["kind"] for row in rows}):
        connection.execute(
            text(
                "INSERT INTO source (source_id, title, url, retrieved_on, note)"
                " VALUES (:source_id, :title, :url, :on, :note) ON CONFLICT"
                " (source_id) DO UPDATE SET retrieved_on = excluded.retrieved_on,"
                " title = excluded.title, url = excluded.url, note = excluded.note"
            ),
            SOURCES[kind] | {"on": retrieved_on[kind]},
        )
    connection.execute(text("DELETE FROM estimate"))
    insert(connection, "estimate", rows)


def _latest_month() -> tuple[int, int]:
    year, month = SEA_TARGET
    return (year, month - 1) if month > 1 else (year - 1, 12)


def _latest_file() -> Path:
    year, month = _latest_month()
    return backtest_sea.FOLDER / f"surface_{year}-{month:02d}.csv"


def refresh_latest() -> None:
    """Download the latest month again. The saved file is kept if that goes wrong."""
    year, month = _latest_month()
    after = f"{SEA_TARGET[0]}-{SEA_TARGET[1]:02d}-01"
    path = _latest_file()
    try:
        body = backtest_sea.request(f"{year}-{month:02d}-01", after)
    except OSError as error:
        print(f"refresh failed, keeping the saved file: {error}")
        return
    # Fewer readings than we hold is more likely a server fault than lost floats.
    if path.exists() and body.count(b"\n") < path.read_bytes().count(b"\n"):
        print("the download is shorter than the saved file, which is kept")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(body)
    part.replace(path)


def _day(path: Path) -> str:
    return datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if not args.db.exists():
        parser.error(f"no database at {args.db}")
    if args.refresh:
        refresh_latest()

    today = datetime.date.today().isoformat()
    sea = sea_row(backtest_sea.profiles(), today)
    water = water_rows(*backtest_levels.octobers(), today)
    on = {"sea": _day(_latest_file()), "water": _day(backtest_levels.FILE)}
    engine = create_engine(
        f"sqlite:///{args.db.as_posix()}", connect_args={"timeout": 30}
    )
    with engine.begin() as connection:
        save(connection, [sea, *water], on)
    engine.dispose()

    for row in (sea, water[0]):
        print(
            f"{row['kind']}: missed {row['tested_miss']:.2f} against"
            f" {row['naive_miss']:.2f}, {row['inside']:.0%} inside the range"
        )
    print(
        f"sea {sea['target']}: {sea['value']:.2f} ({sea['low']:.2f} to"
        f" {sea['high']:.2f}), readings to {sea['data_to']}"
    )
    print(f"water {water[0]['target']}: {len(water)} districts, into {args.db}")


if __name__ == "__main__":
    main()
