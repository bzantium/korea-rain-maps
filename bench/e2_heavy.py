"""E2: how much each map understates heavy hourly rain at a gauge, against the floor a perfect
0.1 deg cell would show.

Ratios are medians of gauge / max(product, 0.1) over hours where the gauge reads >= T.
Floor (P1-2): the same ratio of a gauge against the mean of all gauges in its 0.1 deg cell, in
cells with 3+ gauges; and against a second gauge in the same cell. Also: the ratio on hours where
the product reads >= T, the 3 x 3 neighbourhood maximum (the tip), and an unconditional Q-Q.
"""
import numpy as np

import harness
from common_bench import SPLITS, SPLIT_PRODUCTS, load


def med_ratio(gv, pv):
    return float(np.median(gv / np.maximum(pv, 0.1))) if gv.size else None


for split, years in SPLITS.items():
    names = SPLIT_PRODUCTS[split]
    hours, meta, g, prods, _, _ = load(years, products=names)
    if g.shape[1] == 0:
        continue
    nb = load(years, products=names, nbhd=1)[3]
    common = np.isfinite(g)
    for p in names:
        common &= np.isfinite(prods[p])
    out = {"split": split, "n_gauges": int(g.shape[1]), "by_threshold": {}}
    ci = np.rint((meta.lat_dd.values - 33.0) / 0.1).astype(int) * 1000 + \
        np.rint((meta.lon_dd.values - 125.5) / 0.1).astype(int)
    for t in (10, 30):
        sel = common & (g >= t)
        row = {"n_gauge_hours": int(sel.sum())}
        for p in names:
            row[p] = {"median_ratio": med_ratio(g[sel], prods[p][sel]),
                      "median_ratio_3x3max": med_ratio(g[sel], nb[p][sel])}
            ps = common & (prods[p] >= t)
            row[p]["ratio_on_product_hours"] = float(np.median(g[ps] / prods[p][ps])) if ps.sum() else None
            row[p]["n_product_hours"] = int(ps.sum())
        # floors
        fl_mean, fl_pair = [], []
        dense = np.zeros(g.shape[1], bool)     # gauges in cells with 3+ gauges (the floor's own set)
        for c in np.unique(ci):
            mem = np.where(ci == c)[0]
            if mem.size < 2:
                continue
            for a in mem:
                others = [b for b in mem if b != a]
                s = common[:, a] & (g[:, a] >= t)
                for b in others:
                    ok = s & np.isfinite(g[:, b])
                    fl_pair += list(g[ok, a] / np.maximum(g[ok, b], 0.1))
                if mem.size >= 3:
                    # leave-one-out: the gauge being scored is not part of its own cell mean (E2-3)
                    cm = np.nanmean(g[:, [b for b in mem if b != a]], axis=1)
                    ok = s & np.isfinite(cm)
                    fl_mean += list(g[ok, a] / np.maximum(cm[ok], 0.1))
                    dense[a] = True
        def spread(v):
            return [float(np.percentile(v, 25)), float(np.percentile(v, 75))] if v else None
        row["floor_gauge_pair"] = {"median_ratio": float(np.median(fl_pair)) if fl_pair else None, "n": len(fl_pair),
                                   "iqr": spread(fl_pair)}
        row["floor_cell_mean"] = {"median_ratio": float(np.median(fl_mean)) if fl_mean else None, "n": len(fl_mean),
                                  "iqr": spread(fl_mean), "leave_one_out": True}
        # the product ratios on the floor's own gauges, so floor and ratio share one population
        sd = sel & dense[None, :]
        row["n_gauge_hours_dense_cells"] = int(sd.sum())
        for p in names:
            row[p]["median_ratio_dense_cells"] = med_ratio(g[sd], prods[p][sd])
        f = row["floor_cell_mean"]["median_ratio"] or row["floor_gauge_pair"]["median_ratio"]
        for p in names:
            r = row[p]["median_ratio"]
            row[p]["excess_over_floor"] = (r / f) if (r and f) else None
            rd = row[p]["median_ratio_dense_cells"]
            row[p]["excess_over_floor_dense_cells"] = (rd / f) if (rd and f) else None
        out["by_threshold"][str(t)] = row
        print(split, t, row["n_gauge_hours"], {p: round(row[p]["median_ratio"] or 0, 2) for p in names},
              "floor", row["floor_cell_mean"], row["floor_gauge_pair"], flush=True)
    qs = [0.99, 0.995, 0.999, 0.9995, 0.9999]
    out["qq"] = {"q": qs, "gauges": [float(np.quantile(g[common], q)) for q in qs]}
    for p in names:
        out["qq"][p] = [float(np.quantile(prods[p][common], q)) for q in qs]
    harness.save(f"e2_{split}", out, run={"split": split})
