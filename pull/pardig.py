"""PARDIG (NRT 2016-2025, or LR 1999-2023) hourly KST totals over the Korea box, JJAS.

Reads the rechunked timeseries store tile by tile (5 x 5 cells, the whole record per chunk), so
the box is about 108 tile reads and nothing global is ever downloaded. Anonymous, CC BY 4.0.

Hour H (KST, hour ending) = mean of the four instantaneous rates valid at H-45, H-30, H-15 and
H+0 min, times 1 h. `precipitation` is m/h; x1000 = mm/h. Latitude runs south-up (-90..90).
Output: .cache/pardig/<variant>_hourly.npy, shape (hours, 58 lat S->N, 44 lon W->E), float32,
plus <variant>_hours.npy (KST hour-end timestamps).

Usage: python pull/pardig.py --variant nrt|lr
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, GRID_LAT, GRID_LON, kst_hours  # noqa: E402

STORES = {"nrt": ("gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr",
                  [2021, 2022, 2023, 2024, 2025]),
          "lr": ("gs://pardig_1/LR/zarr_rechunked_as_timeseries/1999_to_2023/predictions.zarr",
                 [2021, 2022, 2023])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="nrt", choices=sorted(STORES))
    a = ap.parse_args()
    url, years = STORES[a.variant]
    out = CACHE / "pardig"
    out.mkdir(parents=True, exist_ok=True)
    ds = xr.open_zarr(url, storage_options={"token": "anon"}, consolidated=True)
    t = ds.time.values
    hours = kst_hours(years)
    ends_utc = (hours - pd.Timedelta(hours=9)).values
    idx = np.stack([np.searchsorted(t, ends_utc - np.timedelta64(m, "m")) for m in (45, 30, 15, 0)], 1)
    ok = np.take(t, np.clip(idx, 0, t.size - 1)) == np.stack(
        [ends_utc - np.timedelta64(m, "m") for m in (45, 30, 15, 0)], 1)
    print(f"{a.variant}: {hours.size} hours, stamps present {ok.mean():.6f}", flush=True)
    lat = np.round(ds.latitude.values, 2)
    lon = np.round(ds.longitude.values, 2)
    li = np.searchsorted(lat, GRID_LAT[0]); lj = np.searchsorted(lon, GRID_LON[0])
    assert lat[li] == GRID_LAT[0] and lon[lj] == GRID_LON[0]
    res = np.full((hours.size, GRID_LAT.size, GRID_LON.size), np.nan, dtype=np.float32)
    v = ds.precipitation
    t0 = time.time()
    n = 0
    for a0 in range(0, GRID_LAT.size, 5):
        for b0 in range(0, GRID_LON.size, 5):
            a1, b1 = min(a0 + 5, GRID_LAT.size), min(b0 + 5, GRID_LON.size)
            blk = v.isel(latitude=slice(li + a0, li + a1), longitude=slice(lj + b0, lj + b1)).values
            mmh = blk[idx] * 1000.0                      # (hours, 4, la, lo)
            mmh[~ok] = np.nan
            res[:, a0:a1, b0:b1] = mmh.mean(axis=1)
            n += 1
            if n % 12 == 0:
                print(f"tile {n} {time.time() - t0:.0f} s", flush=True)
            del blk, mmh
    np.save(out / f"{a.variant}_hourly.npy", res)
    np.save(out / f"{a.variant}_hours.npy", hours.values)
    print(f"done {time.time() - t0:.0f} s, max {np.nanmax(res):.1f} mm/h, nan {np.isnan(res).mean():.5f}")


if __name__ == "__main__":
    main()
