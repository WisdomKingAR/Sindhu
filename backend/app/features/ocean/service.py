"""Answer profile, timeseries and float_map questions about the Arabian Sea.

run() is the only entry point. It reads the database, never writes, and fills every
number from code.
"""

import calendar
import datetime
import sqlite3
from itertools import groupby
from operator import itemgetter

from app.core.schema import QueryPlan
from app.features.ocean import charts, queries
from app.features.ocean.templates import ENGLISH_ONLY, LANGUAGES, TEXT, month_name

BASIN = "Arabian Sea"
# This float's salinity averages about 21 near the surface, against about 36 for
# all floats, although it is flagged good. Its temperature is kept. Team decision,
# 27 December 2026. The readings stay in the database.
BAD_SALINITY_WMO = "2902203"
Window = tuple[datetime.date, datetime.date]  # both days included


def run(plan: QueryPlan, lang: str, conn: sqlite3.Connection) -> dict:
    warnings = [] if lang in LANGUAGES else [ENGLISH_ONLY]
    words = TEXT[lang if lang in LANGUAGES else "en"]
    by_year = plan.yearly and plan.metric is not None
    builder = yearly if by_year else BUILDERS.get(plan.intent or "")
    if plan.action != "query" or plan.domain != "ocean" or builder is None:
        return refuse(words["unsupported"], warnings)

    first, last = queries.coverage(conn, BASIN)
    origin = queries.source(conn)
    if first is None or origin is None:
        return refuse(words["no_data"], warnings)
    held = (datetime.date.fromisoformat(first[:10]), to_date(last))

    years_held = queries.years(conn, BASIN)
    missing = sorted(set(plan.years or []) - years_held)
    if missing:
        warnings.append(words["no_year"].format(years=", ".join(map(str, missing))))
    asked = bool(plan.date_from or plan.date_to or plan.years)
    if by_year:
        windows = yearly_windows(plan, years_held)
    else:
        windows = asked_windows(plan, held[1])
        if plan.date_from and plan.date_to and not plan.years:  # the year was assumed
            windows = [newest_held(window, held[1]) for window in windows]
    if not asked and not by_year:
        warnings.append(words["latest"].format(year=held[1].year))
    clipped = [(max(a, held[0]), min(b, held[1])) for a, b in windows]
    used = [(a, b) for a, b in clipped if a <= b]
    dates = {"start": held[0].isoformat(), "end": held[1].isoformat()}
    if not used:
        return refuse(words["no_period"].format(**dates), warnings)
    if (asked or by_year) and outside_data(windows, held):
        warnings.append(words["partial"].format(**dates))

    built = builder(
        plan,
        words | {"lang": lang if lang in LANGUAGES else "en"},
        conn,
        windows if by_year else used,
    )
    if built is None:
        return refuse(words["no_period"].format(**dates), warnings)
    text, chart, notes, period = built
    if plan.metric == "psal" and builder is not float_map:
        warnings.append(words["bad_salinity"].format(wmo=BAD_SALINITY_WMO))
    if plan.depth_dbar is not None and builder is not profile:
        warnings.append(words["no_depth_here"].format(depth=plan.depth_dbar))
    if plan.places:
        named = ", ".join(dict.fromkeys(place.name for place in plan.places))
        warnings.append(words["place"].format(place=named))
    warnings += notes + [words["offshore"]]
    title, url, retrieved_on = origin
    sources = [
        {"title": title, "url": url, "period": period, "retrieved_on": retrieved_on}
    ]
    return {
        "status": "answer",
        "text": text,
        "chart": chart,
        "sources": sources,
        "warnings": warnings,
    }


def refuse(text: str, warnings: list[str]) -> dict:
    return {
        "status": "refuse",
        "text": text,
        "chart": None,
        "sources": [],
        "warnings": warnings,
    }


def to_date(stamp: str) -> datetime.date:
    return datetime.date.fromisoformat(stamp[:10])


def asked_windows(plan: QueryPlan, latest: datetime.date) -> list[Window]:
    """Explicit dates win, then years, then the latest year held."""
    if plan.date_from or plan.date_to:
        return [(plan.date_from or datetime.date.min, plan.date_to or latest)]
    years = sorted(set(plan.years or [latest.year]))
    return [
        (datetime.date(y, 1, 1), datetime.date(y, 12, 31))
        for y in years
        if datetime.MINYEAR <= y <= datetime.MAXYEAR
    ]


