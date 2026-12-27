"""One function for each kind of question."""

from app.features.groundwater.charts import chart
from app.features.groundwater.context import Context, Result
from app.features.groundwater.measures import Item, category_for, value_of

CATEGORIES = ("safe", "semi_critical", "critical", "over_exploited", "saline")
SECTORS = {
    "irrigation": "extract_irrigation_ham",
    "domestic": "extract_domestic_ham",
    "industrial": "extract_industrial_ham",
}


def _place_items(ctx: Context) -> list[Item]:
    """One item for each named place that has rows in the year asked."""
    items = []
    for place in ctx.plan.places:
        rows = [r for r in ctx.rows(place) if r.assessment_year == ctx.year]
        if rows:
            label = ctx.label(place)
            items.append(Item(place.name, label, rows, place.level == "unit"))
    units = [i.rows[0] for i in items if i.is_unit]
    _, out = ctx.same_kind(units)
    return [i for i in items if not (i.is_unit and i.rows[0] in out)]


def value(ctx: Context) -> Result:
    if len(ctx.plan.places) > 1:
        return compare(ctx)
    items = _place_items(ctx)
    if not items:
        return ctx.no_data()
    ctx.use(items)
    item = items[0]
    figure = value_of(item, ctx.metric)
    fields = {"year": ctx.year, "place": item.label, "value": ctx.show(figure)}
    if ctx.metric == "stage_pct":
        category = category_for(item)
        fields["category"] = ctx.say(category or "not_given")
        key = "value_stage_none" if figure is None else "value_stage"
    else:
        key, fields["metric"] = "value_volume", ctx.say(ctx.metric)
    drawn = chart(
        "stat",
        [item.label],
        [(ctx.say(ctx.metric), [figure])],
        y_label=ctx.y_label(),
        metric=ctx.metric,
    )
    return ctx.answer(ctx.say(key, **fields), drawn)


def compare(ctx: Context) -> Result:
    items = _place_items(ctx)
    if not items:
        return ctx.no_data()
    ctx.use(items)
    figures = [value_of(i, ctx.metric) for i in items]
    listed = "; ".join(f"{i.label} {ctx.show(v)}" for i, v in zip(items, figures))
    text = ctx.say("compare", year=ctx.year, metric=ctx.say(ctx.metric), items=listed)
    drawn = chart(
        "bar",
        [i.label for i in items],
        [(ctx.say(ctx.metric), figures)],
        y_label=ctx.y_label(),
        metric=ctx.metric,
    )
    return ctx.answer(text, drawn)


def trend(ctx: Context) -> Result:
    years = ctx.plan.years or ctx.years
    series, sentences = [], []
    for place in ctx.plan.places:
        rows = [r for r in ctx.rows(place) if r.assessment_year in years]
        if not rows:
            continue
        label = ctx.label(place)
        rows = _comparable_years(ctx, label, rows, place.level == "unit")
        figures = []
        for year in years:
            of_year = [r for r in rows if r.assessment_year == year]
            item = Item(place.name, label, of_year, place.level == "unit")
            if of_year:
                ctx.use([item])
            figures.append(value_of(item, ctx.metric) if of_year else None)
        series.append((label, figures))
        by_year = ", ".join(f"{y}: {ctx.show(v)}" for y, v in zip(years, figures))
        sentences.append(f"{label}, {by_year}")
    if not series:
        return ctx.no_data()
    ctx.warn("boundaries")
    text = ctx.say("trend", metric=ctx.say(ctx.metric), items=". ".join(sentences))
    drawn = chart(
        "line",
        [str(y) for y in years],
        series,
        x_label=ctx.say("year"),
        y_label=ctx.y_label(),
        metric=ctx.metric,
    )
    return ctx.answer(text, drawn)


def _comparable_years(ctx: Context, label: str, rows: list, is_unit: bool) -> list:
    """A taluka's years count only if assessed the same way as its newest one."""
    if not is_unit:
        return rows
    newest = max(rows, key=lambda r: r.assessment_year).assessed_as
    out = [str(r.assessment_year) for r in rows if r.assessed_as != newest]
    if out:
        ctx.warn("years_left_out", place=label, years=", ".join(out))
    return [r for r in rows if r.assessed_as == newest]


