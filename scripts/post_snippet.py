"""The post's code block, verbatim: ten years of 15-minute PARDIG rain at one Seoul cell.

Run: uv run python scripts/post_snippet.py | tee results/probe/post_snippet.txt
"""
import time
import xarray as xr  # also needs gcsfs and zarr: pip install xarray gcsfs zarr

t0 = time.time()
ds = xr.open_zarr(
    "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr",
    storage_options={"token": "anon"},
)
# the cell that holds KMA's headquarters gauge in Dongjak, Seoul
cell = ds.precipitation.sel(latitude=37.4933, longitude=126.9175, method="nearest")
rate = cell * 1000                                    # m/h -> mm/h
s = rate.to_series()                                  # 15-min rates, UTC, 2016-2025
s.index = s.index.tz_localize("UTC").tz_convert("Asia/Seoul")
# a KMA hour ending at 21:00 KST holds the frames at 20:15, 20:30, 20:45 and 21:00
hourly = s.resample("h", closed="right", label="right").mean()
print(f"{len(s):,} frames in {time.time() - t0:.1f} s")
print(hourly["2022-08-08 18:00":"2022-08-08 23:00"].round(1))
