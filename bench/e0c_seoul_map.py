"""E0c: the fields behind the post's Seoul figure. The hour ending 2022-08-08 21:00 KST (the
heaviest KMA gauge hour of the storm, E0), over a box around Seoul: PARDIG NRT and IMERG Final
cell values (0.1 deg) and every KMA gauge in the box that hour.
"""
import numpy as np
import pandas as pd

import harness
from common_bench import data
from common import CACHE, GRID_LAT, GRID_LON

HOUR = pd.Timestamp("2022-08-08 21:00")
BOX = (37.25, 37.85, 126.65, 127.35)   # lat0, lat1, lon0, lon1
hours = pd.DatetimeIndex([HOUR])
meta, g = data.gauges(hours)
inb = ((meta.lat_dd >= BOX[0]) & (meta.lat_dd <= BOX[1]) & (meta.lon_dd >= BOX[2])
       & (meta.lon_dd <= BOX[3])).values & np.isfinite(g[0])
out = {"hour_kst": str(HOUR), "box": BOX,
       "gauges": {"lat": meta.lat_dd.values[inb].round(4).tolist(),
                  "lon": meta.lon_dd.values[inb].round(4).tolist(),
                  "mm": g[0, inb].round(1).tolist()}}
# PARDIG cell centres on GRID_LAT/GRID_LON (x.x0); IMERG centres at x.x5
la = GRID_LAT[(GRID_LAT >= BOX[0] - 0.05) & (GRID_LAT <= BOX[1] + 0.05)]
lo = GRID_LON[(GRID_LON >= BOX[2] - 0.05) & (GRID_LON <= BOX[3] + 0.05)]
LA, LO = np.meshgrid(la, lo, indexing="ij")
f = data.product_at("pardig_nrt", LA.ravel(), LO.ravel(), hours)[0].reshape(LA.shape)
out["pardig_nrt"] = {"lat": la.tolist(), "lon": lo.tolist(), "mm": np.round(f, 2).tolist()}
la2 = np.round(np.arange(33.05, 38.76, 0.1), 2)
lo2 = np.round(np.arange(125.55, 129.76, 0.1), 2)
la2 = la2[(la2 >= BOX[0] - 0.05) & (la2 <= BOX[1] + 0.05)]
lo2 = lo2[(lo2 >= BOX[2] - 0.05) & (lo2 <= BOX[3] + 0.05)]
LA, LO = np.meshgrid(la2, lo2, indexing="ij")
for p in ("imerg_final", "imerg_early"):
    f = data.product_at(p, LA.ravel(), LO.ravel(), hours)[0].reshape(LA.shape)
    out[p] = {"lat": la2.tolist(), "lon": lo2.tolist(), "mm": np.round(f, 2).tolist()}
out["n_gauges"] = int(inb.sum())
out["gauge_max_mm"] = float(np.max(g[0, inb]))
out["pardig_max_mm"] = float(np.nanmax(out["pardig_nrt"]["mm"]))
out["imerg_final_max_mm"] = float(np.nanmax(out["imerg_final"]["mm"]))
print(out["n_gauges"], out["gauge_max_mm"], out["pardig_max_mm"], out["imerg_final_max_mm"])
harness.save("e0c_seoul_map", out, run={"hour_kst": str(HOUR), "box": BOX})
