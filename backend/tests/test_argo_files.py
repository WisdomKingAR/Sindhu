import gzip

import numpy as np
import pandas as pd
import xarray as xr

from ingest.argo_files import read_index, read_profile


def test_index_keeps_only_the_box_and_the_dates(tmp_path) -> None:
    path = tmp_path / "index.txt.gz"
    with gzip.open(path, "wt") as lines:
        lines.write("# a comment\nfile,date,latitude,longitude,ocean\n")
        lines.write("in.nc,20261205000000,15.0,65.0,I\n")
        lines.write("north.nc,20261205000000,30.0,65.0,I\n")
        lines.write("late.nc,20270101000000,15.0,65.0,I\n")
        lines.write("nowhere.nc,20261205000000,,,I\n")
    assert read_index(path, (60, 77, 6, 24), "20261201", "20270101") == ["in.nc"]


def test_an_adjusted_profile_uses_the_adjusted_values(tmp_path) -> None:
    def one(value):
        return (("N_PROF",), np.array([value]))

    def levels(values):
        return (("N_PROF", "N_LEVELS"), np.array([values]))

    data = {
        "DATA_MODE": one(b"D"),
        "PLATFORM_NUMBER": one(b"2902203 "),
        "CYCLE_NUMBER": one(7),
        "DIRECTION": one(b"A"),
        "JULD": one(np.datetime64("2026-12-05T06:00", "ns")),
        "JULD_QC": one(b"1"),
        "LATITUDE": one(15.0),
        "LONGITUDE": one(65.0),
        "POSITION_QC": one(b"1"),
    }
    for name, raw in (("PRES", [5.0, 600.0]), ("TEMP", [20.0, 9.0])):
        data[name] = levels(raw)
        data[f"{name}_ADJUSTED"] = levels([v + 1 for v in raw])
        data[f"{name}_QC"] = levels([b"4", b"4"])
        data[f"{name}_ADJUSTED_QC"] = levels([b"1", b"1"])
    path = tmp_path / "p.nc"
    xr.Dataset(data).to_netcdf(path, engine="netcdf4")

    table = read_profile(path, 500)

    assert table[["PRES", "TEMP", "TEMP_QC"]].values.tolist() == [[6.0, 21.0, 1]]
    assert table["PSAL"].isna().all()  # no salinity sensor in this file
    assert table["TIME"].iloc[0] == pd.Timestamp("2026-12-05 06:00")
