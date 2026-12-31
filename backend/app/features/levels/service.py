"""Say how deep the groundwater is, from the sensor readings.

run() is the only entry point. It reads the database, never writes, and fills every
number from code. These readings are never mixed with the assessment figures.
"""

import datetime
import sqlite3

import pandas as pd

from app.core.schema import Place, QueryPlan
from app.features.answer.templates import say
from app.features.levels.templates import TEXT

# A sensor's latest reading may be this much older than the newest. The state agency
# publishes about a week behind the central one, and 7 days dropped half the sensors.
RECENT_DAYS = 14
MIN_SENSORS = 3  # fewer than this is not a picture of a district
WEEK_SHARE = 0.5  # a week with far fewer sensors than usual is left out
STEADY_M = 0.2  # a smaller change than this is not worth calling a rise or a fall

READ = "SELECT station_id, day, depth_m FROM water_reading"
HELD = "SELECT DISTINCT substr(day, 1, 4) FROM water_reading ORDER BY 1"
ORIGIN = "SELECT title, url, retrieved_on FROM source WHERE source_id = ?"


def run(plan: QueryPlan, lang: str, conn: sqlite3.Connection) -> dict:
    words = {key: texts[lang] for key, texts in TEXT.items()}
    held = [int(year) for (year,) in conn.execute(HELD)]
    only_held = words["only_year"].format(year=", ".join(map(str, held)))
    if plan.years and held and not set(plan.years) & set(held):
        return refuse(only_held)
    if plan.intent not in ("value", "compare", "trend") or not plan.places:
        return refuse(say("unsupported", lang))

    lines, series, weeks, first, latest = [], [], [], [], []
    depths: dict[str, float] = {}
    warnings = [words["not_official"]]
    if plan.years and not set(plan.years) <= set(held):
        warnings.append(only_held)
    for place in plan.places:
        name, readings = _readings(conn, place)
        if plan.years:  # a named year is answered from that year alone
            years = [str(year) for year in plan.years]
            readings = readings[readings["day"].str[:4].isin(years)]
        if place.level == "unit":
            warnings.append(words["district_only"].format(district=place.district))
        found = summarise(readings)
        if found is None:
            lines.append(words["none"].format(place=name))
            continue
        parts = [words["now"].format(place=name, depth=f"{found['depth']:.1f}")]
        change = found["change"]
        if change is not None:
            key = "risen" if change > 0 else "fallen"
            if abs(change) < STEADY_M:
                key = "steady"
            parts.append(
                words[key].format(metres=f"{abs(change):.1f}", year=found["may_year"])
            )
        day = _said(found["day"])
        parts.append(words["basis"].format(sensors=found["sensors"], day=day))
        line = " ".join(parts)
        depths[name] = found["depth"]
        lines.append(line)
        series.append((name, found["weekly"]))
        first.append(readings["day"].min())
        latest.append(found["day"])
    if not series:
        return refuse(" ".join(lines), warnings)

    if len(depths) > 1:
        near, far = min(depths, key=depths.get), max(depths, key=depths.get)
        lines.append(words["verdict"].format(near=near, far=far))

    weeks = sorted({week for _, weekly in series for week in weekly.index})
    chart = {
        "kind": "line",
        "x": weeks,
        "series": [
            {
                "name": name,
                "y": [round(float(w[k]), 2) if k in w else None for k in weeks],
            }
            for name, w in series
        ],
        "y_label": words["axis"],
        "invert_y": True,
    }
    title, url, retrieved_on = conn.execute(ORIGIN, ("nwdp_gw_telemetry",)).fetchone()
    return {
        "status": "answer",
        "text": "\n\n".join(lines),
        "chart": chart,
        "sources": [
            {
                "title": title,
                "url": url,
                "period": f"{min(first)} to {max(latest)}",
                "retrieved_on": retrieved_on,
            }
        ],
        "warnings": warnings,
    }


def refuse(message: str, warnings: list[str] | None = None) -> dict:
    return {
        "status": "refuse",
        "text": message,
        "chart": None,
        "sources": [],
        "warnings": warnings or [],
    }


def _readings(conn: sqlite3.Connection, place: Place) -> tuple[str, pd.DataFrame]:
    if place.level == "state":
        rows = conn.execute(READ).fetchall()
        name = place.name
    else:
        district = place.district if place.level == "unit" else place.name
        rows = conn.execute(f"{READ} WHERE district = ?", (district,)).fetchall()
        name = district
    return name, pd.DataFrame(rows, columns=["station_id", "day", "depth_m"])


def summarise(readings: pd.DataFrame) -> dict | None:
    """The latest depth, the change since May for the same sensors, and weekly values.

    May is the last one that ended before the newest reading.
    None when fewer than MIN_SENSORS sensors have reported recently.
    """
    if readings.empty:
        return None
    last_day = readings["day"].max()
    cut = datetime.date.fromisoformat(last_day) - datetime.timedelta(RECENT_DAYS)
    recent = readings[readings["day"] > cut.isoformat()]
    now = recent.sort_values("day").groupby("station_id")["depth_m"].last()
    if len(now) < MIN_SENSORS:
        return None
    may_year = int(last_day[:4]) - (last_day <= f"{last_day[:4]}-05-31")
    may = readings[readings["day"].between(f"{may_year}-05-01", f"{may_year}-05-31")]
    before = may.groupby("station_id")["depth_m"].median()
    both = now.index.intersection(before.index)
    change = None
    if len(both) >= MIN_SENSORS:
        change = float((before[both] - now[both]).median())  # up is positive
    week = pd.to_datetime(readings["day"]).dt.to_period("W-SUN").dt.start_time
    by_sensor = readings.assign(week=week.dt.strftime("%Y-%m-%d"))
    by_sensor = by_sensor.groupby(["week", "station_id"])["depth_m"].median()
    weekly = by_sensor.groupby("week").agg(["median", "count"])
    # Otherwise a change in which wells reported looks like a change in the water.
    full = weekly["count"] >= WEEK_SHARE * weekly["count"].median()
    return {
        "depth": float(now.median()),
        "sensors": len(now),
        "day": last_day,
        "change": change,
        "may_year": may_year,
        "compared": len(both),
        "weekly": weekly.loc[full, "median"],
    }


def _said(day: str) -> str:
    return datetime.date.fromisoformat(day).strftime("%d-%m-%Y")
