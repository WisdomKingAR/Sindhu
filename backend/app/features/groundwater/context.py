"""What every intent needs: the plan, the connection, and notes to collect."""

from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import Connection

from app.core.schema import Place, QueryPlan
from app.features.answer.templates import hectare_metres, percent, say
from app.features.groundwater import queries
from app.features.groundwater.measures import Item
from app.features.groundwater.queries import Row


@dataclass
class Result:
    status: str  # "answer" or "refuse"
    text: str
    chart: dict | None = None
    sources: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    sql: str = ""
    row_count: int = 0


@dataclass
class Context:
    plan: QueryPlan
    connection: Connection
    language: str
    years: list[int]  # years held
    ascending: bool
    warnings: list[str] = field(default_factory=list)
    used: list[Row] = field(default_factory=list)  # rows behind the answer
    sql: set[str] = field(default_factory=set)

    @property
    def metric(self) -> str:
        return self.plan.metric or "stage_pct"

    @property
    def year(self) -> int:
        return max(self.plan.years or self.years)

    def say(self, key: str, **values: object) -> str:
        return say(key, self.language, **values)

    def warn(self, key: str, **values: object) -> None:
        sentence = self.say(key, **values)
        if sentence not in self.warnings:
            self.warnings.append(sentence)

    def show(self, value: float | None, metric: str | None = None) -> str:
        is_stage = (metric or self.metric) == "stage_pct"
        return (percent if is_stage else hectare_metres)(value, self.language)

    def y_label(self) -> str:
        unit = "%" if self.metric == "stage_pct" else "ham"
        name = self.say(self.metric)
        return f"{name[0].upper()}{name[1:]} ({unit})"

    def label(self, place: Place) -> str:
        if place.level == "district":
            return self.say("district_name", name=place.name)
        return place.name

    def rows(self, place: Place) -> list[Row]:
        self.sql.add(queries.ROWS[place.level])
        return queries.place_rows(self.connection, place)

    def scope_rows(self, year: int | None = None) -> list[Row]:
        """Rows of every named place, each taluka once."""
        found = {
            (r.unit_id, r.assessment_year): r
            for place in self.plan.places
            for r in self.rows(place)
            if year is None or r.assessment_year == year
        }
        return list(found.values())

    def scope_label(self) -> str:
        return ", ".join(self.label(p) for p in self.plan.places)

    def same_kind(self, rows: list[Row]) -> tuple[list[Row], list[Row]]:
        """Split off rows assessed on another kind of unit than most of them."""
        if not rows:
            return [], []
        kept = Counter(r.assessed_as for r in rows).most_common(1)[0][0]
        out = [r for r in rows if r.assessed_as != kept]
        if out:
            self.warn(
                "left_out",
                names=", ".join(r.unit_name for r in out),
                kinds=", ".join(sorted({str(r.assessed_as) for r in out})),
                kept=str(kept),
            )
        return [r for r in rows if r.assessed_as == kept], out

    def use(self, items: list[Item]) -> None:
        """Record the rows shown and add the notes that go with them."""
        for item in items:
            self.used += item.rows
            if item.is_unit:
                kinds = {r.assessed_as for r in item.rows}
                if "watershed_apportioned_to_taluka" in kinds:
                    self.warn("watershed")
                continue
            self.warn("computed")
            if len({r.assessed_as for r in item.rows}) > 1:
                self.warn("mixed_total")
            column = "extract_total_ham" if self.metric == "stage_pct" else self.metric
            if any(getattr(r, column) is None for r in item.rows):
                self.warn("missing_in_sum")

    def no_data(self) -> Result:
        years = ", ".join(str(y) for y in self.years)
        return Result("refuse", self.say("no_data", years=years))

    def answer(self, text: str, chart: dict) -> Result:
        # These three name their years in the answer already.
        all_years = ("trend", "category_change", "coverage")
        if self.plan.years is None and self.plan.intent not in all_years:
            text = f"{text} {self.say('latest')}"
        sources = []
        for source_id, year in sorted(
            {(r.source_id, r.assessment_year) for r in self.used}
        ):
            title, url, retrieved_on = queries.source(self.connection, source_id)
            sources.append(
                {
                    "title": title,
                    "url": url,
                    "period": self.say("period", year=year),
                    "retrieved_on": retrieved_on,
                }
            )
        return Result(
            "answer",
            text,
            chart,
            sources,
            self.warnings,
            ";\n".join(sorted(self.sql)),
            len(self.used),
        )
