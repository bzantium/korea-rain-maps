"""E0: one storm end to end. Every product's hours must line up with the gauges at lag 0.

2022-08-07 13:00 to 2022-08-11 00:00 KST over every Han-basin gauge with data. For each product,
the pooled correlation of gauge hour t with product hour t+lag, lag -3..+3 h. A peak away from 0
means a time-convention error (the landslide repo's off-by-one lessons).
"""
import numpy as np
import pandas as pd

import harness
from common_bench import data

hours = pd.date_range("2022-08-07 13:00", "2022-08-11 00:00", freq="h")
meta, g = data.gauges(hours)
keep = np.isfinite(g).mean(0) > 0.8
meta, g = meta[keep].reset_index(drop=True), g[:, keep]
res = {"n_gauges": int(keep.sum()), "hours": [str(hours[0]), str(hours[-1])], "products": {}}
for p in data.PRODUCTS:
    f = data.product_at(p, meta.lat_dd.values, meta.lon_dd.values, hours)
    lags = {}
    for lag in range(-3, 4):
        a = g[max(0, -lag):len(hours) - max(0, lag)]
        b = f[max(0, lag):len(hours) - max(0, -lag)]
        m = np.isfinite(a) & np.isfinite(b)
        lags[lag] = float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() > 10 else None
    best = max((k for k in lags if lags[k] is not None), key=lambda k: lags[k])
    res["products"][p] = {"corr_by_lag": lags, "best_lag_h": best,
                          "storm_max_mmh_at_gauges": float(np.nanmax(f))}
    print(p, best, {k: round(v, 3) for k, v in lags.items() if v is not None}, flush=True)
# the Seoul case: heaviest gauge hour, and what each product had in that gauge's cell
k = np.unravel_index(np.nanargmax(g), g.shape)
case = {"gauge": meta.loc[k[1], "obsnm"], "org": meta.loc[k[1], "mngorg"],
        "hour_kst": str(hours[k[0]]), "gauge_mm": float(g[k])}
for p in data.PRODUCTS:
    for nb in (0, 1):
        f = data.product_at(p, meta.lat_dd.values[[k[1]]], meta.lon_dd.values[[k[1]]], hours[[k[0]]], nb)
        case[f"{p}{'_3x3max' if nb else ''}_mm"] = float(f[0, 0])
res["case_heaviest_hour"] = case
res["gauge_max_mmh"] = float(np.nanmax(g))
print(case)
harness.save("e0_alignment", res, run={"window": "2022-08-07/2022-08-11"})
