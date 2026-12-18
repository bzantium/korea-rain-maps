"""Loaders that put every source on the same footing: KST hour-ending totals (mm) at points.

Hour H (KST) covers (H-1:00, H:00]. UTC = KST - 9 h.
  gauges  WAMIS `rf_hrdata` hour HH of day D = the hour ending D HH:00 KST (HH runs 01..24)
  PARDIG  mean of the four instantaneous rates at H-45, -30, -15, +0 min (pull/pardig.py)
  IMERG   mean of the two half-hour rates starting at H-60 and H-30 min (UTC)
  ERA5    tp at the hour-end H (UTC), which is the total over the hour ending there
Each product is read in the grid cell that contains the point (its own grid); `nbhd=1` takes
the maximum over the 3 x 3 cells around it instead.
Arrays are memory-mapped or read one day at a time; nothing loads a whole product at once.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pull"))
from common import CACHE, GRID_LAT, GRID_LON, kst_hours  # noqa: E402

WAMIS = CACHE / "wamis"


def dms(s):
    p = [float(x) for x in str(s).strip().split("-")]
    return p[0] + p[1] / 60 + (p[2] if len(p) > 2 else 0) / 3600


def station_info(kind):
    rows = []
    for f in sorted((WAMIS / "info" / kind).glob("*.json")):
        d = json.loads(f.read_text())
        if not d.get("list"):
            continue
        r = d["list"][0]
        try:
            lat, lon = dms(r["lat"]), dms(r["lon"])
        except Exception:  # noqa: BLE001
            continue
        r = {**r, "code": f.stem, "lat_dd": lat, "lon_dd": lon}
        rows.append(r)
    return pd.DataFrame(rows)


def series(kind, code, field, hours):
    """Hourly values for one station on the given KST hour-ends (NaN where missing)."""
    out = pd.Series(np.nan, index=hours, dtype="float64")
    d = WAMIS / "hourly" / kind / code
    if not d.exists():
        return out
    vals = {}
    for f in sorted(d.glob("*.json")):
        for r in json.loads(f.read_text()).get("list", []):
            v = str(r.get(field, "")).strip()
            if v in ("", "-"):
                continue
            ymdh = r["ymdh"]
            t = pd.Timestamp(ymdh[:8]) + pd.Timedelta(hours=int(ymdh[8:10]))
            try:
                vals[t] = float(v)
            except ValueError:
                pass
    if vals:
        s = pd.Series(vals)
        s = s[~s.index.duplicated()]
        out.loc[out.index.intersection(s.index)] = s.reindex(out.index.intersection(s.index))
    return out


def gauges(hours, min_frac=0.0, source=None):
    """(meta, matrix hours x stations), mm per hour. Source from GAUGES env: `kma` (ASOS + AWS
    nationwide, analysis/kma.py, the main truth set) or `wamis` (Han-basin gauges, keyless)."""
    source = source or os.environ.get("GAUGES", "kma")
    if source == "kma":
        import kma_gauges  # noqa: PLC0415
        meta, m = kma_gauges.gauges(hours)
        keep = np.isfinite(m).mean(0) > min_frac
        out = meta[keep].reset_index(drop=True)
        out.attrs = meta.attrs
        return out, m[:, keep]
    return wamis_gauges(hours, min_frac)


def wamis_gauges(hours, min_frac=0.0):
    """(meta, matrix hours x stations) of Han-basin rain gauges, mm per hour."""
    meta = station_info("rf")
    if meta.empty:
        return pd.DataFrame(columns=["code", "lat_dd", "lon_dd", "whole_mm", "avail"]), \
            np.zeros((len(hours), 0), np.float32)
    cols, keep = [], []
    for i, r in meta.iterrows():
        s = series("rf", r["code"], "rf", hours)
        if s.notna().mean() <= min_frac:
            continue
        cols.append(s.values.astype(np.float32))
        keep.append(i)
    meta = meta.loc[keep].reset_index(drop=True)
    m = np.stack(cols, 1) if cols else np.zeros((len(hours), 0), np.float32)
    # Physical bounds: no negative rain, nothing above the Korean 1-h record (145 mm) by a margin.
    m[(m < 0) | (m > 200)] = np.nan
    pos = np.where(m > 0, m, np.nan)
    frac = np.nanmean(np.abs(pos - np.round(pos)) > 1e-6, axis=0)
    meta["whole_mm"] = frac < 0.02          # gauges that only ever report whole millimetres
    meta["avail"] = np.isfinite(m).mean(0)
    return meta, m


# ---------------------------------------------------------------- products at points
def _cell(lat, lon, lat0, lon0, step, n_lat, n_lon, north_down=False):
    if north_down:
        i = np.rint((lat0 - lat) / step).astype(int)
    else:
        i = np.rint((lat - lat0) / step).astype(int)
    j = np.rint((lon - lon0) / step).astype(int)
    assert (i >= 0).all() and (i < n_lat).all() and (j >= 0).all() and (j < n_lon).all()
    return i, j


def _take(field, i, j, nbhd):
    """field (..., lat, lon) -> (..., points), cell value or 3x3 max."""
    if nbhd == 0:
        return field[..., i, j]
    out = None
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ii = np.clip(i + di, 0, field.shape[-2] - 1)
            jj = np.clip(j + dj, 0, field.shape[-1] - 1)
            v = field[..., ii, jj]
            out = v if out is None else np.fmax(out, v)
    return out


def pardig_at(lat, lon, hours, variant="nrt", nbhd=0):
    arr = np.load(CACHE / "pardig" / f"{variant}_hourly.npy", mmap_mode="r")
    hh = pd.DatetimeIndex(np.load(CACHE / "pardig" / f"{variant}_hours.npy"))
    i, j = _cell(np.asarray(lat), np.asarray(lon), GRID_LAT[0], GRID_LON[0], 0.1,
                 GRID_LAT.size, GRID_LON.size)
    pos = hh.get_indexer(hours)
    out = np.full((len(hours), len(i)), np.nan, np.float32)
    ok = pos >= 0
    # read in blocks of 2,000 hours to keep memory small
    idx = np.where(ok)[0]
    for k in range(0, idx.size, 2000):
        b = idx[k:k + 2000]
        out[b] = _take(np.asarray(arr[pos[b]]), i, j, nbhd)
    return out


def _utc_days(hours):
    return sorted({(h - pd.Timedelta(hours=9, minutes=1)).normalize() for h in hours})


def imerg_at(lat, lon, hours, product, nbhd=0):
    # IMERG cell centres are at x.x5: 33.05..38.75 and 125.55..129.75
    i, j = _cell(np.asarray(lat), np.asarray(lon), 33.05, 125.55, 0.1, 58, 43)
    out = np.full((len(hours), len(i)), np.nan, np.float32)
    hpos = {h: k for k, h in enumerate(hours)}
    d = CACHE / "imerg" / product
    for day in _utc_days(hours):
        f = d / f"{day:%Y%m%d}.npy"
        if not f.exists():
            continue
        a = np.load(f)                       # (48 half-hours starting at 00:00 UTC, lat, lon)
        v = _take(a, i, j, nbhd)             # per half-hour, per point
        for k in range(24):                  # UTC hour-end k+1 = half-hours 2k and 2k+1
            t_kst = day + pd.Timedelta(hours=k + 1 + 9)
            if t_kst in hpos:
                out[hpos[t_kst]] = 0.5 * (v[2 * k] + v[2 * k + 1])   # NaN if either is missing
    return out


def era5_at(lat, lon, hours, nbhd=0):
    i, j = _cell(np.asarray(lat), np.asarray(lon), 38.75, 125.5, 0.25, 24, 18, north_down=True)
    out = np.full((len(hours), len(i)), np.nan, np.float32)
    hpos = {h: k for k, h in enumerate(hours)}
    for day in _utc_days(hours) + [max(_utc_days(hours)) + pd.Timedelta(days=1)]:
        f = CACHE / "era5" / f"{day:%Y%m%d}.npy"
        if not f.exists():
            continue
        a = np.load(f)                       # (24 UTC hour-ends 00..23, lat N->S, lon)
        v = _take(a, i, j, nbhd)
        for k in range(24):
            t_kst = day + pd.Timedelta(hours=k + 9)
            if t_kst in hpos:
                out[hpos[t_kst]] = v[k]
    return out


PRODUCTS = ["pardig_nrt", "imerg_early", "imerg_final", "era5"]


def product_at(name, lat, lon, hours, nbhd=0):
    if name == "pardig_nrt":
        return pardig_at(lat, lon, hours, "nrt", nbhd)
    if name == "pardig_lr":
        return pardig_at(lat, lon, hours, "lr", nbhd)
    if name == "imerg_early":
        return imerg_at(lat, lon, hours, "early", nbhd)
    if name == "imerg_final":
        return imerg_at(lat, lon, hours, "final", nbhd)
    if name == "era5":
        return era5_at(lat, lon, hours, nbhd)
    raise KeyError(name)
