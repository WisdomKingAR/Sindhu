"""Turn rows into one figure per place. Percentages come from sums, never averages."""

from dataclasses import dataclass

from app.features.groundwater.queries import Row


@dataclass(frozen=True)
class Item:
    name: str  # as stored
    label: str  # as shown
    rows: list[Row]  # one year
    is_unit: bool


def category_of(stage: float) -> str:
    """docs/02 section 7."""
    if stage > 100:
        return "over_exploited"
    if stage > 90:
        return "critical"
    return "semi_critical" if stage > 70 else "safe"


def total(rows: list[Row], column: str) -> float | None:
    """Sum of the values that exist. None if there are none."""
    values = [v for r in rows if (v := getattr(r, column)) is not None]
    return round(sum(values), 2) if values else None


def stage_of(rows: list[Row]) -> float | None:
    usable = [
        r
        for r in rows
        if r.extractable_ham and r.extractable_ham > 0
        if r.extract_total_ham is not None
    ]
    if not usable:
        return None
    pumped = sum(r.extract_total_ham for r in usable)
    return round(100 * pumped / sum(r.extractable_ham for r in usable), 2)


def columns_of(metric: str) -> tuple[str, ...]:
    """The stored columns a figure is worked out from."""
    if metric == "left_ham":
        return ("extractable_ham", "extract_total_ham")
    return ("extract_total_ham",) if metric == "stage_pct" else (metric,)


def left_of(rows: list[Row]) -> float | None:
    """Usable minus pumped, over the rows that have both. It can be below 0."""
    both = [
        r.extractable_ham - r.extract_total_ham
        for r in rows
        if r.extractable_ham is not None and r.extract_total_ham is not None
    ]
    return round(sum(both), 2) if both else None


def value_of(item: Item, metric: str) -> float | None:
    """A taluka keeps the report's own figure. A larger area is summed."""
    if metric == "left_ham":
        return left_of(item.rows)
    if item.is_unit:
        return getattr(item.rows[0], metric)
    return stage_of(item.rows) if metric == "stage_pct" else total(item.rows, metric)


def category_for(item: Item) -> str | None:
    if item.is_unit:
        return item.rows[0].category
    stage = stage_of(item.rows)
    if stage is not None:
        return category_of(stage)
    return "saline" if all(r.category == "saline" for r in item.rows) else None
