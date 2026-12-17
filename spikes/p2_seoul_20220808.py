"""P2: what PARDIG NRT and LR show over Seoul on 2022-08-08 (the Gangnam flood day).

Hourly means (mm/h) for 2022-08-08 00 UTC .. 08-09 00 UTC, cells 37.4-37.7 N, 126.8-127.1 E.
Writes results/probe/p2_seoul_20220808.json.
"""
import json
import numpy as np, xarray as xr
STORES = {
    "nrt": "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr",
    "lr": "gs://pardig_1/LR/zarr_rechunked_as_timeseries/1999_to_2023/predictions.zarr",
}
rep = {}
for k, url in STORES.items():
    ds = xr.open_zarr(url, storage_options={"token": "anon"}, consolidated=True)
    v = ds.precipitation.sel(latitude=slice(37.35, 37.75), longitude=slice(126.75, 127.15),
                             time=slice("2022-08-08T00:00", "2022-08-08T23:45")).load() * 1000
    h = v.resample(time="1h", label="right", closed="right").mean() if False else v.coarsen(time=4).mean()
    mx = h.max(("latitude", "longitude"))
    cell = h.max("time")
    i = np.unravel_index(int(np.nanargmax(cell.values)), cell.shape)
    rep[k] = {"n_cells": int(cell.size), "steps": int(v.sizes["time"]),
              "box_max_hourly_mmh_by_utc_hour": [round(float(x), 1) for x in mx.values],
              "box_max_hourly_mmh": round(float(cell.values.max()), 1),
              "at_cell": [round(float(cell.latitude[i[0]]), 2), round(float(cell.longitude[i[1]]), 2)],
              "max_15min_mmh": round(float(v.max()), 1),
              "day_total_mm_box_max": round(float((v.sum("time") * 0.25).max()), 1)}
    print(k, rep[k])
json.dump(rep, open("results/probe/p2_seoul_20220808.json", "w"), indent=1)
