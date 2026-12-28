"""Read Arabian Sea profiles from the GDAC's own files, for when ERDDAP is down.

The GDAC lists every profile in one index file. We keep the lines inside our box and
month, fetch those profile files, and return the same columns argopy's "standard" mode
gives: adjusted values for data mode A or D, raw values for R. ingest_argo then applies
its usual quality flags, so both routes follow the same two rules of docs/02.
"""

import gzip
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

GDAC = "https://data-argo.ifremer.fr"
INDEX = "ar_index_global_prof.txt.gz"
MEASURED = ("PRES", "TEMP", "PSAL")
INDEX_HOURS = 24  # an older copy of the index is fetched again


def download(url: str, path: Path, attempts: int = 3) -> None:
    """Fetch one file. It is written aside first, so a broken download leaves none."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=120) as reply:
                part.write_bytes(reply.read())
            part.replace(path)
            return
        except OSError as error:
            if attempt == attempts:
                raise RuntimeError(f"Could not download {url}") from error


def read_index(path: Path, box: tuple, first: str, last: str) -> list[str]:
    """File paths of the profiles inside the box, from first up to but not on last.

    box is (west, east, south, north). Dates are "YYYYMMDD".
    """
    west, east, south, north = box
    found = []
    with gzip.open(path, "rt") as lines:
        for line in lines:
            if line.startswith(("#", "file,")):
                continue
            name, date, lat, lon, *_ = line.split(",")
            if not (first <= date[:8] < last and lat and lon):
                continue
            if south <= float(lat) <= north and west <= float(lon) <= east:
                found.append(name)
    return found


def _text(value: object) -> str:
    return value.decode().strip() if isinstance(value, bytes) else str(value).strip()


def _flags(values: np.ndarray) -> list[int]:
    """QC flags arrive as characters; a blank one counts as not checked (0)."""
    return [int(t) if t.isdigit() else 0 for t in map(_text, values)]


def read_profile(path: Path, max_pres: float) -> pd.DataFrame:
    """One row per reading of a file's first (main) profile."""
    with xr.open_dataset(path, engine="netcdf4") as data:
        one = data.isel(N_PROF=0)
        mode = _text(one["DATA_MODE"].values.item())
        suffix = "_ADJUSTED" if mode in ("A", "D") else ""
        columns = {}
        for name in MEASURED:
            if name + suffix not in one:  # a float without this sensor
                columns[name] = np.full(one.sizes["N_LEVELS"], np.nan)
                columns[f"{name}_QC"] = [0] * one.sizes["N_LEVELS"]
                continue
            columns[name] = one[name + suffix].values.astype(float)
            columns[f"{name}_QC"] = _flags(one[f"{name}{suffix}_QC"].values)
        table = pd.DataFrame(columns).assign(
            PLATFORM_NUMBER=int(_text(one["PLATFORM_NUMBER"].values.item())),
            CYCLE_NUMBER=int(one["CYCLE_NUMBER"].values.item()),
            DIRECTION=_text(one["DIRECTION"].values.item()),
            DATA_MODE=mode,
            TIME=pd.Timestamp(one["JULD"].values.item()),
            LATITUDE=float(one["LATITUDE"].values),
            LONGITUDE=float(one["LONGITUDE"].values),
            POSITION_QC=_flags(np.array([one["POSITION_QC"].values.item()]))[0],
            TIME_QC=_flags(np.array([one["JULD_QC"].values.item()]))[0],
        )
    return table[table["PRES"] <= max_pres]


def fetch(
    folder: Path, box: tuple, first: str, last: str, max_pres: float
) -> pd.DataFrame:
    """Every reading from first up to but not on last ("YYYY-MM-DD")."""
    index = folder / INDEX
    if not index.exists() or time.time() - index.stat().st_mtime > INDEX_HOURS * 3600:
        download(f"{GDAC}/{INDEX}", index)
    names = read_index(index, box, first.replace("-", ""), last.replace("-", ""))

    def one(name: str) -> pd.DataFrame:
        path = folder / name
        if not path.exists():
            download(f"{GDAC}/dac/{name}", path)
        return read_profile(path, max_pres)

    with ThreadPoolExecutor(8) as pool:
        tables = list(pool.map(one, names))
    return pd.concat(tables, ignore_index=True) if tables else pd.DataFrame()
