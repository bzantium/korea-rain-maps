"""Shared settings for every puller: the Korea box, the study window, cache paths.

Hours are KST hours *ending* at :00, as KMA and WAMIS report them: hour H covers (H-1:00, H:00] KST.
UTC = KST - 9 h. Every product is reduced to these hours before any comparison.
"""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
DATA = ROOT / "data"          # derived arrays (gitignored: data/raw; small derived files tracked)

# Korea box on the 0.1 deg grid, cell centres, inclusive. Same box as the landslide repo.
LAT0, LAT1 = 33.0, 38.7
LON0, LON1 = 125.5, 129.8
GRID_LAT = np.round(np.arange(LAT0, LAT1 + 1e-9, 0.1), 2)   # south to north
GRID_LON = np.round(np.arange(LON0, LON1 + 1e-9, 0.1), 2)

YEARS = [2021, 2022, 2023, 2024, 2025]
MONTHS = [6, 7, 8, 9]


def kst_hours(years=YEARS):
    """Every JJAS KST hour-end in the window, as naive KST timestamps (hour ending)."""
    out = []
    for y in years:
        out.append(pd.date_range(f"{y}-06-01 01:00", f"{y}-10-01 00:00", freq="h"))
    return pd.DatetimeIndex(np.concatenate([o.values for o in out]))


def jjas_days(years=YEARS):
    return [d for y in years for d in pd.date_range(f"{y}-06-01", f"{y}-09-30", freq="D")]
