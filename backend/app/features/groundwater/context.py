"""What every intent needs: the plan, the connection, and notes to collect."""

from collections import Counter
from dataclasses import dataclass, field
from functools import cached_property

from sqlalchemy import Connection

from app.core.schema import Place, QueryPlan
from app.features.answer.templates import hectare_metres, percent, say
from app.features.groundwater import queries
from app.features.groundwater.measures import Item, columns_of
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
    warnings: list[str] = field(default_factory=list)
    used: list[Row] = field(default_factory=list)  # rows behind the answer
    sql: set[str] = field(default_factory=set)

    @property
    def metric(self) -> str:
        return self.plan.metric or "stage_pct"

    @property
    def year(self) -> int:
        return max(self.plan.years or self.years)

    @cached_property
    def repeated(self) -> set[str]:
        return queries.repeated_names(self.connection)

    @cached_property
    def years_given(self) -> list[int]:
        return queries.years_given(self.connection, self.metric)

    def say(self, key: str, **values: object) -> str:
        return say(key, self.language, **values)

    def warn(self, key: str, **values: object) -> None:
        sentence = self.say(key, **values)
        if sentence not in self.warnings:
            self.warnings.append(sentence)

    def show(self, value: float | None, metric: str | None = None) -> str:
        is_stage = (metric or self.metric) == "stage_pct"
        if (metric or self.metric) == "left_ham" and value is not None and value < 0:
            return self.say("overdrawn", value=hectare_metres(-value, self.language))
        return (percent if is_stage else hectare_metres)(value, self.language)

    def y_label(self) -> str:
        unit = "%" if self.metric == "stage_pct" else self.say("volume_unit")
        name = self.say(self.metric)
        return f"{name[0].upper()}{name[1:]} ({unit})"

    def label(self, place: Place) -> str:
        if place.level == "district":
            return self.say("district_name", name=place.name)
        if place.level == "unit":
            return self.unit_label(place.name, place.district)
        return place.name

    def unit_label(self, name: str, district: str | None) -> str:
        """Khed is in two districts, so its district is shown with it."""
        return f"{name} ({district})" if name in self.repeated else name

    def rows(self, place: Place) -> list[Row]:
        self.sql.add(queries.ROWS[place.level])
        return queries.place_rows(self.connection, place)

    def scope_rows(self, year: int | None = None) -> list[Row]:
        """Rows of every named place, each taluka once."""
        found = {}
        for place in self.plan.places:
            rows = self.rows(place)
            rows = [r for r in rows if year is None or r.assessment_year == year]
            if not rows and year:
                self.warn("no_rows", place=self.label(place), years=year)
            found |= {(r.unit_id, r.assessment_year): r for r in rows}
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
                names=", ".join(self.unit_label(r.unit_name, r.district) for r in out),
                kinds=", ".join(sorted({str(r.assessed_as) for r in out})),
                kept=str(kept),
            )
        return [r for r in rows if r.assessed_as == kept], out

    def note_kinds(self, items: list[Item]) -> None:
        """Say which of the places compared were assessed on other kinds of unit."""
        kinds = {i.label: frozenset(str(r.assessed_as) for r in i.rows) for i in items}
        if len(set(kinds.values())) < 2:
            return
        usual = Counter(kinds.values()).most_common(1)[0][0]
        other = {label: found for label, found in kinds.items() if found != usual}
        self.warn(
            "mixed_compare",
            names=", ".join(other),
            kinds=", ".join(sorted(frozenset().union(*other.values()))),
            usual=", ".join(sorted(usual)),
        )

    def not_printed(self, year: int) -> str | None:
        """The sentence for a figure that year's report does not give at all."""
        if year in self.years_given or year not in self.years:
            return None
        years = ", ".join(str(y) for y in self.years_given)
        metric = self.say(self.metric)
        return self.say("not_printed", year=year, metric=metric, years=years)

    def use(self, items: list[Item]) -> None:
        """Record the rows shown and add the notes that go with them."""
        if self.metric == "left_ham":
            self.warn("left_meaning")
        for item in items:
            self.used += item.rows
            missing = self.not_printed(item.rows[0].assessment_year)
            if missing and missing not in self.warnings:
                self.warnings.append(missing)
            if item.is_unit:
                kinds = {r.assessed_as for r in item.rows}
                if "watershed_apportioned_to_taluka" in kinds:
                    self.warn("watershed")
                continue
            self.warn("computed")
            if len({r.assessed_as for r in item.rows}) > 1:
                self.warn("mixed_total")
            columns = columns_of(self.metric)
            if not missing and any(
                getattr(r, c) is None for r in item.rows for c in columns
            ):
                self.warn("missing_in_sum")

    def no_data(self) -> Result:
        years = ", ".join(str(y) for y in self.years)
        return Result("refuse", self.say("no_data", years=years))

    def no_figure(self) -> Result:
        """Rows exist but none has the figure asked for."""
        missing = self.not_printed(self.year)
        return Result("refuse", missing) if missing else self.no_data()

    def answer(self, text: str, chart: dict) -> Result:
        # These three name their years in the answer already.
        all_years = ("trend", "category_change", "coverage")
        if self.plan.years is None and self.plan.intent not in all_years:
            gap = "\n\n" if "\n" in text else " "
            text = f"{text}{gap}{self.say('latest')}"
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
