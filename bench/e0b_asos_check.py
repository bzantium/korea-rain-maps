"""E0b (repo check): do the ASOS rows of `awsh` (RN_HR1) agree with ASOS `kma_sfctm3` (RN)?

kma_sfctm3 writes RN = -9 for "no rain" with IR = 3 (counted as 0) and IR = 4 for missing.
Compared over every ASOS station-hour of JJAS where both have a value.
"""
import gzip
import os

import numpy as np
import pandas as pd

import harness
from common_bench import data, kst_hours
import kma_gauges as kma

rows = []
for f in sorted((kma.KMA / "asos").glob("*.txt.gz")):
    for ln in gzip.open(f, "rt"):
        if ln.startswith("#") or not ln.strip():
            continue
        p = ln.split()
        rn, ir = float(p[15]), p[-2]
        if ir == "4":
            continue
        rows.append((p[0], int(p[1]), 0.0 if (rn < 0 and ir == "3") else rn))
a = pd.DataFrame(rows, columns=["tm", "code", "rn"])
a = a[a.rn >= 0]
a["t"] = pd.to_datetime(a.tm, format="%Y%m%d%H%M")
years = sorted({int(t[:4]) for t in a.tm})
hours = kst_hours(years)
meta, m = data.gauges(hours, source="kma")
asos = meta[meta.mngorg == "KMA ASOS"]
w = pd.DataFrame(m[:, asos.index], index=hours, columns=asos.code.values)
w = w.stack().rename("awsh").reset_index().rename(columns={"level_0": "t", "level_1": "code"})
j = a.merge(w, on=["t", "code"]).dropna(subset=["awsh"])
d = j.awsh - j.rn
res = {"n_pairs": int(len(j)), "n_stations": int(j.code.nunique()),
       "share_equal_0p05": float((d.abs() <= 0.05).mean()),
       "share_equal_0p55": float((d.abs() <= 0.55).mean()),
       "corr": float(np.corrcoef(j.awsh, j.rn)[0, 1]),
       "max_abs_diff": float(d.abs().max()),
       "sum_ratio_awsh_over_sfctm3": float(j.awsh.sum() / j.rn.sum()),
       "days_awsh_pulled": len(list((kma.KMA / "awsh").glob("*.txt.gz")))}
print(res)
harness.save("e0b_asos_check", res, run={"years": years})