def yearly_windows(plan: QueryPlan, held: set[int]) -> list[Window]:
    """One window for each asked year we hold, or for every year held.

    Dates narrow each year. A month named for comparing years, as in "March 2024 and
    March 2025", is that month of each year and not everything in between.
    """
    years = sorted(held & set(plan.years) if plan.years else held)
    first, last = plan.date_from, plan.date_to
    repeat = bool(first and last and first.month <= last.month) and (
        not plan.years
        or any(not first.year <= y <= last.year for y in plan.years)
        or (first.month == last.month and first.year != last.year)
    )
    windows = []
    for year in years:
        start, end = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
        if repeat:
            start = datetime.date(year, first.month, 1)
            days = calendar.monthrange(year, last.month)[1]
            end = datetime.date(year, last.month, days)
        else:
            start, end = max(start, first or start), min(end, last or end)
        if start <= end:
            windows.append((start, end))
    return windows


def newest_held(window: Window, latest: datetime.date) -> Window:
    """A month said with no year means the newest one the data has reached."""
    first, last = window
    while first > latest:
        first, last = year_before(first), year_before(last)
    return first, last


def year_before(day: datetime.date) -> datetime.date:
    """The same day a year earlier. A month's end stays a month's end."""
    ends = [calendar.monthrange(y, day.month)[1] for y in (day.year, day.year - 1)]
    number = ends[1] if day.day == ends[0] else min(day.day, ends[1])
    return day.replace(year=day.year - 1, day=number)


def outside_data(windows: list[Window], held: Window) -> bool:
    """True when something asked for lies beyond the months we hold."""
    return any(
        (a != datetime.date.min and a.strftime("%Y-%m") < held[0].strftime("%Y-%m"))
        or b.strftime("%Y-%m") > held[1].strftime("%Y-%m")
        for a, b in windows
    )


def read(
    conn: sqlite3.Connection, sql: str, windows: list[Window], **params: object
) -> list[tuple]:
    rows: list[tuple] = []
    for first, last in windows:
        bounds = {
            "basin": BASIN,
            "start": first.isoformat(),
            "end": (last + datetime.timedelta(days=1)).isoformat(),
            "bad_salinity_wmo": BAD_SALINITY_WMO,
        }
        rows += queries.fetch(conn, sql, bounds | params)
    return rows


def period_of(times: list[str]) -> str:
    """The first and last day that actually have data."""
    return f"{min(times)[:10]} to {max(times)[:10]}"


def profile(
    plan: QueryPlan, words: dict, conn: sqlite3.Connection, windows: list[Window]
) -> tuple | None:
    asked = max(charts.STANDARD_LEVELS[-1], plan.depth_dbar or 0)
    deepest = asked + charts.MAX_GAP_DBAR
    rows = read(conn, queries.LEVELS, windows, metric=plan.metric, max_pres=deepest)
    points, profiles, floats = charts.average_profile(rows)
    if not points:
        return None
    period = period_of([row[2] for row in rows if row[0] in profiles])
    label = words[plan.metric]
    text = words["profile"].format(
        period=period,
        label=label,
        top=points[0][0],
        first=f"{points[0][1]:.2f}",
        bottom=points[-1][0],
        last=f"{points[-1][1]:.2f}",
        n=len(profiles),
        f=len(floats),
    )
    notes = [words["mixed"]]
    years = sorted({row[2][:4] for row in rows if row[0] in profiles})
    if len(years) > 1:
        notes.append(words["pooled"].format(years=", ".join(years)))
    if plan.depth_dbar is not None:
        text, note = at_depth(plan.depth_dbar, rows, text, words, period, label)
        notes.insert(0, note)
    chart = charts.chart(
        "profile",
        [value for _, value, _ in points],
        [(f"{label}, n={len(profiles)}", [level for level, _, _ in points])],
        x_label=label,
        y_label=words["pressure"],
        invert_y=True,
    )
    return text, chart, notes, period


def at_depth(
    depth: int, rows: list[tuple], text: str, words: dict, period: str, label: str
) -> tuple[str, str]:
    """The sentence for the one depth asked for, and the note that goes with it."""
    start = charts.READINGS_END_DBAR - charts.END_GAP_DBAR
    end_gap = charts.END_GAP_DBAR if start <= depth <= charts.READINGS_END_DBAR else 0
    points, _, floats = charts.average_profile(rows, (depth,), end_gap)
    if not points:
        return text, words["no_depth"].format(depth=depth)
    _, value, count = points[0]
    sentence = words["at_depth"].format(
        period=period,
        label=label,
        depth=depth,
        value=f"{value:.2f}",
        n=count,
        f=len(floats),
    )
    note = words["whole_profile"]
    if end_gap:
        note = f"{note} {words['readings_end'].format(end=start)}"
    return sentence, note


