"""E3: which map sees a river rise coming, once its publishing delay is counted?

Events: hours where a station's stage first reaches its 관심 level after 24 h below it (JJAS 2022
and 2024-2025, round 1). For each source, basin-mean rain over the HydroBASINS catchment
(analysis/basins.py); the trigger is the first hour in the 24 h before the crossing when the 3-h
basin total reaches X (pre-registered X = 10, 20, 30 mm). Lead = crossing hour - trigger hour,
and, for the live sources, lead after delay = lead - publishing delay (gauges 0.25 h; PARDIG NRT
and IMERG Early: the median of E4's samples, with the docs' range). Rise onset = the hour after
the lowest stage in the 24 h before the crossing. False alarms: trigger episodes (24 h apart)
with no crossing in the next 24 h.
"""
import glob
import json
import os

import numpy as np
import pandas as pd

import harness
from common_bench import ROOT, data, kst_hours
import basins

XS = [10, 20, 30]
DELAY = {"gauges": (0.25, 0.1, 0.5), "pardig_nrt": None, "imerg_early": None}
DOC_RANGE = {"pardig_nrt": (2.0, 8.0), "imerg_early": (4.0, 6.0)}


def e4_median(key):
    v = []
    for f in glob.glob(os.path.join(ROOT, "results", "raw", "latency", "*.json")):
        x = json.load(open(f)).get(key)
        if x is not None:
            v.append(x)
    return float(np.median(v)) if v else None, len(v)


med_p, n_p = e4_median("pardig_age_h")
med_i, n_i = e4_median("imerg_early_age_h")
DELAY["pardig_nrt"] = (med_p, *DOC_RANGE["pardig_nrt"])
DELAY["imerg_early"] = (med_i, *DOC_RANGE["imerg_early"])

years = [2022, 2024, 2025]
hours = kst_hours(years)
st = pd.read_csv(os.path.join(ROOT, "data", "stage_stations.tsv"), sep="\t", dtype={"code": str})
gmeta, gmat = data.gauges(hours)
SOURCES = ["gauges", "pardig_nrt", "imerg_early", "imerg_final", "era5"]


def basin_mean_product(name, geom, lat_c, lon_c):
    """Basin-mean hourly rain from a product: the cells whose centres are inside the catchment,
    or the station's own cell if none is."""
    if name.startswith("pardig"):
        lats, lons = data.GRID_LAT, data.GRID_LON
    elif name.startswith("imerg"):
        lats, lons = np.round(np.arange(33.05, 38.751, 0.1), 2), np.round(np.arange(125.55, 129.751, 0.1), 2)
    else:
        lats, lons = np.round(np.arange(38.75, 32.99, -0.25), 2), np.round(np.arange(125.5, 129.751, 0.25), 2)
    m = basins.cells_inside(geom, lats, lons)
    if not m.any():
        ii, jj = [np.argmin(np.abs(lats - lat_c))], [np.argmin(np.abs(lons - lon_c))]
    else:
        ii, jj = np.where(m)
    pts_lat, pts_lon = lats[ii], lons[jj]
    v = data.product_at(name, pts_lat, pts_lon, hours)
    return np.nanmean(v, axis=1) if v.shape[1] > 1 else v[:, 0], int(len(ii))