def _group_items(ctx: Context, counting: bool = False) -> tuple[list[Item], list]:
    """The talukas or districts inside the named places, and rows left out.

    A count takes every unit, as the state report does. A ranking does not.
    """
    rows = ctx.scope_rows(ctx.year)
    if ctx.plan.group_by == "district":
        groups: dict[str, list] = {}
        for row in rows:
            groups.setdefault(row.district, []).append(row)
        return [
            Item(n, ctx.say("district_name", name=n), g, False)
            for n, g in groups.items()
        ], []
    if counting:
        if len({r.assessed_as for r in rows}) > 1:
            ctx.warn("mixed_count")
        kept, out = rows, []
    else:
        kept, out = ctx.same_kind(rows)
    return [Item(r.unit_name, r.unit_name, [r], True) for r in kept], out


def _units_word(ctx: Context) -> str:
    return ctx.say("districts" if ctx.plan.group_by == "district" else "talukas")


def _cut(ctx: Context, items: list) -> list:
    """At most plan.limit entries, and say so when some are not shown."""
    if len(items) > ctx.plan.limit:
        ctx.warn("truncated", shown=ctx.plan.limit, total=len(items))
    return items[: ctx.plan.limit]


def _ordered(ctx: Context, items: list[Item], metric: str) -> list[Item]:
    sign = 1 if ctx.ascending else -1

    def order(item: Item) -> tuple:
        figure = value_of(item, metric)
        return (figure is None, sign * (figure or 0), item.name)

    return sorted(items, key=order)


def rank(ctx: Context) -> Result:
    items, _ = _group_items(ctx, counting=bool(ctx.plan.category))
    if not items:
        return ctx.no_data()
    ctx.use(items)
    if ctx.plan.category:
        return _in_category(ctx, items, table=False)
    unranked = [i.label for i in items if value_of(i, ctx.metric) is None]
    if unranked:
        ctx.warn("not_ranked", names=", ".join(unranked))
    ranked = [i for i in items if value_of(i, ctx.metric) is not None]
    shown = _cut(ctx, _ordered(ctx, ranked, ctx.metric))
    if not shown:
        return ctx.no_data()
    figures = [value_of(i, ctx.metric) for i in shown]
    listed = ", ".join(f"{i.name} ({ctx.show(v)})" for i, v in zip(shown, figures))
    text = ctx.say(
        "rank_low" if ctx.ascending else "rank_high",
        year=ctx.year,
        units=_units_word(ctx),
        scope=ctx.scope_label(),
        metric=ctx.say(ctx.metric),
        items=listed,
    )
    drawn = chart(
        "hbar",
        [i.name for i in shown],
        [(ctx.say(ctx.metric), figures)],
        y_label=ctx.y_label(),
        metric=ctx.metric,
    )
    return ctx.answer(text, drawn)


def _in_category(ctx: Context, items: list[Item], table: bool) -> Result:
    """The count of one category and the list behind it."""
    wanted = ctx.plan.category
    found = [i for i in items if category_for(i) == wanted]
    found = _ordered(ctx, found, "stage_pct")
    shown = _cut(ctx, found)
    figures = [value_of(i, "stage_pct") for i in shown]
    listed = ", ".join(
        f"{i.name} ({ctx.show(v, 'stage_pct')})" for i, v in zip(shown, figures)
    )
    text = ctx.say(
        "category_list" if found else "category_none",
        year=ctx.year,
        count=len(found),
        total=len(items),
        units=_units_word(ctx),
        scope=ctx.scope_label(),
        category=ctx.say(wanted),
        items=listed,
    )
    stage = (f"{ctx.say('stage_pct')} (%)", figures)
    names = [i.name for i in shown]
    if table:
        level = "district" if ctx.plan.group_by == "district" else "taluka"
        series = [(ctx.say("category"), [wanted] * len(shown)), stage]
        return ctx.answer(text, chart("table", names, series, x_label=ctx.say(level)))
    drawn = chart("hbar", names, [stage], y_label=stage[0], metric="stage_pct")
    return ctx.answer(text, drawn)


