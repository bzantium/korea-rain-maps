"""KMA ASOS + AWS hourly rain at stations, from the API Hub `awsh.php var=RN` day files.

`awsh` returns every AWS station (the ASOS sites included) for one KST hour-end. The value used
is RN_HR1, the clock-hour total for the hour ending at TM, which is the convention of every other
source here. QC rule (plan.md, "Stations", P1-5), fixed before any scoring:

  1. missing: RN_HR1 < 0 (KMA writes -99.0);
  2. completeness: RN_60M_QCM >= 55, i.e. at most 5 of the 60 one-minute steps missing;
  3. consistency: RN_HR1 <= RN_60M_MAX + 0.5 (the clock hour is one of the 60-min windows whose
     maximum is RN_60M_MAX);
  4. bounds: RN_HR1 <= 150 mm (Korean 1-h record 145 mm);
  5. isolated spikes: an hour >= 30 mm where no other station within 25 km has >= 3 mm in that
     hour or the hours either side is set missing (counted, reported);
  6. resolution: a station whose positive values are almost all multiples of 0.5 mm (tipping
     bucket) is flagged `coarse` and left out of the 0.1 mm/h threshold, like WAMIS's
     whole-millimetre gauges.
Station coordinates: the yearly `stn_inf inf=AWS` lists (tm = 1 August); a station that moved
more than 0.05 deg between years is dropped (counted).
"""
from __future__ import annotations

import gzip
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pull"))
from common import CACHE, LAT0, LAT1, LON0, LON1, YEARS  # noqa: E402

KMA = CACHE / "kma"
NPY = KMA / "awsh_npy"


def stations():
    rows = {}
    moved = set()
    asos = set()
    for y in YEARS:
        f = KMA / "stn" / f"AWS_{y}.txt.gz"
        if not f.exists():
            continue
        for ln in gzip.open(f, "rt"):
            if ln.startswith("#") or not ln.strip():
                continue
            p = ln.split()
            stn, lon, lat = int(p[0]), float(p[1]), float(p[2])
            name, basin = p[8], p[-2] if p[-2].isdigit() else ""
            if stn in rows and (abs(rows[stn]["lat_dd"] - lat) > 0.05 or abs(rows[stn]["lon_dd"] - lon) > 0.05):
                moved.add(stn)
            rows[stn] = {"code": stn, "lat_dd": lat, "lon_dd": lon, "obsnm": name, "ht": float(p[4])}
        g = KMA / "stn" / f"SFC_{y}.txt.gz"
        if g.exists():
            asos |= {int(ln.split()[0]) for ln in gzip.open(g, "rt") if ln.strip() and not ln.startswith("#")}
    df = pd.DataFrame(rows.values())
    df["moved"] = df.code.isin(moved)
    df["mngorg"] = np.where(df.code.isin(asos), "KMA ASOS", "KMA AWS")
    # the area every product's Korea tile covers: IMERG cells 33.05-38.75 N, 125.55-129.75 E
    inbox = (df.lat_dd >= LAT0) & (df.lat_dd < LAT1 + 0.05) & (df.lon_dd >= LON0) & (df.lon_dd < LON1)
    return df[inbox & ~df.moved].sort_values("code").reset_index(drop=True), len(moved)


