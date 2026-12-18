"""Raw run JSON -> results/*.tsv -> the AUTO tables in docs/results.md. Nothing is typed by hand.

    python analysis/summary.py results/raw/<RUN_TAG> [results/raw/<RUN_TAG2> ...]

Each table is a function in TABLES that reads the raw files and returns (header, rows). The rows
carry a ``source`` column (run tag and file) so every number traces to a run. docs/results.md
holds each table between ``<!-- AUTO:<name> -->`` and ``<!-- /AUTO:<name> -->``; a rerun replaces
exactly that block and leaves the hand-written text around it.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
DOC = os.path.join(ROOT, "docs", "results.md")


def runs(dirs):
    """Yield (run_tag, relative file, data) for every JSON file under the given run folders."""
    for d in dirs:
        tag = os.path.basename(os.path.normpath(d))
        for p in sorted(glob.glob(os.path.join(d, "**", "*.json"), recursive=True)):
            with open(p) as f:
                yield tag, os.path.relpath(p, d), json.load(f)


# ------------------------------------------------------------------------- tables (edit these)
def r3(x):
    return round(x, 3) if isinstance(x, (int, float)) and x is not None else ("" if x is None else x)


def alignment(dirs):
    header = ["product", "best_lag_h", "corr_lag0", "corr_best", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e0_") or d.get("failed"):
            continue
        for p, v in d["products"].items():
            c = v["corr_by_lag"]
            rows.append([p, v["best_lag_h"], r3(c["0"]), r3(c[str(v["best_lag_h"])]), f"{tag}/{rel}"])
    return header, rows


def case_seoul(dirs):
    header = ["item", "value", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e0_") and not d.get("failed"):
            for k, v in d["case_heaviest_hour"].items():
                rows.append([k, r3(v), f"{tag}/{rel}"])
    return header, rows


def detection(dirs):
    header = ["split", "threshold_mmh", "product", "csi", "pod", "far", "bias", "ets",
              "pardig_minus_csi", "ci_lo", "ci_hi", "pardig_minus_ets_ci", "n_stations", "n_station_hours", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e1_") or d.get("failed"):
            continue
        for t, row in d["thresholds"].items():
            # the 0.1 mm/h row leaves out tipping-bucket (0.5 mm step) stations
            n_st = d["n_gauges"] - d.get("n_coarse", 0) if float(t) < 1 else d["n_gauges"]
            for p, v in row.items():
                ci = v.get("pardig_minus_this_csi_ci", ["", ""])
                eci = v.get("pardig_minus_this_ets_ci")
                rows.append([d["split"], float(t), p, r3(v["csi"]), r3(v["pod"]), r3(v["far"]),
                             r3(v["bias"]), r3(v["ets"]), r3(v.get("pardig_minus_this_csi", "")),
                             r3(ci[0]), r3(ci[1]), f"{r3(eci[0])} to {r3(eci[1])}" if eci else "",
                             n_st, v["n"], f"{tag}/{rel}"])
    return header, rows


def ceiling(dirs):
    header = ["split", "threshold_mmh", "csi_gauge_pair", "n_pairs_used", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed"):
            c = d["e1c_gauge_pair_ceiling"]
            for t in ("0.1", "1", "4", "10", "20", "30"):
                if t in c:
                    rows.append([d["split"], float(t), r3(c[t]["csi"]), c[t].get("n_pairs_used", c["n_pairs"]),
                                 f"{tag}/{rel}"])
    return header, rows


def diurnal(dirs):
    header = ["split", "source_name", "harmonic1_peak_hour_kst", "phase_minus_gauges_h", "phase_ci",
              "profile_corr", "argmax_hour_kst", "mean_mmh", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed"):
            for k, v in d["e5_diurnal"].items():
                ci = v.get("harmonic1_phase_minus_gauges_ci")
                rows.append([d["split"], k, r3(v.get("harmonic1_peak_hour_kst")), r3(v.get("harmonic1_phase_minus_gauges_h")),
                             f"{r3(ci[0])} to {r3(ci[1])}" if ci else "", r3(v.get("profile_corr_with_gauges")),
                             v["peak_hour_kst"], r3(v["mean_mmh"]), f"{tag}/{rel}"])
    return header, rows


def monthly_bias(dirs):
    header = ["split", "product", "jun", "jul", "aug", "sep", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed"):
            for p, v in d["e5_monthly_bias"].items():
                rows.append([d["split"], p] + [r3(v.get(str(m), v.get(m))) for m in (6, 7, 8, 9)] + [f"{tag}/{rel}"])
    return header, rows


def heavy(dirs):
    header = ["split", "threshold_mmh", "product", "median_ratio", "excess_over_floor", "median_ratio_3x3max",
              "median_ratio_dense_cells", "excess_dense_cells", "ratio_on_product_hours", "n_product_hours",
              "n_gauge_hours", "n_dense", "floor_cell_mean_loo", "floor_iqr", "floor_gauge_pair", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e2_") or d.get("failed"):
            continue
        for t, row in d["by_threshold"].items():
            fl = row["floor_cell_mean"]
            for p, v in row.items():
                if not isinstance(v, dict) or "median_ratio" not in v or p.startswith("floor"):
                    continue
                iqr = fl.get("iqr")
                rows.append([d["split"], float(t), p, r3(v["median_ratio"]), r3(v.get("excess_over_floor")),
                             r3(v["median_ratio_3x3max"]), r3(v.get("median_ratio_dense_cells")),
                             r3(v.get("excess_over_floor_dense_cells")), r3(v["ratio_on_product_hours"]),
                             v.get("n_product_hours", ""), row["n_gauge_hours"], row.get("n_gauge_hours_dense_cells", ""),
                             r3(fl["median_ratio"]), f"{r3(iqr[0])} to {r3(iqr[1])}" if iqr else "",
                             r3(row["floor_gauge_pair"]["median_ratio"]), f"{tag}/{rel}"])
    return header, rows


def qq(dirs):
    header = ["split", "quantile", "gauges", "pardig_nrt", "imerg_early", "imerg_final", "era5", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e2_") and not d.get("failed") and d.get("qq"):
            q = d["qq"]
            for i, qq_ in enumerate(q["q"]):
                rows.append([d["split"], qq_] + [r3(q[k][i]) if k in q else "" for k in header[2:7]] + [f"{tag}/{rel}"])
    return header, rows


def river(dirs):
    header = ["set", "basin_class", "X_mm_3h", "source_name", "n_events", "hit_rate", "lead_h",
              "lead_after_delay_h", "after_delay_p90_to_p10", "share_positive_after_delay", "false_alarms", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e3_") or d.get("failed"):
            continue
        for setname in ("summary", "summary_heldout", "summary_matched"):
            for cls, out in d.get(setname, {}).items():
                if setname != "summary" and cls not in ("slow", "small+medium"):
                    continue
                for X in d["_run"]["X_mm_per_3h"]:
                    for k in ("gauges", "pardig_nrt", "imerg_early", "imerg_final", "era5"):
                        v = out.get(f"{k}_{X}")
                        if not v:
                            continue
                        rng = v.get("lead_after_delay_h_range")
                        rows.append([setname.replace("summary_", "").replace("summary", "all"), cls, X, k,
                                     v.get("n_events", out["n_events"]), r3(v["hit_rate"]), r3(v["lead_h_median"]),
                                     r3(v.get("lead_after_delay_h_median")),
                                     f"{r3(rng[0])} to {r3(rng[1])}" if rng else "",
                                     r3(v.get("share_events_positive_after_delay")), v["false_alarms"], f"{tag}/{rel}"])
    return header, rows


def river_paired(dirs):
    header = ["set", "basin_class", "X_mm_3h", "when", "pardig_minus_early_median_h", "ci", "n", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e3_") or d.get("failed"):
            continue
        for setname in ("summary", "summary_heldout", "summary_matched"):
            for cls in ("slow", "small+medium", "medium", "large"):
                out = d.get(setname, {}).get(cls, {})
                for X in d["_run"]["X_mm_per_3h"]:
                    for when in ("before", "after"):
                        v = out.get(f"pardig_minus_early_{when}_delay_{X}")
                        if v:
                            rows.append([setname.replace("summary_", "").replace("summary", "all"), cls, X, when,
                                         r3(v["median"]), f"{r3(v['ci'][0])} to {r3(v['ci'][1])}", v["n"], f"{tag}/{rel}"])
    return header, rows


def river_setup(dirs):
    header = ["item", "value", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e3_") and not d.get("failed"):
            rows.append(["stations scored", len(d["stations"]), f"{tag}/{rel}"])
            rows.append(["stations dropped", "; ".join(f"{x['code']} ({x['cls']}): {x['reason']}" for x in d.get("dropped_stations", [])), f"{tag}/{rel}"])
            rows.append(["slow stations (H4 population)", ", ".join(d.get("slow_stations") or []), f"{tag}/{rel}"])
            rows.append(["delay source", d.get("delay_source", ""), f"{tag}/{rel}"])
            for k, v in d["delays_h"].items():
                rows.append([f"delay {k} median (p10-p90), h", f"{r3(v[0])} ({r3(v[1])}-{r3(v[2])})", f"{tag}/{rel}"])
            mt = d.get("matched_thresholds", {})
            for k, v in mt.items():
                if k != "gauges":
                    rows.append([f"matched X for {k} (fit {d.get('matched_fit_year', '')})",
                                 ", ".join(f"{X}: {r3(x)}" for X, x in v.items()), f"{tag}/{rel}"])
    return header, rows


def delay(dirs):
    header = ["product", "n_hours", "min", "p10", "median", "p90", "max", "window_utc", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e4b_") and not d.get("failed"):
            for k in ("pardig_nrt", "imerg_early", "pardig_minus_early_same_hour"):
                v = d[k]
                rows.append([k, v["n"], r3(v["min"]), r3(v["p10"]), r3(v["median"]), r3(v["p90"]), r3(v["max"]),
                             " to ".join(x[:16] for x in d["window_utc"]), f"{tag}/{rel}"])
            lr = d.get("pardig_leading_late_run")
            if lr and lr["hours"]:
                rows.append(["pardig_nrt leading late run (left out)", lr["hours"], lr["delay_h_range"][0], "", "", "",
                             lr["delay_h_range"][1], f"{lr['from'][:16]} to {lr['to'][:16]}", f"{tag}/{rel}"])
    return header, rows


def fss(dirs):
    header = ["window", "n_windows", "pardig_nrt", "imerg_early", "imerg_final", "era5", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e6_") and not d.get("failed"):
            for k, v in d["fss"].items():
                rows.append([k, v["n_windows"]] + [r3(v.get(p)) for p in header[2:6]] + [f"{tag}/{rel}"])
    return header, rows


def latency(dirs):
    header = ["checked_utc", "pardig_age_h", "imerg_early_age_h", "source"]
    rows = [[d["checked_utc"], d["pardig_age_h"], d["imerg_early_age_h"], f"{t}/{r}"]
            for t, r, d in runs(dirs) if r.startswith("e4_") and not d.get("failed")]
    return header, sorted(rows)


def failures(dirs):
    rows = [[f"{t}/{r}", d.get("error", "")[:120]] for t, r, d in runs(dirs) if d.get("failed")]
    return ["source", "error"], rows


def asos_check(dirs):
    header = ["n_pairs", "n_stations", "share_equal_0p05", "corr", "max_abs_diff", "sum_ratio", "source"]
    rows = [[d["n_pairs"], d["n_stations"], round(d["share_equal_0p05"], 5), r3(d["corr"]), r3(d["max_abs_diff"]),
             r3(d["sum_ratio_awsh_over_sfctm3"]), f"{t}/{r}"] for t, r, d in runs(dirs) if r.startswith("e0b_") and not d.get("failed")]
    return header, rows


def qc(dirs):
    header = ["split", "gauge_source", "n_gauges_scored", "n_coarse", "stations_before_avail", "ok", "missing",
              "incomplete", "inconsistent", "over_bound", "isolated_spikes", "stations_moved", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed") and d.get("qc"):
            q = d["qc"]
            rows.append([d["split"], d.get("gauge_source", ""), d["n_gauges"], d.get("n_coarse", ""),
                         q.get("n_stations_before_avail", ""), q.get("ok", ""), q.get("missing", ""),
                         q.get("incomplete", ""), q.get("inconsistent", ""), q.get("over_bound", ""),
                         q.get("isolated_spikes", ""), q.get("stations_moved", ""), f"{tag}/{rel}"])
    return header, rows


def era5_shift(dirs):
    header = ["split", "threshold_mmh", "era5_lag0_csi", "era5_plus1h_csi", "pardig_nrt_csi", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed") and d.get("era5_shift_sensitivity_csi"):
            for t, v in d["era5_shift_sensitivity_csi"].items():
                rows.append([d["split"], float(t), r3(v["era5_lag0"]), r3(v["era5_plus1h"]), r3(v["pardig_nrt"]),
                             f"{tag}/{rel}"])
    return header, rows


def lr_vs_nrt(dirs):
    header = ["threshold_mmh", "pardig_nrt_csi", "pardig_lr_csi", "lr_minus_nrt", "ci", "n_stations", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e7_") and not d.get("failed"):
            for t, v in d["thresholds"].items():
                ci = v["lr_minus_nrt_csi_ci"]
                rows.append([float(t), r3(v["pardig_nrt"]["csi"]), r3(v["pardig_lr"]["csi"]),
                             r3(v["lr_minus_nrt_csi"]), f"{r3(ci[0])} to {r3(ci[1])}", d["n_gauges"],
                             f"{tag}/{rel}"])
            for t, v in d["heavy"].items():
                rows.append([f"median gauge/map, >= {t}", r3(v["pardig_nrt"]), r3(v["pardig_lr"]),
                             "", "", v["n_gauge_hours"], f"{tag}/{rel}"])
            rows.append(["JJAS mean bias (map/gauge)", r3(d["mean_bias"]["pardig_nrt"]),
                         r3(d["mean_bias"]["pardig_lr"]), "", "", d["n_gauges"], f"{tag}/{rel}"])
    return header, rows


def nbhd(dirs):
    header = ["item", "threshold_mmh", "cell", "max3x3", "ci_max_minus_cell", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e2b_") and not d.get("failed"):
            for t, v in d["thresholds"].items():
                for m in ("csi", "pod", "far", "bias"):
                    ci = v["max_minus_cell_csi_ci"]
                    rows.append([f"PARDIG NRT {m}", float(t), r3(v["cell"][m]), r3(v["max3x3"][m]),
                                 f"{r3(ci[0])} to {r3(ci[1])}" if m == "csi" else "", f"{tag}/{rel}"])
            for t, v in d["ratios"].items():
                for k in ("gauge_picked_median_gauge_over_map", "map_picked_median_gauge_over_map"):
                    rows.append([k, float(t), r3(v["cell"][k]), r3(v["max3x3"][k]), "", f"{tag}/{rel}"])
    return header, rows


TABLES = {"nbhd": nbhd, "lr_vs_nrt": lr_vs_nrt, "alignment": alignment, "case_seoul": case_seoul, "detection": detection, "ceiling": ceiling,
          "diurnal": diurnal, "heavy": heavy, "river": river, "fss": fss, "latency": latency, "failures": failures,
          "asos_check": asos_check, "qc": qc, "era5_shift": era5_shift, "monthly_bias": monthly_bias,
          "qq": qq, "river_paired": river_paired, "river_setup": river_setup, "delay": delay}  # name -> function; name is the TSV and AUTO key


# ------------------------------------------------------------------------------------ plumbing
def env(dirs):
    """results/env.tsv: provenance of every result file, from its _meta."""
    header = ["source", "git_sha", "time", "platform", "python", "versions", "env"]
    rows = []
    for tag, rel, d in runs(dirs):
        m = d.get("_meta", {})
        rows.append([f"{tag}/{rel}", m.get("git_sha", ""), m.get("time", ""), m.get("platform", ""),
                     m.get("python", ""), " ".join(f"{k}={v}" for k, v in m.get("versions", {}).items()),
                     " ".join(f"{k}={v}" for k, v in m.get("env", {}).items())])  # fmt: skip
    return header, rows


def write_tsv(name, header, rows):
    os.makedirs(RES, exist_ok=True)
    path = os.path.join(RES, f"{name}.tsv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    return path


def md_table(header, rows):
    def cell(v):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return f"{v:,}"  # thousands with commas, ints and floats alike
        return " ".join(str(v).split()).replace("|", "\\|")  # one line, no stray column breaks
    num = [bool(rows) and all(isinstance(r[i], (int, float)) for r in rows) for i in range(len(header))]
    out = ["| " + " | ".join(header) + " |",
           "|" + "|".join("---:" if n else "---" for n in num) + "|"]  # fmt: skip
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def refresh_docs(tables):
    if not os.path.exists(DOC):
        return []
    text = open(DOC).read()
    done = []
    for name, (header, rows) in tables.items():
        pat = re.compile(rf"(<!-- AUTO:{re.escape(name)} -->).*?(<!-- /AUTO:{re.escape(name)} -->)", re.S)
        if pat.search(text):
            table = md_table(header, rows) if rows else "(no rows)"
            text = pat.sub(lambda m: f"{m.group(1)}\n{table}\n{m.group(2)}", text)
            done.append(name)
    open(DOC, "w").write(text)
    return done


def main(dirs):
    if not dirs:
        sys.exit("usage: python analysis/summary.py results/raw/<RUN_TAG> [...]")
    tables = {name: fn(dirs) for name, fn in TABLES.items()}
    for name, (header, rows) in {**tables, "env": env(dirs)}.items():
        print("wrote", write_tsv(name, header, rows), f"({len(rows)} rows)")
    print("refreshed AUTO blocks:", ", ".join(refresh_docs(tables)) or "none")


if __name__ == "__main__":
    main(sys.argv[1:])
