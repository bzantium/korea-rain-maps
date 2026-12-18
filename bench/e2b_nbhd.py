"""E2b: what the 3x3 maximum tip costs. PARDIG NRT read as the wettest of the 3x3 cells around
each gauge, against the cell itself, on the held-out split: CSI, POD, FAR and bias at 1, 10 and
30 mm/h (CI of 3x3 minus cell from 1,000 day-block resamples), and the median gauge/map ratio on
hours the gauge picks (>= 10, >= 30) and on hours the map picks (map >= 10, >= 30).
"""
import numpy as np

import harness
from common_bench import SPLITS, load
from metrics import boot_diff, counts_by_day, scores

split = "heldout_2024_2025"
hours, meta, g, prods, day_idx, nd = load(SPLITS[split], products=["pardig_nrt"])
_, _, _, nb, _, _ = load(SPLITS[split], products=["pardig_nrt"], nbhd=1)
cell, mx = prods["pardig_nrt"], nb["pardig_nrt"]
common = np.isfinite(g) & np.isfinite(cell) & np.isfinite(mx)
out = {"split": split, "n_gauges": int(g.shape[1]), "thresholds": {}, "ratios": {}}
for t in (1, 10, 30):
    c0 = counts_by_day(g, cell, t, day_idx, nd, common)
    c1 = counts_by_day(g, mx, t, day_idx, nd, common)
    out["thresholds"][str(t)] = {"cell": scores(c0.sum(1)), "max3x3": scores(c1.sum(1)),
                                 "max_minus_cell_csi_ci": boot_diff(c1, c0)}
    print(t, round(scores(c0.sum(1))["csi"], 3), round(scores(c1.sum(1))["csi"], 3), flush=True)
for t in (10, 30):
    r = {}
    for name, f in (("cell", cell), ("max3x3", mx)):
        mg = common & (g >= t)
        mp = common & (f >= t)
        r[name] = {"gauge_picked_median_gauge_over_map": float(np.median(g[mg] / np.maximum(f[mg], 0.1))),
                   "map_picked_median_gauge_over_map": float(np.median(g[mp] / np.maximum(f[mp], 0.1))),
                   "n_gauge_picked": int(mg.sum()), "n_map_picked": int(mp.sum())}
    out["ratios"][str(t)] = r
print(out["ratios"], flush=True)
harness.save("e2b_nbhd", out, run={"split": split})
