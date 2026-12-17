"""ERA5 hourly total precipitation over the Korea box, by HTTP byte range on Google's ARCO bucket.

  gs://gcp-public-data-arco-era5/raw/date-variable-single_level/YYYY/MM/DD/total_precipitation/surface.nc
  tp[time=24][latitude=721][longitude=1440] (sometimes with an expver axis), int16 packed, netCDF-3.

Adapted from the owner's landslide repo (korea-landslide-hazard/rain/extract_era5.py), whose
lessons are kept: every file's own header gives tp's byte offset, packing and shape (they vary),
and the byte-range path is checked against a real netCDF reader on one day per year.

tp at UTC time t is the total over the hour ENDING at t. Cached per UTC day as
.cache/era5/YYYYMMDD.npy, shape (24 UTC hour-ends 00..23, 24 lat N->S 38.75..33.0, 18 lon
125.5..129.75), mm. Run through ~/.local/bin/heavy (the yearly check streams a 50 MB file).

Usage: python pull/era5.py [--years 2021,...] [--threads 16]
"""
import argparse
import concurrent.futures as cf
import io
import os
import sys
import threading
import time

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, YEARS  # noqa: E402
from nc3 import parse_header  # noqa: E402

HTTP = "https://storage.googleapis.com/gcp-public-data-arco-era5"
RAW = "raw/date-variable-single_level/{t:%Y/%m/%d}/total_precipitation/surface.nc"
NLAT, NLON = 721, 1440
LAT_I0, LAT_I1 = 205, 229     # 38.75 .. 33.00 (exclusive end)
LON_I0, LON_I1 = 502, 520     # 125.50 .. 129.75
OUT = CACHE / "era5"
_local = threading.local()


def get(url, start=None, end=None, retries=5):
    hdr = {"Range": f"bytes={start}-{end}"} if start is not None else {}
    for i in range(retries):
        try:
            s = getattr(_local, "s", None) or requests.Session()
            _local.s = s
            r = s.get(url, headers=hdr, timeout=120)
            if r.status_code in (200, 206):
                return r.content
        except Exception:  # noqa: BLE001
            _local.s = None
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"failed {url.rsplit('/', 5)[-5:-2]} {start}")


def url_for(day):
    return f"{HTTP}/" + RAW.format(t=pd.Timestamp(day))


def tp_header(url):
    h = parse_header(get(url, 0, 32767))["tp"]
    at = h["attrs"]
    fill = at.get("_FillValue", at.get("missing_value"))
    return {"shape": h["shape"], "begin": h["begin"], "dims": h["dims"],
            "sf": float(np.asarray(at["scale_factor"]).item()),
            "ao": float(np.asarray(at["add_offset"]).item()),
            "fill": int(np.asarray(fill).item()) if fill is not None else None}


def day_band(day):
    u = url_for(day)
    hdr = tp_header(u)
    nrow, row = LAT_I1 - LAT_I0, NLON * 2
    nexp = hdr["shape"][hdr["dims"].index("expver")] if "expver" in hdr["dims"] else 1
    frame = nexp * NLAT * NLON * 2
    out = np.empty((24, nrow, LON_I1 - LON_I0), dtype=np.float32)

    def band(start):
        b = np.frombuffer(get(u, start, start + nrow * row - 1), dtype=">i2").reshape(nrow, NLON)
        v = b[:, LON_I0:LON_I1].astype(np.float64)
        if hdr["fill"] is not None:
            v = np.where(b[:, LON_I0:LON_I1] == hdr["fill"], np.nan, v)
        return v * hdr["sf"] + hdr["ao"]

    for h in range(24):
        base = hdr["begin"] + h * frame
        v = band(base + LAT_I0 * row)
        for e in range(1, nexp):          # ERA5 / ERA5T side by side: take whichever is present
            v = np.where(np.isnan(v), band(base + e * NLAT * NLON * 2 + LAT_I0 * row), v)
        out[h] = np.maximum(np.nan_to_num(v, nan=0.0), 0.0) * 1000.0
    return out


def verify(day):
    """The byte-range path must reproduce a real netCDF reader on this day."""
    from scipy.io import netcdf_file
    raw = get(url_for(day))
    f = netcdf_file(io.BytesIO(raw), mmap=False, maskandscale=True)
    full = np.ma.filled(np.ma.asarray(f.variables["tp"][:]).astype(np.float64), np.nan)
    f.close()
    ref = full[..., LAT_I0:LAT_I1, LON_I0:LON_I1]
    del full, raw
    if ref.ndim == 4:
        ref = np.where(np.isfinite(ref[:, 0]), ref[:, 0], ref[:, 1])
    ref = np.maximum(np.nan_to_num(ref, nan=0.0), 0.0) * 1000.0
    d = float(np.abs(ref - day_band(day)).max())
    assert d < 1e-3, f"{day}: byte-range path off by {d} mm"
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default=",".join(map(str, YEARS)))
    ap.add_argument("--threads", type=int, default=16)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    years = [int(y) for y in a.years.split(",")]
    for y in years:
        vf = OUT / f"verified_{y}.txt"
        if not vf.exists():
            d = verify(pd.Timestamp(f"{y}-07-15"))
            vf.write_text(f"{y}-07-15 max abs diff {d:.2e} mm\n")
            print(f"{y}: byte-range verified ({d:.1e} mm)", flush=True)
    days = [d for y in years for d in pd.date_range(f"{y}-05-31", f"{y}-09-30", freq="D")]
    todo = [d for d in days if not (OUT / f"{d:%Y%m%d}.npy").exists()]
    print(f"{len(todo)} of {len(days)} days to pull", flush=True)
    t0 = time.time()

    def one(d):
        arr = day_band(d)
        tmp = OUT / f".{d:%Y%m%d}.npy"
        np.save(tmp, arr)
        os.replace(tmp, OUT / f"{d:%Y%m%d}.npy")

    with cf.ThreadPoolExecutor(a.threads) as ex:
        for i, _ in enumerate(ex.map(one, todo)):
            if i % 50 == 0:
                print(f"{i + 1}/{len(todo)} {time.time() - t0:.0f} s", flush=True)
    print(f"done {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
