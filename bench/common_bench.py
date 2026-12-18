"""What every scoring workload shares: the study hours, the gauges, the products at the gauges."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "analysis"))
sys.path.insert(0, os.path.join(ROOT, "pull"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import kst_hours  # noqa: E402
import data  # noqa: E402

SPLITS = {"heldout_2024_2025": [2024, 2025], "train_2022": [2022], "train_2021_2023": [2021, 2022, 2023]}
# IMERG was pulled for 2022 and 2024-2025 only (journal, round E2): the 2021-2023 split scores
# PARDIG and ERA5 only.
SPLIT_PRODUCTS = {"heldout_2024_2025": data.PRODUCTS, "train_2022": data.PRODUCTS,
                  "train_2021_2023": ["pardig_nrt", "era5"]}


def load(years, min_avail=0.9, products=None, nbhd=0):
    hours = kst_hours(years)
    meta, g = data.gauges(hours)
    qc = dict(meta.attrs.get("qc", {}), n_stations_before_avail=int(g.shape[1]))
    keep = (np.isfinite(g).mean(0) >= min_avail)
    meta, g = meta[keep].reset_index(drop=True), g[:, keep]
    meta.attrs["qc"] = qc
    prods = {p: data.product_at(p, meta.lat_dd.values, meta.lon_dd.values, hours, nbhd)
             for p in (products or data.PRODUCTS)}
    day = ((hours - pd.Timedelta(minutes=1)).normalize())
    days, day_idx = np.unique(day, return_inverse=True)
    return hours, meta, g, prods, day_idx, len(days)
