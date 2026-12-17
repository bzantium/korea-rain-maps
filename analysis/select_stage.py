"""Pick round 1's water-level stations: Han basin, with a 관심 level, stratified by basin area.

Up to 15 small (< 300 km2), 15 medium (300-3,000 km2) and 10 large (> 3,000 km2, mostly the
dam-regulated main stems, reported separately), evenly spaced in area within each class.
Prints a comma-separated code list. Writes data/stage_stations.tsv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
from thresholds import gwansim  # noqa: E402

info = data.station_info("wl")
th = gwansim()
info = info.merge(th, on="code")
info["area"] = pd.to_numeric(info["bsnara"], errors="coerce")
info = info[info.area > 0]
info["cls"] = pd.cut(info.area, [0, 300, 3000, 1e6], labels=["small", "medium", "large"])
pick = []
for c, n in (("small", 15), ("medium", 15), ("large", 10)):
    s = info[info.cls == c].sort_values("area")
    if len(s):
        pick.append(s.iloc[np.unique(np.linspace(0, len(s) - 1, min(n, len(s))).round().astype(int))])
sel = pd.concat(pick)
os.makedirs(data.CACHE.parent / "data", exist_ok=True)
sel[["code", "obsnm", "rivnm", "area", "cls", "gwansim_m", "lat_dd", "lon_dd"]].to_csv(
    data.CACHE.parent / "data" / "stage_stations.tsv", sep="\t", index=False)
print(",".join(sel.code))