def _day(day):
    """(24, n) arrays for one KST day from its awsh file: stn ids, RN_HR1, QC'd value."""
    out = NPY / f"{day:%Y%m%d}.npz"
    if out.exists():
        z = np.load(out)
        return z["stn"], z["rn"], z["ok"]
    src = KMA / "awsh" / f"{day:%Y%m%d}.txt.gz"
    if not src.exists():
        return None
    recs = []
    for ln in gzip.open(src, "rt"):
        if ln.startswith("#") or not ln.strip():
            continue
        p = ln.split()
        # TM STN RE_SUM RE_QCM RN_DAY RN_DAY_MI RN_HR1 RN_HR1_MI RN_60M_MAX MI QCM RN_15M_MAX MI QCM
        recs.append((p[0], int(p[1]), float(p[6]), float(p[8]), int(p[10])))
    d = pd.DataFrame(recs, columns=["tm", "stn", "rn", "max60", "qcm"])
    t0 = pd.Timestamp(day)
    d["h"] = ((pd.to_datetime(d.tm, format="%Y%m%d%H%M") - t0) / pd.Timedelta(hours=1)).astype(int) - 1
    d = d[(d.h >= 0) & (d.h < 24)].drop_duplicates(["h", "stn"])
    stn = np.sort(d.stn.unique())
    col = np.searchsorted(stn, d.stn.values)
    rn = np.full((24, stn.size), np.nan, np.float32)
    ok = np.zeros((24, stn.size), np.int8)     # 0 missing, 1 ok, 2 incomplete, 3 inconsistent, 4 bound
    v = d.rn.values
    code = np.where(v < 0, 0, np.where(d.qcm.values < 55, 2,
                    np.where(v > d.max60.values + 0.5, 3, np.where(v > 150, 4, 1))))
    rn[d.h.values, col] = np.where(v < 0, np.nan, v)
    ok[d.h.values, col] = code
    NPY.mkdir(parents=True, exist_ok=True)
    np.savez(out, stn=stn, rn=rn, ok=ok)
    return stn, rn, ok


def matrix(hours, meta):
    """hours x stations (meta.code order), QC rules 1-4 applied; plus QC counts."""
    codes = meta.code.values
    m = np.full((len(hours), codes.size), np.nan, np.float32)
    counts = np.zeros(5, np.int64)
    hpos = pd.Series(np.arange(len(hours)), index=hours)
    days = sorted({(h - pd.Timedelta(minutes=1)).normalize() for h in hours})
    for day in days:
        r = _day(day)
        if r is None:
            continue
        stn, rn, ok = r
        j = np.searchsorted(stn, codes)
        j = np.clip(j, 0, stn.size - 1)
        has = stn[j] == codes
        idx = [day + pd.Timedelta(hours=k + 1) for k in range(24)]
        pos = hpos.reindex(idx).values
        for k in range(24):
            if np.isnan(pos[k]):
                continue
            o = ok[k, j] * has
            counts += np.bincount(o, minlength=5)
            m[int(pos[k]), has & (o == 1)] = rn[k, j][has & (o == 1)]
    return m, counts


def spike_filter(m, meta, radius_km=25.0, big=30.0, small=3.0):
    """QC rule 5. Returns the number of hours set missing."""
    lat, lon = np.radians(meta.lat_dd.values), np.radians(meta.lon_dd.values)
    x = 6371 * lon * np.cos(np.radians(36.5))
    y = 6371 * lat
    d = np.hypot(x[:, None] - x[None], y[:, None] - y[None])
    near = [np.where((d[i] < radius_km) & (d[i] > 0))[0] for i in range(len(x))]
    n = 0
    for t, i in zip(*np.where(m >= big)):
        nb = near[i]
        if nb.size == 0:
            continue
        w = m[max(0, t - 1):t + 2][:, nb]
        if not np.any(w >= small):
            m[t, i] = np.nan
            n += 1
    return n


def gauges(hours):
    meta, n_moved = stations()
    m, counts = matrix(hours, meta)
    n_spike = spike_filter(m, meta)
    pos = np.where(m > 0, m, np.nan)
    with np.errstate(invalid="ignore"):
        frac_off_half = np.nanmean(np.abs(pos * 2 - np.round(pos * 2)) > 1e-6, axis=0)
    meta["coarse"] = ~(frac_off_half >= 0.02)          # NaN (never rained) counts as coarse
    meta["whole_mm"] = meta["coarse"]
    meta["avail"] = np.isfinite(m).mean(0)
    meta.attrs["qc"] = {"missing": int(counts[0]), "ok": int(counts[1]), "incomplete": int(counts[2]),
                        "inconsistent": int(counts[3]), "over_bound": int(counts[4]),
                        "isolated_spikes": int(n_spike), "stations_moved": int(n_moved)}
    return meta, m
