"""Can next October's groundwater depth be estimated better than "same as last year"?

Run from backend/:  python -m research.backtest_levels

Each well's October depth is estimated from its own earlier Octobers. A district's
figure is the middle value over the same wells, estimated and measured. The method is
chosen on 1995 to 2014 and then scored once on 2015 onwards. Nothing here is shown in
the app.
"""

from pathlib import Path

import numpy as np
import pandas as pd

FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "levels"
    / "ground_water_level_manual_quarterly_maharashtra_1970_2025.csv"
)
MONTHS = (9, 10)  # just after the monsoon
CHOOSE = range(1995, 2015)
TEST = range(2015, 2026)
MIN_WELLS = 5  # a district needs this many in a year
NAMES = {
    "Ahmadnagar": "Ahilyanagar",
    "Ahmednagar": "Ahilyanagar",  # as the manual file spells it
    "Aurangabad": "Chhatrapati Sambhajinagar",
    "Buldana": "Buldhana",
    "Osmanabad": "Dharashiv",
    "Sindudurg": "Sindhudurg",
}

# Each takes a well's earlier Octobers (a table: one row per year) and estimates the next.
METHODS = {
    "same as last year": lambda past: past.iloc[-1],
    "average of 3 years": lambda past: past.tail(3).mean(),
    "average of 5 years": lambda past: past.tail(5).mean(),
    "average of 10 years": lambda past: past.tail(10).mean(),
    "average of all years": lambda past: past.mean(),
    "half last, half 10": lambda past: (past.iloc[-1] + past.tail(10).mean()) / 2,
}


def octobers() -> tuple[pd.DataFrame, pd.Series]:
    """Depth by year (rows) and well (columns), and each well's district."""
    data = pd.read_csv(FILE, encoding="latin-1", low_memory=False)
    data.columns = [c.strip() for c in data.columns]
    date = pd.to_datetime(data["Date of Monitoring"], format="%d-%m-%Y")
    data = data.assign(year=date.dt.year, depth=data["Water Level, m bgl"])
    data = data[date.dt.month.isin(MONTHS) & data.depth.between(0, 100)]
    district = data.groupby("Well ID")["District Name"].first()
    district = district.str.strip().replace(NAMES)
    return data.pivot_table("depth", "year", "Well ID", "median"), district


def errors(
    table: pd.DataFrame, district: pd.Series, years: range, ahead: int = 1
) -> pd.DataFrame:
    """One row per district and year: how far each method missed, in metres.

    `ahead` is how many years before the measured one the last known reading is.
    """
    rows = []
    for year in years:
        past = table.loc[: year - ahead]
        # Same wells for every method: read this year, `ahead` years before and
        # 5 times up to then.
        wells = table.columns[
            table.loc[year].notna()
            & table.loc[year - ahead].notna()
            & (past.notna().sum() >= 5)
        ]
        history = past[wells].ffill()
        # A missing year is skipped, not filled, in the averages.
        estimates = {
            name: history.iloc[-1]
            if name == "same as last year"
            else method(past[wells])
            for name, method in METHODS.items()
        }
        estimates["half last, half 10"] = (
            history.iloc[-1] + past[wells].tail(10).mean()
        ) / 2
        frame = pd.DataFrame(estimates).assign(
            measured=table.loc[year, wells], district=district.reindex(wells)
        )
        grouped = frame.groupby("district")
        middle = grouped.median()[grouped.size() >= MIN_WELLS]
        miss = middle[list(METHODS)].sub(middle.measured, axis=0)
        rows.append(miss.assign(year=year, measured=middle.measured))
    return pd.concat(rows)


def main() -> None:
    table, district = octobers()
    chosen_on = errors(table, district, CHOOSE)
    tested_on = errors(table, district, TEST)
    print(f"{table.shape[1]} wells, {table.index.min()} to {table.index.max()}")
    print("Average miss in metres for a district's October depth")
    print(f"{'method':24s}{'1995-2014':>10s}{'2015-2025':>10s}")
    for name in METHODS:
        a, b = chosen_on[name].abs().mean(), tested_on[name].abs().mean()
        print(f"{name:24s}{a:10.2f}{b:10.2f}")
    best = min(METHODS, key=lambda n: chosen_on[n].abs().mean())
    low, high = np.quantile(chosen_on[best], [0.1, 0.9])
    base = "same as last year"
    better = (tested_on[best].abs() < tested_on[base].abs()).mean()
    inside = tested_on[best].between(low, high).mean()
    yearly = tested_on.assign(a=tested_on[best].abs(), b=tested_on[base].abs())
    yearly = yearly.groupby("year")[["a", "b"]].mean()
    print(f"\nChosen on the earlier years: {best}")
    print(f"Closer than last year in {better:.0%} of district-years ({len(tested_on)})")
    print(f"Years it did better: {(yearly.a < yearly.b).sum()} of {len(yearly)}")
    print(f"80% range from earlier years: {low:+.2f} to {high:+.2f} m")
    print(f"Share of later misses inside that range: {inside:.0%}")


if __name__ == "__main__":
    main()
