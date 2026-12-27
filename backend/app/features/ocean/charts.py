"""Turn readings into the numbers and chart shapes of docs/02 section 6."""

from bisect import bisect_left
from itertools import groupby
from operator import itemgetter

# Pressures in dbar that every profile is brought to before averaging.
STANDARD_LEVELS = (10, 20, 30, 50, 75, 100, 150, 200, 250, 300, 350, 400, 450)
# Readings further apart than this are a gap, and nothing is estimated across it.
MAX_GAP_DBAR = 50
SURFACE_DBAR = 10
# The download stops here (MAX_PRES_DBAR in ingest/ingest_argo.py), so at this depth
# there is rarely a deeper reading to estimate from.
READINGS_END_DBAR = 500
END_GAP_DBAR = 5


def mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 2)


def at_level(
    pres: list[float], values: list[float], level: float, end_gap: float = 0
) -> float | None:
    """The value at one pressure, only when readings surround it closely.

    With `end_gap`, a profile that stops that little short gives its deepest reading.
    """
    i = bisect_left(pres, level)
    if pres and i == len(pres) and level - pres[-1] <= end_gap:
        return values[-1]
    if i < len(pres) and pres[i] == level:
        return values[i]
    if i in (0, len(pres)) or pres[i] - pres[i - 1] > MAX_GAP_DBAR:
        return None
    share = (level - pres[i - 1]) / (pres[i] - pres[i - 1])
    return values[i - 1] + share * (values[i] - values[i - 1])


def average_profile(
    rows: list[tuple], levels: tuple[int, ...] = STANDARD_LEVELS, end_gap: float = 0
) -> tuple[list[tuple], set[str], set[str]]:
    """Return (level, mean, profiles used) and the profiles and floats that count."""
    by_level: dict[int, list[float]] = {level: [] for level in levels}
    profiles: set[str] = set()
    floats: set[str] = set()
    for profile_id, group in groupby(rows, key=itemgetter(0)):
        readings = list(group)
        pres = [row[3] for row in readings]
        values = [row[4] for row in readings]
        for level in levels:
            value = at_level(pres, values, level, end_gap)
            if value is not None:
                by_level[level].append(value)
                profiles.add(profile_id)
                floats.add(readings[0][1])
    points = [(lv, mean(v), len(v)) for lv, v in by_level.items() if v]
    return points, profiles, floats


def monthly_surface(rows: list[tuple]) -> tuple[dict[str, list[float]], set[str]]:
    """Each profile's shallowest reading, grouped by month, and the floats used."""
    by_month: dict[str, list[float]] = {}
    floats: set[str] = set()
    for _, group in groupby(rows, key=itemgetter(0)):
        _, wmo, time, _, value = next(group)  # rows arrive shallowest first
        by_month.setdefault(time[:7], []).append(value)
        floats.add(wmo)
    return by_month, floats


def chart(kind: str, x: list, series: list[tuple[str, list]], **extra: object) -> dict:
    base = {
        "kind": kind,
        "x": x,
        "series": [{"name": name, "y": y} for name, y in series],
        "x_label": "",
        "y_label": "",
        "invert_y": False,
        "thresholds": [],
    }
    return base | extra
