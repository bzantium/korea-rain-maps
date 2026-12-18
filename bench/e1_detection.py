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
    # unordered pairs: CSI is symmetric in which gauge is called the truth
    pairs = [(a, b) for a in range(len(ci)) for b in range(a + 1, len(ci)) if ci[a] == ci[b]]
    ceil = {"n_pairs": len(pairs)}
    for t in THRESHOLDS:
        tot = np.zeros(4)
        used = 0
        for a, b in pairs:
            if t < 1 and (meta.whole_mm[a] or meta.whole_mm[b]):
                continue
            used += 1
            m = np.isfinite(g[:, a]) & np.isfinite(g[:, b])
            tot += counts_by_day(g[:, [b]], g[:, [a]], t, day_idx, nd, m[:, None]).sum(1)
        ceil[str(t)] = {**scores(tot), "n_pairs_used": used}
    out["e1c_gauge_pair_ceiling"] = ceil

    # E5: diurnal cycle (mean mm/h by KST hour-end) on the common sample
    hod = hours.hour.values
    di = {}
    for name, arr in [("gauges", g)] + [(p, prods[p]) for p in prods_names]:
        x = np.where(common, arr, np.nan)
        prof = [float(np.nanmean(x[hod == h])) for h in range(24)]
        di[name] = {"mean_by_hour": prof, "peak_hour_kst": int(np.argmax(prof)),
                    "mean_mmh": float(np.nanmean(x))}
    # E2-4: the argmax of a flat two-peaked profile flips; use the first harmonic's phase (peak
    # hour of the best-fitting 24-h sine) and the profile's correlation with the gauges', with a
    # day bootstrap of the phase difference to the gauges.
    hh = np.arange(24)
    def harm(prof):
        # index H is the hour ending at H:00 KST, centred at H - 0.5; report the peak as an hour-end
        c = np.sum(prof * np.exp(-2j * np.pi * (hh - 0.5) / 24))
        mid = (-np.angle(c) * 24 / (2 * np.pi)) % 24
        return float((mid + 0.5) % 24), float(2 * np.abs(c) / 24 / max(np.mean(prof), 1e-9))
    day_prof = {}
    for name, arr in [("gauges", g)] + [(p, prods[p]) for p in prods_names]:
        x = np.where(common, arr, np.nan)
        dm = np.full((nd, 24), np.nan)
        hsum = np.zeros((nd, 24)); hcnt = np.zeros((nd, 24))
        np.add.at(hsum, (day_idx, hod), np.nansum(x, 1))
        np.add.at(hcnt, (day_idx, hod), np.isfinite(x).sum(1))
        day_prof[name] = (hsum, hcnt)
    rng = np.random.default_rng(0)
    gph = harm(np.array(di["gauges"]["mean_by_hour"]))[0]
    for name in di:
        ph, amp = harm(np.array(di[name]["mean_by_hour"]))
        di[name]["harmonic1_peak_hour_kst"] = ph
        di[name]["harmonic1_rel_amplitude"] = amp
        di[name]["profile_corr_with_gauges"] = float(np.corrcoef(di[name]["mean_by_hour"], di["gauges"]["mean_by_hour"])[0, 1])
        d = (ph - gph + 12) % 24 - 12
        bs = []
        for _ in range(300):
            ix = rng.integers(0, nd, nd)
            pg = day_prof["gauges"][0][ix].sum(0) / np.maximum(day_prof["gauges"][1][ix].sum(0), 1)
            pp = day_prof[name][0][ix].sum(0) / np.maximum(day_prof[name][1][ix].sum(0), 1)
            bs.append((harm(pp)[0] - harm(pg)[0] + 12) % 24 - 12)
        di[name]["harmonic1_phase_minus_gauges_h"] = float(d)
        di[name]["harmonic1_phase_minus_gauges_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    mon = hours.month.values
    out["e5_diurnal"] = di
    out["e5_monthly_bias"] = {p: {int(mo): float(np.nanmean(np.where(common, prods[p], np.nan)[mon == mo]) /
                                              np.nanmean(np.where(common, g, np.nan)[mon == mo]))
                                  for mo in (6, 7, 8, 9)} for p in prods_names}
    harness.save(f"e1_{split}", out, run={"split": split})
