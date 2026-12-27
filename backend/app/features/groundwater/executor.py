"""Checked plan in, figures out. Every number here comes from the database."""

from collections.abc import Callable
from dataclasses import replace

from sqlalchemy import Connection

from app.core.schema import Place, QueryPlan
from app.features.answer.templates import output_language, say
from app.features.groundwater import intents, queries
from app.features.groundwater.charts import chart
from app.features.groundwater.context import Context, Result

HANDLERS = {
    "value": intents.value,
    "compare": intents.compare,
    "trend": intents.trend,
    "timeseries": intents.trend,
    "rank": intents.rank,
    "category_count": intents.category_count,
    "sector_split": intents.sector_split,
    "category_change": intents.category_change,
}


def execute(plan: QueryPlan, connection: Connection) -> Result:
    """`plan.places` must already hold stored names, as the planner returns them."""
    language = output_language(plan.language)
    years = queries.held_years(connection)
    ctx = Context(plan, connection, language, years)
    if plan.intent == "coverage" and years:
        return _coverage(ctx)
    handler = HANDLERS.get(plan.intent)
    if handler is None:
        return Result("refuse", say("unsupported", language))
    if not years or not plan.places:
        return ctx.no_data()
    if plan.intent in ("value", "compare") and len(plan.years or []) > 1:
        handler = intents.trend
    asked = plan.years or []
    if len(asked) > 1 and plan.intent in ("category_count", "sector_split"):
        return _each_year(ctx, handler, asked)
    if len(asked) > 1 and plan.intent == "rank":
        ctx.warn("one_year", years=", ".join(map(str, asked)), year=ctx.year)
    return handler(ctx)


def _each_year(
    ctx: Context, handler: Callable[[Context], Result], years: list[int]
) -> Result:
    """One sentence for each year. The chart is that of the last one."""
    results = []
    for year in years:
        plan = ctx.plan.model_copy(update={"years": [year]})
        results.append(handler(replace(ctx, plan=plan)))  # the notes are shared
    answered = [r for r in results if r.status == "answer"]
    if not answered:
        return results[-1]
    shown = max(y for y, r in zip(years, results) if r.status == "answer")
    ctx.warn("chart_year", year=shown)
    text = " ".join(r.text for r in results)
    return replace(answered[-1], text=text)


def _coverage(ctx: Context) -> Result:
    """How many talukas each year has, for the places named or the whole state."""
    if not ctx.plan.places:
        state = Place(level="state", name="Maharashtra", state="Maharashtra")
        ctx = replace(ctx, plan=ctx.plan.model_copy(update={"places": [state]}))
    rows = ctx.scope_rows()
    ctx.used = rows
    counts = [sum(r.assessment_year == y for r in rows) for y in ctx.years]
    listed = ", ".join(f"{y}: {c}" for y, c in zip(ctx.years, counts))
    drawn = chart(
        "table",
        [str(y) for y in ctx.years],
        [(ctx.say("talukas"), counts)],
        x_label=ctx.say("year"),
    )
    return ctx.answer(ctx.say("coverage", scope=ctx.scope_label(), items=listed), drawn)
