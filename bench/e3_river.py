"""E3: which map sees a river rise coming, once its publishing delay is counted?

Events: hours where a station's stage first reaches its 관심 level after 24 h below it (JJAS 2022
and 2024-2025, round 1). For each source, basin-mean rain over the HydroBASINS catchment
(analysis/basins.py); the trigger is the first hour in the 24 h before the crossing when the 3-h
basin total reaches X (pre-registered X = 10, 20, 30 mm). Lead = crossing hour - trigger hour;
lead after delay subtracts each source's publishing delay, drawn per event from E4b's per-hour
delays (gauges: KMA AWS, a fixed 0.25 h). The gauge contender is scored only where its basin has
gauges. Rise onset = the hour after the lowest stage in the 24 h before the crossing. False
alarms: trigger episodes (24 h apart) with no crossing in the next 24 h. Also: H4's slow-basin
class, held-out-only events, and triggers matched in frequency to the gauges (fit on 2022).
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
# Publishing delay (h). Gauges: KMA AWS one-minute data, live within minutes (fixed 0.25 h, range
# 0.1-0.5). PARDIG NRT and IMERG Early: every live hour's delay from the servers' own timestamps
# (E4b, 2026-10-23 on, off-season); E3 resamples from those lists, so the CI carries the delay's
# spread. Falls back to E4's newest-frame samples only if E4b is missing.
OUT_DIR = os.environ.get("BENCH_OUT", "results/raw/local")
_e4b = os.path.join(OUT_DIR, "e4b_delay.json")
if os.path.exists(_e4b):
    _d = json.load(open(_e4b))
    DELAY_LISTS = {k: np.array(_d["per_hour"][k]) for k in ("pardig_nrt", "imerg_early")}
    DELAY_SOURCE = "e4b server timestamps"
else:
    def _samples(key):
        v = [json.load(open(f)).get(key) for f in glob.glob(os.path.join(ROOT, "results", "raw", "latency", "*.json"))]
        return np.array([x for x in v if x is not None])
    DELAY_LISTS = {"pardig_nrt": _samples("pardig_age_h"), "imerg_early": _samples("imerg_early_age_h")}
    DELAY_SOURCE = "e4 newest-frame samples"
DELAY_LISTS["gauges"] = np.array([0.1, 0.25, 0.5])
DELAY = {k: (float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90)))
         for k, v in DELAY_LISTS.items()}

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


rows, events, store, dropped = [], [], [], []
for _, s in st.iterrows():
    c = basins.catchment(s.lat_dd, s.lon_dd, s.area)
    if c is None:
        dropped.append({"code": s.code, "cls": s.cls, "reason": "no HydroBASINS catchment matched"})
        continue
    stage = data.series("wl", s.code, "wl", hours).values
    if np.isfinite(stage).mean() < 0.5:
        dropped.append({"code": s.code, "cls": s.cls, "reason": f"stage present {np.isfinite(stage).mean():.2f} < 0.5"})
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
            # the gauge contender is scored only where its basin has gauge data (E2-6)
            ev["gauges_ok"] = bool(np.isfinite(rain["gauges"][t - 24:t + 1]).all())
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
                st_["row"][f"fa_{k}_{X}"] = fa if (k != "gauges" or np.isfinite(rain["gauges"]).any()) else None
    return events


NOMINAL = {k: {X: X for X in XS} for k in SOURCES}
# Frequency-matched triggers (fairness check, E2-1): a wetter map crosses a fixed X earlier by
# chance. Each map's X_k is the quantile of its pooled 3-h basin totals at the share of hours the
# gauges' basin totals reach X, over hours where the gauges and every map have data. Fitted on
# 2022 hours only and scored on 2024-2025 events, so no threshold sees the events it is scored on.
FIT_YEAR = 2022
fit_hours = np.asarray(hours.year == FIT_YEAR)
pool = {k: [] for k in SOURCES}
for st_ in store:
    ok = np.all([np.isfinite(st_["roll"][k]) for k in SOURCES], axis=0) & fit_hours
    for k in SOURCES:
        pool[k].append(st_["roll"][k][ok])
pool = {k: np.concatenate(v) for k, v in pool.items()}
MATCHED = {k: {} for k in SOURCES}
for X in XS:
    q = float((pool["gauges"] >= X).mean())
    for k in SOURCES:
        MATCHED[k][X] = X if k == "gauges" else float(np.quantile(pool[k], 1 - q))
print("matched thresholds", {k: {X: round(v, 1) for X, v in d.items()} for k, d in MATCHED.items()}, flush=True)

SLOW = None
NB = 1000


def summarize(events, label, years_only=None):
    """Per basin class and X: hit rate, lead, lead after delay (delay resampled per event from
    E4b's per-hour lists), false alarms; paired PARDIG minus IMERG Early, before and after delay,
    with a bootstrap over events and delays together."""
    global SLOW
    ev = pd.DataFrame(events)
    if SLOW is None:
        # H4's population (brief): basins whose stage crosses its 관심 level more than about 6 h
        # after the basin rain trigger. Defined from the gauges alone (nominal X = 10, all years),
        # so no map's score picks the basins: small or medium, median gauge lead above 6 h.
        e0 = ev[ev.cls.isin(["small", "medium"]) & ev.gauges_ok]
        gl = e0.groupby("code")["gauges_10"].median()
        SLOW = sorted(gl[gl > 6].index)
        for r in rows:
            r["slow"] = r["code"] in SLOW
    if years_only:
        ev = ev[ev.hour.str[:4].astype(int).isin(years_only)]
    summary = {}
    rng = np.random.default_rng(0)
    for cls in ["small", "medium", "large", "small+medium", "slow"]:
        if cls == "slow":
            e = ev[ev.code.isin(SLOW)]
        else:
            e = ev[ev.cls.isin(["small", "medium"])] if cls == "small+medium" else ev[ev.cls == cls]
        out = {"n_events": int(len(e)), "n_stations_with_events": int(e.code.nunique()) if len(e) else 0,
               "n_events_with_gauges": int(e.gauges_ok.sum()) if len(e) else 0}
        if len(e):
            out["onset_lead_h_median"] = float(e.onset_lead_h.median())
        for X in XS:
            for k in SOURCES:
                ek = e[e.gauges_ok] if k == "gauges" else e
                lead = ek[f"{k}_{X}"].dropna().astype(float) if len(ek) else pd.Series(dtype=float)
                d = {"n_events": int(len(ek)), "hit_rate": float(len(lead) / len(ek)) if len(ek) else None,
                     "lead_h_median": float(lead.median()) if len(lead) else None}
                if k in DELAY and len(lead):
                    dl = DELAY_LISTS[k]
                    draws = lead.values[:, None] - rng.choice(dl, (len(lead), 200))
                    d["lead_after_delay_h_median"] = float(np.median(draws))
                    d["lead_after_delay_h_range"] = [float((lead - DELAY[k][2]).median()), float((lead - DELAY[k][1]).median())]
                    d["share_events_positive_after_delay"] = float((draws > 0).mean() * len(lead) / len(ek))
                st_rows = [r for r in rows if (r["slow"] if cls == "slow" else
                                               r["cls"] in ("small", "medium") if cls == "small+medium" else r["cls"] == cls)]
                d["false_alarms"] = int(sum(r.get(f"fa_{k}_{X}") or 0 for r in st_rows))
                out[f"{k}_{X}"] = d
            # paired PARDIG minus IMERG Early, events where both triggered; bootstrap resamples the
            # events and draws each event's two delays from E4b's lists
            if len(e):
                both = e[[f"pardig_nrt_{X}", f"imerg_early_{X}"]].dropna().astype(float).values
                if len(both) >= 3:
                    raw = both[:, 0] - both[:, 1]
                    bs_raw, bs_after = [], []
                    for _ in range(NB):
                        ix = rng.integers(0, len(both), len(both))
                        dp = rng.choice(DELAY_LISTS["pardig_nrt"], len(both))
                        de = rng.choice(DELAY_LISTS["imerg_early"], len(both))
                        bs_raw.append(np.median(raw[ix]))
                        bs_after.append(np.median(raw[ix] - dp + de))
                    after_med = float(np.median(raw[:, None] - rng.choice(DELAY_LISTS["pardig_nrt"], (len(raw), 200))
                                                + rng.choice(DELAY_LISTS["imerg_early"], (len(raw), 200))))
                    out[f"pardig_minus_early_before_delay_{X}"] = {
                        "median": float(np.median(raw)), "n": int(len(raw)),
                        "ci": [float(np.percentile(bs_raw, 2.5)), float(np.percentile(bs_raw, 97.5))]}
                    out[f"pardig_minus_early_after_delay_{X}"] = {
                        "median": after_med, "n": int(len(raw)),
                        "ci": [float(np.percentile(bs_after, 2.5)), float(np.percentile(bs_after, 97.5))]}
        summary[cls] = out
        print(label, cls, out["n_events"], {X: (round(out.get(f"pardig_nrt_{X}", {}).get("lead_after_delay_h_median") or 0, 2),
                                                round(out.get(f"imerg_early_{X}", {}).get("lead_after_delay_h_median") or 0, 2),
                                                round(out.get(f"gauges_{X}", {}).get("lead_after_delay_h_median") or 0, 2),
                                                out.get(f"pardig_minus_early_after_delay_{X}", {}).get("ci"))
                                            for X in XS}, flush=True)
    return summary, ev


ev_nom = score_events(NOMINAL)
summary, ev = summarize(ev_nom, "nominal")
summary_h, _ = summarize(ev_nom, "nominal-heldout", years_only=[2024, 2025])
summary_m, _ = summarize(score_events(MATCHED), "matched-heldout", years_only=[2024, 2025])
events = ev.to_dict("records")
harness.save("e3_river", {"delays_h": DELAY, "delay_source": DELAY_SOURCE,
                          "delay_n": {k: int(len(v)) for k, v in DELAY_LISTS.items()},
                          "slow_stations": SLOW, "dropped_stations": dropped,
                          "matched_thresholds": MATCHED, "matched_fit_year": FIT_YEAR,
                          "summary": summary, "summary_heldout": summary_h, "summary_matched": summary_m,
                          "stations": rows, "events": events},
             run={"years": years, "X_mm_per_3h": XS})