def category_count(ctx: Context) -> Result:
    items, _ = _group_items(ctx, counting=True)
    if not items:
        return ctx.no_data()
    ctx.use(items)
    if ctx.plan.category:
        return _in_category(ctx, items, table=True)
    categories = [category_for(i) for i in items]
    present = [c for c in (*CATEGORIES, None) if c in categories]
    names = [ctx.say(c or "not_given") for c in present]
    counts = [categories.count(c) for c in present]
    text = ctx.say(
        "category_counts",
        year=ctx.year,
        units=_units_word(ctx),
        scope=ctx.scope_label(),
        total=len(items),
        items=", ".join(f"{n} {c}" for n, c in zip(names, counts)),
    )
    units = _units_word(ctx)
    drawn = chart("bar", names, [(units, counts)], y_label=units)
    return ctx.answer(text, drawn)


def sector_split(ctx: Context) -> Result:
    items = _place_items(ctx)
    if not items:
        return ctx.no_data()
    ctx.use(items)
    figures = {
        sector: [value_of(i, column) for i in items]
        for sector, column in SECTORS.items()
    }
    sentences = []
    for n, item in enumerate(items):
        whole = value_of(item, "extract_total_ham")
        parts = []
        for sector in SECTORS:
            part = figures[sector][n]
            share = (
                f" ({100 * part / whole:.2f}%)" if whole and part is not None else ""
            )
            shown = ctx.show(part, "extract_total_ham")
            parts.append(f"{ctx.say(sector)} {shown}{share}")
        sentences.append(
            ctx.say(
                "sector",
                year=ctx.year,
                place=item.label,
                items=", ".join(parts),
                total=ctx.show(whole, "extract_total_ham"),
            )
        )
    drawn = chart(
        "stacked",
        [i.label for i in items],
        [(ctx.say(s), figures[s]) for s in SECTORS],
        y_label="ham",
    )
    return ctx.answer(" ".join(sentences), drawn)


def _year_pair(ctx: Context) -> tuple[int, int]:
    years = ctx.plan.years or ctx.years[-2:]
    if len(years) > 1:
        return years[0], years[-1]
    at = ctx.years.index(years[0])
    at = max(at, 1)
    return ctx.years[at - 1], ctx.years[at]


def category_change(ctx: Context) -> Result:
    first, last = _year_pair(ctx)
    rows = ctx.scope_rows()
    old = {r.unit_id: r for r in rows if r.assessment_year == first}
    new = {r.unit_id: r for r in rows if r.assessment_year == last}
    pairs = [
        (old[k], new[k])
        for k in old.keys() & new.keys()
        if old[k].assessed_as == new[k].assessed_as
        if old[k].category and new[k].category
    ]
    if not pairs:
        return ctx.no_data()
    ctx.use([Item(r.unit_name, r.unit_name, [r], True) for p in pairs for r in p])
    ctx.warn("boundaries")
    ctx.warn("change_meaning")
    left = len(old.keys() | new.keys()) - len(pairs)
    if left:
        ctx.warn("change_left_out", count=left)
    changed = sorted(
        (
            (a, b)
            for a, b in pairs
            if a.category != b.category
            if ctx.plan.category in (None, b.category)
        ),
        key=lambda p: (p[1].district, p[1].unit_name),
    )
    return _change_answer(ctx, changed, len(pairs), first, last)


def _change_answer(
    ctx: Context, changed: list, total: int, first: int, last: int
) -> Result:
    shown = _cut(ctx, changed)
    listed = "; ".join(
        f"{b.unit_name} ({ctx.say(a.category)} → {ctx.say(b.category)})"
        for a, b in shown
    )
    text = ctx.say(
        "change" if changed else "change_none",
        first=first,
        last=last,
        count=len(changed),
        total=total,
        scope=ctx.scope_label(),
        items=listed,
    )
    series = [
        (ctx.say("category_column", year=first), [a.category for a, _ in shown]),
        (ctx.say("category_column", year=last), [b.category for _, b in shown]),
        (ctx.say("stage_column", year=first), [a.stage_pct for a, _ in shown]),
        (ctx.say("stage_column", year=last), [b.stage_pct for _, b in shown]),
    ]
    names = [b.unit_name for _, b in shown]
    return ctx.answer(text, chart("table", names, series, x_label=ctx.say("taluka")))
