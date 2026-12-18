"""E1: does each map see the rain at Korean gauges, by intensity? Plus E1c (gauge-vs-gauge
ceiling inside one 0.1 deg cell) and E5 (diurnal cycle), on the same data.

Per split (held-out 2024-2025; 2022; 2021-2023), on the hours where the gauge and every product
in the split have a value. Whole-millimetre gauges are left out of the 0.1 mm/h threshold.
CI: 1,000 day-block bootstrap resamples of PARDIG NRT minus each other product.
"""
import numpy as np

import harness
from common_bench import SPLITS, SPLIT_PRODUCTS, data, load
from metrics import THRESHOLDS, boot_diff, counts_by_day, scores

for split, years in SPLITS.items():
    prods_names = SPLIT_PRODUCTS[split]
    hours, meta, g, prods, day_idx, nd = load(years, products=prods_names)
    if g.shape[1] == 0:
        harness.failed(f"e1_{split}", "no gauges with enough data yet", {"split": split})
        continue
    common = np.isfinite(g)
    for p in prods_names:
        common &= np.isfinite(prods[p])
    out = {"split": split, "years": years, "n_gauges": int(g.shape[1]),
           "n_gauge_hours": int(common.sum()), "thresholds": {},
           "gauge_source": data.os.environ.get("GAUGES", "kma"), "qc": meta.attrs.get("qc", {}),
           "n_coarse": int(meta.whole_mm.sum())}
    whole = meta.whole_mm.values[None, :]
    for t in THRESHOLDS:
        mask = common & ~whole if t < 1 else common
        c = {p: counts_by_day(g, prods[p], t, day_idx, nd, mask) for p in prods_names}
        row = {p: scores(c[p].sum(1)) for p in prods_names}
        for p in prods_names:
            if p != "pardig_nrt":
                row[p]["pardig_minus_this_csi_ci"] = boot_diff(c["pardig_nrt"], c[p])
                row[p]["pardig_minus_this_csi"] = row["pardig_nrt"]["csi"] - row[p]["csi"]
                row[p]["pardig_minus_this_ets_ci"] = boot_diff(c["pardig_nrt"], c[p], key="ets")
        out["thresholds"][str(t)] = row
        print(split, t, {p: round(row[p]["csi"], 3) for p in prods_names}, flush=True)

    # E0 found ERA5's lag curve flat with its maximum at +1-2 h (a timing bias of the model, not
    # a clock error: PARDIG and IMERG peak sharply at 0). Sensitivity: ERA5 read one hour later.
    if "era5" in prods_names:
        e5 = np.full_like(prods["era5"], np.nan)
        e5[:-1] = prods["era5"][1:]
        e5[1:][np.diff(hours.values).astype("timedelta64[h]").astype(int) != 1] = np.nan
        sens = {}
        for t in (1, 10, 30):
            m1 = common & np.isfinite(e5)
            sens[str(t)] = {"era5_lag0": scores(counts_by_day(g, prods["era5"], t, day_idx, nd, m1).sum(1))["csi"],
                            "era5_plus1h": scores(counts_by_day(g, e5, t, day_idx, nd, m1).sum(1))["csi"],
                            "pardig_nrt": scores(counts_by_day(g, prods["pardig_nrt"], t, day_idx, nd, m1).sum(1))["csi"]}
        out["era5_shift_sensitivity_csi"] = sens

    # E1c: one gauge predicting another gauge in the same PARDIG cell
    ci = np.rint((meta.lat_dd.values - 33.0) / 0.1).astype(int) * 1000 + \
        np.rint((meta.lon_dd.values - 125.5) / 0.1).astype(int)
    pairs = [(a, b) for a in range(len(ci)) for b in range(len(ci)) if a != b and ci[a] == ci[b]]
    ceil = {"n_pairs": len(pairs)}
    for t in THRESHOLDS:
        tot = np.zeros(4)
        for a, b in pairs:
            if t < 1 and (meta.whole_mm[a] or meta.whole_mm[b]):
                continue
            m = np.isfinite(g[:, a]) & np.isfinite(g[:, b])
            tot += counts_by_day(g[:, [b]], g[:, [a]], t, day_idx, nd, m[:, None]).sum(1)
        ceil[str(t)] = scores(tot)
    out["e1c_gauge_pair_ceiling"] = ceil

    # E5: diurnal cycle (mean mm/h by KST hour-end) on the common sample
    hod = hours.hour.values
    di = {}
    for name, arr in [("gauges", g)] + [(p, prods[p]) for p in prods_names]:
        x = np.where(common, arr, np.nan)
        prof = [float(np.nanmean(x[hod == h])) for h in range(24)]
        di[name] = {"mean_by_hour": prof, "peak_hour_kst": int(np.argmax(prof)),
                    "mean_mmh": float(np.nanmean(x))}
    mon = hours.month.values
    out["e5_diurnal"] = di
    out["e5_monthly_bias"] = {p: {int(mo): float(np.nanmean(np.where(common, prods[p], np.nan)[mon == mo]) /
                                              np.nanmean(np.where(common, g, np.nan)[mon == mo]))
                                  for mo in (6, 7, 8, 9)} for p in prods_names}
    harness.save(f"e1_{split}", out, run={"split": split})
