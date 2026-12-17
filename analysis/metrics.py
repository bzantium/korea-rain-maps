"""Contingency scores with a day-block bootstrap."""
from __future__ import annotations

import numpy as np

THRESHOLDS = [0.1, 1, 4, 10, 20, 30]


def counts_by_day(obs, fc, thr, day_idx, n_days, mask):
    """hits, misses, false alarms, correct negatives per day (pooled over points)."""
    o = (obs >= thr) & mask
    f = (fc >= thr) & mask
    d = np.broadcast_to(day_idx[:, None], obs.shape)[mask]
    oo, ff = o[mask], f[mask]
    out = np.zeros((4, n_days))
    for k, sel in enumerate([oo & ff, oo & ~ff, ~oo & ff, ~oo & ~ff]):
        out[k] = np.bincount(d[sel], minlength=n_days)
    return out


def scores(c):
    h, m, fa, cn = c
    n = h + m + fa + cn
    csi = h / max(h + m + fa, 1)
    pod = h / max(h + m, 1)
    far = fa / max(h + fa, 1)
    bias = (h + fa) / max(h + m, 1)
    hr = (h + fa) * (h + m) / max(n, 1)
    ets = (h - hr) / max(h + m + fa - hr, 1e-9)
    return {"csi": csi, "pod": pod, "far": far, "bias": bias, "ets": ets,
            "hits": int(h), "misses": int(m), "false_alarms": int(fa), "n": int(n)}


def boot_diff(ca, cb, n=1000, seed=0, key="csi"):
    """CI of score(a) - score(b), resampling days; ca, cb are (4, n_days)."""
    rng = np.random.default_rng(seed)
    nd = ca.shape[1]
    out = np.empty(n)
    for k in range(n):
        s = rng.integers(0, nd, nd)
        out[k] = scores(ca[:, s].sum(1))[key] - scores(cb[:, s].sum(1))[key]
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))