rows, events, store = [], [], []
for _, s in st.iterrows():
    c = basins.catchment(s.lat_dd, s.lon_dd, s.area)
    if c is None:
        continue
    stage = data.series("wl", s.code, "wl", hours).values
    if np.isfinite(stage).mean() < 0.5:
        continue
    inside = np.array([c["geom"].contains(basins.Point(lo, la)) for la, lo in zip(gmeta.lat_dd, gmeta.lon_dd)])
    rain = {}
    if inside.any():
        with np.errstate(all="ignore"):
            rain["gauges"] = np.nanmean(gmat[:, inside], axis=1)
    else:
        rain["gauges"] = np.full(len(hours), np.nan)
    ncell = {}
    for p in SOURCES[1:]:
        rain[p], ncell[p] = basin_mean_product(p, c["geom"], s.lat_dd, s.lon_dd)
    theta = s.gwansim_m
    above = stage >= theta
    cross = [t for t in range(24, len(hours)) if above[t] and np.isfinite(stage[t - 24:t]).all()
             and not above[t - 24:t].any() and (hours[t] - hours[t - 24]) == pd.Timedelta(hours=24)]
    rows.append({"code": s.code, "name": s.obsnm, "cls": s.cls, "area": s.area, "up_area": c["up_area_km2"],
                 "n_gauges_inside": int(inside.sum()), "cells": ncell, "n_crossings": len(cross),
                 "stage_avail": float(np.isfinite(stage).mean())})
    roll = {k: pd.Series(v).rolling(3, min_periods=3).sum().values for k, v in rain.items()}
    store.append({"row": rows[-1], "code": s.code, "cls": s.cls, "stage": stage, "above": above,
                  "cross": cross, "rain": rain, "roll": roll})


def score_events(thr):
    """Events and false alarms with trigger thresholds thr[source][X] (X is the nominal grid)."""
    events = []
    for st_ in store:
        rain, roll, above, stage = st_["rain"], st_["roll"], st_["above"], st_["stage"]
        for t in st_["cross"]:
            # every map must have data over the event's 24 h, so all maps are scored on the same
            # events (gauges are scored where the basin has gauges with data)
            if not all(np.isfinite(rain[k][t - 24:t + 1]).all() for k in SOURCES[1:]):
                continue
            lo = t - 24 + int(np.nanargmin(stage[t - 24:t]))
            ev = {"code": st_["code"], "cls": st_["cls"], "hour": str(hours[t]), "onset_lead_h": t - (lo + 1)}
            for k in SOURCES:
                for X in XS:
                    w = roll[k][t - 24:t + 1]
                    hit = np.where(w >= thr[k][X])[0]
                    ev[f"{k}_{X}"] = (24 - int(hit[0])) if hit.size else None
            events.append(ev)
        # false alarms: trigger episodes with no crossing in the next 24 h, counted only on hours
        # where every map has data (so a map is not credited for hours it was missing)
        avail = np.all([np.isfinite(rain[k]) for k in SOURCES[1:]], axis=0)
        rl = {k: np.where(avail, v, np.nan) for k, v in roll.items()}
        for k in SOURCES:
            for X in XS:
                trig = np.where((rl[k] >= thr[k][X]) & ~(np.roll(rl[k], 1) >= thr[k][X]))[0]
                fa, last = 0, -999
                for t in trig:
                    if t - last < 24:
                        continue
                    last = t
                    if t + 24 < len(hours) and not above[t:t + 25].any() and not above[max(0, t - 1)]:
                        fa += 1
                st_["row"][f"fa_{k}_{X}"] = fa
    return events


NOMINAL = {k: {X: X for X in XS} for k in SOURCES}
# Frequency-matched triggers (fairness check, round E2): a wetter map crosses a fixed X earlier by
# chance. Each map's X_k is the quantile of its pooled 3-h basin totals at the share of hours the
# gauges' basin totals reach X, over hours where the gauges and every map have data.
pool = {k: [] for k in SOURCES}
for st_ in store:
    ok = np.all([np.isfinite(st_["roll"][k]) for k in SOURCES], axis=0)
    for k in SOURCES:
        pool[k].append(st_["roll"][k][ok])
pool = {k: np.concatenate(v) for k, v in pool.items()}
MATCHED = {k: {} for k in SOURCES}
for X in XS:
    q = float((pool["gauges"] >= X).mean())
    for k in SOURCES:
        MATCHED[k][X] = X if k == "gauges" else float(np.quantile(pool[k], 1 - q))
print("matched thresholds", {k: {X: round(v, 1) for X, v in d.items()} for k, d in MATCHED.items()}, flush=True)


