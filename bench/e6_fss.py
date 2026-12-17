"""E6: Fractions Skill Score (Roberts and Lean 2008) at 10 and 30 mm/h against gauge fractions.

Windows are n x n PARDIG cells (n = 3, 5, 9, 15: about 30-150 km), tiled without overlap over the
gauged area; only windows holding 3+ gauges count. Observed fraction = share of the window's
gauges at or above the threshold; product fraction = share of the window's 0.1 deg cell centres
at or above it (IMERG and ERA5 read in the cell containing each PARDIG centre). Held-out split.
"""
import numpy as np

import harness
from common_bench import SPLITS, SPLIT_PRODUCTS, data, kst_hours

split = "heldout_2024_2025"
years, names = SPLITS[split], SPLIT_PRODUCTS[split]
hours = kst_hours(years)
meta, g = data.gauges(hours)
keep = np.isfinite(g).mean(0) >= 0.9
meta, g = meta[keep].reset_index(drop=True), g[:, keep]
gi = np.rint((meta.lat_dd.values - 33.0) / 0.1).astype(int)
gj = np.rint((meta.lon_dd.values - 125.5) / 0.1).astype(int)
i0, i1, j0, j1 = gi.min(), gi.max() + 1, gj.min(), gj.max() + 1
LA, LO = np.meshgrid(data.GRID_LAT[i0:i1], data.GRID_LON[j0:j1], indexing="ij")
fields = {p: data.product_at(p, LA.ravel(), LO.ravel(), hours).reshape(len(hours), *LA.shape) for p in names}
ok_h = np.all([np.isfinite(f).all(axis=(1, 2)) for f in fields.values()], axis=0)
out = {"split": split, "n_gauges": int(g.shape[1]), "fss": {}}
for thr in (10, 30):
    for n in (3, 5, 9, 15):
        wins = []
        for a in range(i0, i1, n):
            for b in range(j0, j1, n):
                mem = np.where((gi >= a) & (gi < a + n) & (gj >= b) & (gj < b + n))[0]
                if mem.size >= 3:
                    wins.append((a - i0, b - j0, mem))
        res = {"n_windows": len(wins)}
        for p in names:
            num = den = 0.0
            for a, b, mem in wins:
                go = g[:, mem]
                hv = ok_h & np.isfinite(go).all(1)
                o = (go[hv] >= thr).mean(1)
                f = (fields[p][hv, a:a + n, b:b + n] >= thr).mean(axis=(1, 2))
                num += ((f - o) ** 2).sum()
                den += (f ** 2).sum() + (o ** 2).sum()
            res[p] = float(1 - num / den) if den > 0 else None
        out["fss"][f"{thr}mm_{n}cells"] = res
        print(thr, n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items()}, flush=True)
harness.save("e6_fss", out, run={"split": split})