def timeseries(
    plan: QueryPlan, words: dict, conn: sqlite3.Connection, windows: list[Window]
) -> tuple | None:
    rows = read(
        conn,
        queries.LEVELS,
        windows,
        metric=plan.metric,
        max_pres=charts.SURFACE_DBAR,
    )
    by_month, floats = charts.monthly_surface(rows)
    if not by_month:
        return None
    months = [m for first, last in windows for m in months_between(first, last)]
    means = [charts.mean(by_month[m]) if m in by_month else None for m in months]
    counts = [len(by_month.get(m, [])) for m in months]
    held = {m: charts.mean(v) for m, v in by_month.items()}
    low, high = min(held, key=held.get), max(held, key=held.get)
    period = period_of([row[2] for row in rows])
    label = words[plan.metric]
    lang = words["lang"]
    text = words["timeseries"].format(
        surface=charts.SURFACE_DBAR,
        period=period,
        label=label,
        low=f"{held[low]:.1f}",
        low_month=month_name(low, lang),
        high=f"{held[high]:.1f}",
        high_month=month_name(high, lang),
        n=sum(counts),
        f=len(floats),
    )
    chart = charts.chart(
        "line",
        months,
        [(label, means), (words["profiles"], counts)],
        x_label=words["month"],
        y_label=label,
    )
    chart["series"][1]["table_only"] = True  # a count, not a temperature
    notes = [words["empty_months"]] if None in means else []
    return text, chart, notes, period


def months_between(first: datetime.date, last: datetime.date) -> list[str]:
    start = first.year * 12 + first.month - 1
    end = last.year * 12 + last.month - 1
    return [f"{n // 12}-{n % 12 + 1:02d}" for n in range(start, end + 1)]


def yearly(
    plan: QueryPlan, words: dict, conn: sqlite3.Connection, windows: list[Window]
) -> tuple | None:
    """One surface figure for each year, each from that year's own readings."""
    years, means, counts, times = [], [], [], []
    spans: list[Window] = []
    empty: list[Window] = []
    for window in windows:
        rows = read(
            conn,
            queries.LEVELS,
            [window],
            metric=plan.metric,
            max_pres=charts.SURFACE_DBAR,
        )
        by_month, floats = charts.monthly_surface(rows)
        if not by_month:
            empty.append(window)
            continue
        years.append(str(window[0].year))
        means.append(charts.mean([v for month in by_month.values() for v in month]))
        counts.append(len(floats))
        times += [row[2] for row in rows]
        spans.append(window)
    if not years:
        return None
    label = words[plan.metric]
    figures = "; ".join(
        words["year_figure"].format(year=year, value=f"{value:.2f}", f=count)
        for year, value, count in zip(years, means, counts, strict=True)
    )
    text = words["yearly"].format(label=label, figures=figures)
    chart = charts.chart(
        "bar",
        years,
        [(label, means), (words["floats"], counts)],
        x_label=words["year"],
        y_label=label,
    )
    chart["series"][1]["table_only"] = True  # a count, not a temperature
    notes = [words["mixed"]]
    if len(set(counts)) > 1:
        notes.append(words["float_counts"])
    if plan.date_from or plan.date_to:
        notes.append(words["counted"].format(parts=parts_of(spans, words)))
    if empty:
        notes.append(words["no_year"].format(years=parts_of(empty, words)))
    return text, chart, notes, period_of(times)


def parts_of(spans: list[Window], words: dict) -> str:
    """The months each window covers, as "Mar 2024; Mar 2025"."""
    parts = []
    for first, last in spans:
        start = month_name(f"{first.year}-{first.month:02d}", words["lang"])
        end = month_name(f"{last.year}-{last.month:02d}", words["lang"])
        parts.append(start if start == end else f"{start} - {end}")
    return "; ".join(parts)


def float_map(
    plan: QueryPlan, words: dict, conn: sqlite3.Connection, windows: list[Window]
) -> tuple | None:
    """There is no map in Round 1, so this is a table of each float's last position."""
    rows = read(conn, queries.FLOATS, windows)
    if not rows:
        return None
    labels, counts, lats, lons = [], [], [], []
    for wmo, group in groupby(rows, key=itemgetter(0)):
        seen = list(group)
        _, time, lat, lon = seen[-1]
        labels.append(f"{wmo} ({time[:10]})")
        counts.append(len(seen))
        lats.append(round(lat, 2))
        lons.append(round(lon, 2))
    period = period_of([row[1] for row in rows])
    text = words["float_map"].format(period=period, f=len(labels), n=len(rows))
    chart = charts.chart(
        "table",
        labels,
        [(words["profiles"], counts), (words["lat"], lats), (words["lon"], lons)],
        x_label=words["float"],
    )
    return text, chart, [], period


BUILDERS = {"profile": profile, "timeseries": timeseries, "float_map": float_map}
