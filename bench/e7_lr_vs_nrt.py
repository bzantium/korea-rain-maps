"""E7: which PARDIG for history? PARDIG LR (1999-2023, trained on the reanalysis-era inputs) against
PARDIG NRT on their overlap at KMA gauges, JJAS 2021-2023, same hours for both. Ratio floor 0.1 mm/h as in E2.

Reports CSI by intensity for both, LR minus NRT with a 1,000 day-block bootstrap CI, the >= 10 and
>= 30 mm/h median gauge/map ratios, and the JJAS mean bias. Both are in-training years for each
variant, so this says which variant to read for history, not which generalizes better.
"""
import numpy as np

import harness
from common_bench import data, load
from metrics import THRESHOLDS, boot_diff, counts_by_day, scores

YEARS = [2021, 2022, 2023]
P = ["pardig_nrt", "pardig_lr"]
hours, meta, g, prods, day_idx, nd = load(YEARS, products=P)
common = np.isfinite(g)
for p in P:
    common &= np.isfinite(prods[p])
whole = meta.whole_mm.values[None, :]
out = {"years": YEARS, "n_gauges": int(g.shape[1]), "n_gauge_hours": int(common.sum()),
       "gauge_source": data.os.environ.get("GAUGES", "kma"), "thresholds": {}, "heavy": {}}
for t in THRESHOLDS:
    mask = common & ~whole if t < 1 else common
    c = {p: counts_by_day(g, prods[p], t, day_idx, nd, mask) for p in P}
    row = {p: scores(c[p].sum(1)) for p in P}
    row["lr_minus_nrt_csi"] = row["pardig_lr"]["csi"] - row["pardig_nrt"]["csi"]
    row["lr_minus_nrt_csi_ci"] = boot_diff(c["pardig_lr"], c["pardig_nrt"])
    out["thresholds"][str(t)] = row
    print(t, {p: round(row[p]["csi"], 3) for p in P}, round(row["lr_minus_nrt_csi"], 3), flush=True)
for t in (10, 30):
    m = common & (g >= t)
    out["heavy"][str(t)] = {p: float(np.median(g[m] / np.maximum(prods[p][m], 0.1))) for p in P}
    out["heavy"][str(t)]["n_gauge_hours"] = int(m.sum())
out["mean_bias"] = {p: float(prods[p][common].mean() / g[common].mean()) for p in P}
print(out["heavy"], out["mean_bias"], flush=True)
harness.save("e7_lr_vs_nrt", out, run={"years": YEARS})