def summarize(events, label):
    ev = pd.DataFrame(events)
    # H4's population (brief): basins whose stage crosses its 관심 level more than about 6 h after the
    # basin rain trigger. Defined from the gauges alone, so no map's score picks the basins: a small
    # or medium station whose median gauge-trigger lead at X = 10 mm per 3 h is above 6 h.
    gl = ev[ev.cls.isin(["small", "medium"])].groupby("code")["gauges_10"].median()
    SLOW = sorted(gl[gl > 6].index)
    for r in rows:
        r["slow"] = r["code"] in SLOW
    summary = {}
    rng = np.random.default_rng(0)
    for cls in ["small", "medium", "large", "small+medium", "slow"]:
        if cls == "slow":
            e = ev[ev.code.isin(SLOW)]
        else:
            e = ev[ev.cls.isin(["small", "medium"])] if cls == "small+medium" else ev[ev.cls == cls]
        out = {"n_events": int(len(e)), "n_stations_with_events": int(e.code.nunique()) if len(e) else 0}
        if len(e):
            out["onset_lead_h_median"] = float(e.onset_lead_h.median())
        for X in XS:
            for k in SOURCES:
                lead = e[f"{k}_{X}"].dropna().astype(float) if len(e) else pd.Series(dtype=float)
                d = {"hit_rate": float(len(lead) / len(e)) if len(e) else None,
                     "lead_h_median": float(lead.median()) if len(lead) else None}
                if k in DELAY and DELAY[k][0] is not None and len(lead):
                    d["lead_after_delay_h_median"] = float((lead - DELAY[k][0]).median())
                    d["lead_after_delay_h_range"] = [float((lead - DELAY[k][2]).median()), float((lead - DELAY[k][1]).median())]
                    d["share_events_positive_after_delay"] = float(((lead - DELAY[k][0]) > 0).mean() * len(lead) / len(e))
                st_rows = [r for r in rows if (r["slow"] if cls == "slow" else
                                               r["cls"] in ("small", "medium") if cls == "small+medium" else r["cls"] == cls)]
                d["false_alarms"] = int(sum(r.get(f"fa_{k}_{X}", 0) for r in st_rows))
                out[f"{k}_{X}"] = d
            # paired PARDIG minus IMERG Early lead after delay, events where both triggered
            if len(e):
                both = e[[f"pardig_nrt_{X}", f"imerg_early_{X}"]].dropna().astype(float)
                if len(both) >= 3 and DELAY["pardig_nrt"][0] is not None and DELAY["imerg_early"][0] is not None:
                    diff = (both.iloc[:, 0] - DELAY["pardig_nrt"][0]) - (both.iloc[:, 1] - DELAY["imerg_early"][0])
                    bs = [float(np.median(rng.choice(diff.values, len(diff)))) for _ in range(1000)]
                    out[f"pardig_minus_early_after_delay_{X}"] = {"median": float(diff.median()), "n": int(len(diff)),
                                                                 "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
        summary[cls] = out
        print(label, cls, out["n_events"], {X: (out.get(f"pardig_nrt_{X}", {}).get("lead_after_delay_h_median"),
                                         out.get(f"imerg_early_{X}", {}).get("lead_after_delay_h_median"),
                                         out.get(f"gauges_{X}", {}).get("lead_after_delay_h_median")) for X in XS}, flush=True)

    return summary, ev, SLOW


summary, ev, SLOW = summarize(score_events(NOMINAL), "nominal")
summary_m, _, _ = summarize(score_events(MATCHED), "matched")
events = ev.to_dict("records")
os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
harness.save("e3_river", {"delays_h": DELAY, "slow_stations": SLOW,
                          "matched_thresholds": MATCHED, "summary_matched": summary_m, "e4_samples": {"pardig": n_p, "imerg_early": n_i},
                          "stations": rows, "summary": summary, "events": events},
             run={"years": years, "X_mm_per_3h": XS})
