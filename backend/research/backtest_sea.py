"""Can Arabian Sea surface temperature be estimated better than "same month last year"?

Run from backend/:  python -m research.backtest_sea

Downloads only the readings in the top 10 dbar since 2005 (a few MB) into
data/ocean_history/, then tests. Methods are chosen on 2012 to 2018 and scored once
on 2019 onwards. Nothing here is shown in the app.
"""

import io
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from ingest.ingest_argo import BOX, QC_GOOD

FOLDER = Path(__file__).resolve().parents[2] / "data" / "ocean_history"
SERVER = "https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv"
YEARS = range(2005, 2027)
CHOOSE = range(2012, 2019)
TEST = range(2019, 2027)
SURFACE_DBAR = 10
MIN_FLOATS = 5  # a month with fewer is left out, not filled
FIELDS = (
    "platform_number,cycle_number,time,pres,temp,temp_qc,temp_adjusted,"
    "temp_adjusted_qc,data_mode"
)


def year_of_readings(year: int) -> pd.DataFrame:
    path = FOLDER / f"surface_{year}.csv"
    if not path.exists():
        west, east, south, north = BOX
        limits = [
            f"longitude>={west}",
            f"longitude<={east}",
            f"latitude>={south}",
            f"latitude<={north}",
            f"pres<={SURFACE_DBAR}",
            f"time>={year}-01-01T00:00:00Z",
            f"time<{year + 1}-01-01T00:00:00Z",
        ]
        query = "&".join([FIELDS, *(urllib.parse.quote(x, safe="=") for x in limits)])
        with urllib.request.urlopen(f"{SERVER}?{query}", timeout=300) as reply:
            body = reply.read()
        FOLDER.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    # The second line of the reply holds units.
    return pd.read_csv(io.BytesIO(path.read_bytes()), skiprows=[1])


def monthly() -> pd.Series:
    """Mean surface temperature of each month: one value per profile, then averaged."""
    data = pd.concat([year_of_readings(y) for y in YEARS])
    adjusted = data.data_mode.isin(["A", "D"])
    temp = data.temp.where(~adjusted, data.temp_adjusted)
    flag = data.temp_qc.where(~adjusted, data.temp_adjusted_qc)
    data = data.assign(t=temp)[pd.to_numeric(flag, errors="coerce").isin(QC_GOOD)]
    data = data.dropna(subset=["t"])
    profile = data.groupby(["platform_number", "cycle_number"]).agg(
        t=("t", "mean"), time=("time", "first")
    )
    month = pd.to_datetime(profile.time).dt.strftime("%Y-%m")
    floats = profile.index.get_level_values(0)
    grouped = profile.assign(month=month, float=floats).groupby("month")
    means = grouped.t.mean()[grouped.float.nunique() >= MIN_FLOATS]
    means.index = pd.PeriodIndex(means.index, freq="M")
    return means.reindex(pd.period_range(means.index.min(), means.index.max()))


def estimates(series: pd.Series, ahead: int) -> pd.DataFrame:
    """For each month, what each method would have said `ahead` months before."""
    rows = {}
    for month in series.index:
        known = series.loc[: month - ahead].dropna()
        same = series.loc[: month - 12]
        same = same[same.index.month == month.month].dropna()
        if len(same) < 5 or (month - 12) not in same.index or known.empty:
            continue
        # How unusual the latest known month was, against its own usual value.
        latest = known.index[-1]
        usual = known[(known.index.month == latest.month)].iloc[:-1].tail(10)
        unusual = known.iloc[-1] - usual.mean() if len(usual) else 0.0
        normal = same.tail(10).mean()
        rows[month] = {
            "same month last year": same.iloc[-1],
            "usual for the month, 5 years": same.tail(5).mean(),
            "usual for the month, 10 years": normal,
            "usual plus half the latest surprise": normal + unusual / 2,
        }
    return pd.DataFrame(rows).T


def main() -> None:
    series = monthly()
    print(
        f"{series.notna().sum()} months, {series.index.min()} to {series.index.max()}"
    )
    base = "same month last year"
    for ahead in (1, 12):
        table = estimates(series, ahead)
        miss = table.sub(series.reindex(table.index), axis=0).dropna()
        chosen_on = miss[miss.index.year.isin(CHOOSE)]
        tested_on = miss[miss.index.year.isin(TEST)]
        print(f"\n{ahead} month(s) ahead. Average miss in degrees C")
        print(f"{'method':38s}{'2012-2018':>10s}{'2019 on':>9s}")
        for name in miss:
            a, b = chosen_on[name].abs().mean(), tested_on[name].abs().mean()
            print(f"{name:38s}{a:10.2f}{b:9.2f}")
        best = chosen_on.abs().mean().idxmin()
        low, high = np.quantile(chosen_on[best], [0.1, 0.9])
        closer = (tested_on[best].abs() < tested_on[base].abs()).mean()
        print(
            f"Chosen: {best}. Closer than last year in {closer:.0%} "
            f"of {len(tested_on)} months. 80% range {low:+.2f} to {high:+.2f}; "
            f"{tested_on[best].between(low, high).mean():.0%} of later misses inside"
        )


if __name__ == "__main__":
    main()
