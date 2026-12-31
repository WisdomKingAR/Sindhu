"""Say the tested estimate that ingest/build_estimates.py stored.

run() is the only entry point. It reads the database, never writes, and works out no
figure of its own.
"""

import calendar
import datetime
import sqlite3

from app.core.schema import QueryPlan
from app.features.estimate.templates import TEXT
from app.features.planner import messages, words

READ = (
    "SELECT value, low, high, data_from, data_to, used, tested_miss, naive_miss,"
    " inside, source_id FROM estimate WHERE kind = ? AND place = ? AND target = ?"
)
ORIGIN = "SELECT title, url, retrieved_on FROM source WHERE source_id = ?"


def run(plan: QueryPlan, lang: str, conn: sqlite3.Connection) -> dict:
    said = {key: texts[lang] for key, texts in TEXT.items()}
    refusal = messages.say(messages.REASONS["forecast"], lang)
    kind = "sea" if plan.domain == "ocean" else "water"
    year, month = words.SEA_TARGET if kind == "sea" else words.WATER_TARGET
    if words.today() > datetime.date(year, month, calendar.monthrange(year, month)[1]):
        return _refuse(refusal)

    target = f"{year}-{month:02d}"
    lines, warnings, found = [], [], []
    for name, place in _places(plan, kind):
        if place and place.level == "unit":
            warnings.append(said["district_only"].format(district=name))
        try:
            cursor = conn.execute(READ, (kind, name, target))
        except sqlite3.OperationalError as error:
            if "no such table" not in str(error):
                raise
            return _refuse(refusal)
        row = cursor.fetchone()
        if row is None:
            lines.append(said["none"].format(place=name))
            continue
        row = dict(zip((c[0] for c in cursor.description), row, strict=True))
        found.append(row)
        lines.append(_said(said, kind, name, row, year))
    if not found:
        return _refuse(" ".join(lines) or refusal, warnings)

    if kind == "water":
        warnings.append(said["own_well"])
    title, url, retrieved_on = conn.execute(ORIGIN, (found[0]["source_id"],)).fetchone()
    first = min(row["data_from"] for row in found)
    last = max(row["data_to"] for row in found)
    return {
        "status": "answer",
        "text": "\n\n".join(lines),
        "chart": None,
        "sources": [
            {
                "title": title,
                "url": url,
                "period": f"{first} to {last}",
                "retrieved_on": retrieved_on,
            }
        ],
        "warnings": warnings,
    }


def _places(plan: QueryPlan, kind: str) -> list[tuple]:
    """(name in the table, place asked about). A taluka gets its district."""
    if kind == "sea":
        return [(plan.basin, None)]
    return [(p.district if p.level == "unit" else p.name, p) for p in plan.places]


def _said(said: dict, kind: str, name: str, row: dict, year: int) -> str:
    digits = 1 if kind == "water" else 2
    newest = row["data_to"]
    if kind == "sea":
        newest = datetime.date.fromisoformat(newest).strftime("%d-%m-%Y")
    slots = {
        "place": name,
        "value": f"{row['value']:.{digits}f}",
        "low": f"{row['low']:.{digits}f}",
        "high": f"{row['high']:.{digits}f}",
        "miss": f"{row['tested_miss']:.2f}",
        "naive": f"{row['naive_miss']:.2f}",
        "inside": f"{100 * row['inside']:.0f}",
        "used": row["used"],
        "to": newest,
        "ahead": year - int(row["data_to"][:4]),
    }
    parts = (kind, f"{kind}_tested", f"{kind}_basis")
    return " ".join(said[part].format(**slots) for part in parts)


def _refuse(message: str, warnings: list[str] | None = None) -> dict:
    return {
        "status": "refuse",
        "text": message,
        "chart": None,
        "sources": [],
        "warnings": warnings or [],
    }
