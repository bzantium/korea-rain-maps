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
              "pardig_minus_csi", "ci_lo", "ci_hi", "n_gauges", "n_gauge_hours", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e1_") or d.get("failed"):
            continue
        for t, row in d["thresholds"].items():
            for p, v in row.items():
                ci = v.get("pardig_minus_this_csi_ci", ["", ""])
                rows.append([d["split"], float(t), p, r3(v["csi"]), r3(v["pod"]), r3(v["far"]),
                             r3(v["bias"]), r3(v["ets"]), r3(v.get("pardig_minus_this_csi", "")),
                             r3(ci[0]), r3(ci[1]), d["n_gauges"], d["n_gauge_hours"], f"{tag}/{rel}"])
    return header, rows


def ceiling(dirs):
    header = ["split", "threshold_mmh", "csi_gauge_pair", "n_pairs", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed"):
            c = d["e1c_gauge_pair_ceiling"]
            for t in ("0.1", "1", "4", "10", "20", "30"):
                if t in c:
                    rows.append([d["split"], float(t), r3(c[t]["csi"]), c["n_pairs"], f"{tag}/{rel}"])
    return header, rows


def diurnal(dirs):
    header = ["split", "source_name", "peak_hour_kst", "mean_mmh", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if rel.startswith("e1_") and not d.get("failed"):
            for k, v in d["e5_diurnal"].items():
                rows.append([d["split"], k, v["peak_hour_kst"], r3(v["mean_mmh"]), f"{tag}/{rel}"])
    return header, rows


def heavy(dirs):
    header = ["split", "threshold_mmh", "product", "median_ratio", "excess_over_floor",
              "median_ratio_3x3max", "ratio_on_product_hours", "n_gauge_hours", "floor_cell_mean",
              "floor_gauge_pair", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e2_") or d.get("failed"):
            continue
        for t, row in d["by_threshold"].items():
            for p, v in row.items():
                if not isinstance(v, dict) or "median_ratio" not in v or p.startswith("floor"):
                    continue
                rows.append([d["split"], float(t), p, r3(v["median_ratio"]), r3(v.get("excess_over_floor")),
                             r3(v["median_ratio_3x3max"]), r3(v["ratio_on_product_hours"]),
                             row["n_gauge_hours"], r3(row["floor_cell_mean"]["median_ratio"]),
                             r3(row["floor_gauge_pair"]["median_ratio"]), f"{tag}/{rel}"])
    return header, rows


def river(dirs):
    header = ["basin_class", "X_mm_3h", "source_name", "n_events", "hit_rate", "lead_h",
              "lead_after_delay_h", "after_delay_range", "false_alarms", "source"]
    rows = []
    for tag, rel, d in runs(dirs):
        if not rel.startswith("e3_") or d.get("failed"):
            continue
        for cls, out in d["summary"].items():
            for X in d["_run"]["X_mm_per_3h"]:
                for k in ("gauges", "pardig_nrt", "imerg_early", "imerg_final", "era5"):
                    v = out.get(f"{k}_{X}")
                    if not v:
                        continue
                    rng = v.get("lead_after_delay_h_range")
                    rows.append([cls, X, k, out["n_events"], r3(v["hit_rate"]), r3(v["lead_h_median"]),
                                 r3(v.get("lead_after_delay_h_median")),
                                 f"{r3(rng[0])} to {r3(rng[1])}" if rng else "", v["false_alarms"], f"{tag}/{rel}"])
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
            for t, r, d in runs(dirs) if r.startswith("e4_")]
    return header, sorted(rows)


def failures(dirs):
    rows = [[f"{t}/{r}", d.get("error", "")[:120]] for t, r, d in runs(dirs) if d.get("failed")]
    return ["source", "error"], rows


def asos_check(dirs):
    header = ["n_pairs", "n_stations", "share_equal_0p05", "corr", "max_abs_diff", "sum_ratio", "source"]
    rows = [[d["n_pairs"], d["n_stations"], r3(d["share_equal_0p05"]), r3(d["corr"]), r3(d["max_abs_diff"]),
             r3(d["sum_ratio_awsh_over_sfctm3"]), f"{t}/{r}"] for t, r, d in runs(dirs) if r.startswith("e0b_")]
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


TABLES = {"alignment": alignment, "case_seoul": case_seoul, "detection": detection, "ceiling": ceiling,
          "diurnal": diurnal, "heavy": heavy, "river": river, "fss": fss, "latency": latency, "failures": failures,
          "asos_check": asos_check, "qc": qc, "era5_shift": era5_shift}  # name -> function; name is the TSV and AUTO key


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
