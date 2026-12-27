"""Checked plan in, figures out. Every number here comes from the database."""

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


def execute(plan: QueryPlan, connection: Connection, ascending: bool = False) -> Result:
    """`plan.places` must already hold stored names, as the planner returns them."""
    language = output_language(plan.language)
    years = queries.held_years(connection)
    ctx = Context(plan, connection, language, years, ascending)
    if plan.intent == "coverage" and years:
        return _coverage(ctx)
    handler = HANDLERS.get(plan.intent)
    if handler is None:
        return Result("refuse", say("unsupported", language))
    if not years or not plan.places:
        return ctx.no_data()
    if plan.intent in ("value", "compare") and len(plan.years or []) > 1:
        handler = intents.trend
    return handler(ctx)


def _coverage(ctx: Context) -> Result:
    state = Place(level="state", name="Maharashtra", state="Maharashtra")
    rows = ctx.rows(state)
    ctx.used = rows
    counts = [sum(r.assessment_year == y for r in rows) for y in ctx.years]
    listed = ", ".join(f"{y}: {c}" for y, c in zip(ctx.years, counts))
    drawn = chart(
        "table",
        [str(y) for y in ctx.years],
        [(ctx.say("talukas"), counts)],
        x_label=ctx.say("year"),
    )
    return ctx.answer(ctx.say("coverage", items=listed), drawn)
