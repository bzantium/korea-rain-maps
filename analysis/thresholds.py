"""관심 (crisis level 1) stage per station from data.go.kr 15172966 (HRFCO 기준수위, 2026-09).

Note: the file holds today's levels; a few may have changed since 2021 (known_issues)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pull"))
from common import CACHE  # noqa: E402


def gwansim():
    df = pd.read_csv(CACHE / "thresholds" / "wlobshmnt.csv", encoding="cp949", dtype=str)
    rows = []
    for _, r in df.iterrows():
        lv = []
        for k in range(1, 16):
            typ = r.get(f"{k}단계_위기단계 유형")
            val = r.get(f"{k}단계_지정수위")
            if str(typ).strip() == "1" and pd.notna(val):
                lv.append(float(val))
        if lv:
            rows.append({"code": str(r.iloc[0]).strip(), "gwansim_m": min(lv)})
    return pd.DataFrame(rows).drop_duplicates("code")
