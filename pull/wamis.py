"""WAMIS open API (keyless): Han basin rain gauges and water-level stations, hourly.

WAMIS serves the Han River Flood Control Office network plus KMA, K-water and KHNP gauges. It
resets connections on bursts and on responses over about 45 KB, so this asks for one month per
call, one call at a time, with a pause between calls, and caches every response under
.cache/wamis/ (resumable). Raw responses are never committed: WAMIS shows no licence text and
HRFCO excludes third-party data from free reuse, so only aggregates leave .cache/.

Usage:
  python pull/wamis.py lists                      # station lists for basin 1 (Han)
  python pull/wamis.py info rf|wl [--codes a,b]   # per-station metadata (lat/lon, area)
  python pull/wamis.py hourly rf|wl --codes a,b   # JJAS 2021-2025, one month a call
"""
import argparse
import json
import os
import subprocess
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, YEARS, MONTHS  # noqa: E402

BASE = "http://www.wamis.go.kr:8080/wamis/openapi/wkw"
OUT = CACHE / "wamis"
PAUSE = 1.0


def get(url, tries=20):
    """About half of WAMIS requests are reset at once (it looks like one of the servers behind
    the front end resets every connection), so a reset is retried within a second; hammering
    with no pause got every request reset for several minutes (round E2 journal)."""
    for i in range(tries):
        p = subprocess.run(["curl", "-sS", "--max-time", "90", url], capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.startswith("{"):
            try:
                d = json.loads(p.stdout)
                if d.get("result", {}).get("code") == "success":
                    time.sleep(PAUSE)
                    return d
            except json.JSONDecodeError:
                pass
        time.sleep(0.7 if i < 8 else 10)
    raise RuntimeError(f"failed: {url.split('?')[0].rsplit('/', 1)[-1]}")


def cached(path, url):
    if path.exists():
        return json.loads(path.read_text())
    d = get(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False))
    return d


def lists():
    """Rain-gauge list for the Han basin. The 434-station water-level list is over WAMIS's
    ~45 KB limit and is reset every time, so stage stations come from the flood-threshold file
    instead (data.go.kr 15172966: every station that has warning levels), see threshold_codes()."""
    rf = cached(OUT / "lists" / "rf_basin1.json", f"{BASE}/rf_dubrfobs?basin=1&output=json")
    print("rf", rf["count"], flush=True)
    return rf["list"]


def threshold_codes(prefix="10"):
    """Station codes in the threshold file; Han basin codes start with 10."""
    df = pd.read_csv(CACHE / "thresholds" / "wlobshmnt.csv", encoding="cp949", dtype=str)
    c = df.iloc[:, 0].str.strip()
    return sorted(set(c[c.str.startswith(prefix)]))


def info(kind, codes):
    for i, c in enumerate(codes):
        try:
            cached(OUT / "info" / kind / f"{c}.json", f"{BASE}/{kind}_obsinfo?obscd={c}&output=json")
        except RuntimeError as e:  # a station WAMIS never answers for; metadata only, so skip it
            print(f"info {kind} {c}: {e}, skipped", flush=True)
        if i % 50 == 0:
            print(f"info {kind} {i + 1}/{len(codes)}", flush=True)


def hourly(kind, codes, only=""):
    months = [(y, m) for y in YEARS for m in MONTHS]
    if only:
        months = [(int(x[:4]), int(x[4:])) for x in only.split(",")]
    t0 = time.time()
    for i, c in enumerate(codes):
        for y, m in months:
            s = pd.Timestamp(y, m, 1)
            e = s + pd.offsets.MonthEnd(0)
            # one day either side, so KST hour 01 of the 1st and the last hour are covered
            s, e = s - pd.Timedelta(days=1), e + pd.Timedelta(days=1)
            try:
                cached(OUT / "hourly" / kind / c / f"{y}{m:02d}.json",
                       f"{BASE}/{kind}_hrdata?obscd={c}&startdt={s:%Y%m%d}&enddt={e:%Y%m%d}&output=json")
            except RuntimeError as err:  # a station-month WAMIS never answers: skip, don't stall
                print(f"hourly {kind} {c} {y}{m:02d}: {err}, skipped", flush=True)
        print(f"hourly {kind} {c} {i + 1}/{len(codes)} {(time.time() - t0) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["lists", "info", "hourly"])
    ap.add_argument("kind", nargs="?", choices=["rf", "wl"])
    ap.add_argument("--codes", default="")
    ap.add_argument("--months", default="", help="e.g. 202208; default JJAS 2021-2025")
    a = ap.parse_args()
    rf = lists()
    if a.cmd == "lists":
        print("wl with thresholds (Han):", len(threshold_codes()))
        return
    codes = a.codes.split(",") if a.codes else (
        [s["obscd"] for s in rf] if a.kind == "rf" else threshold_codes())
    if a.kind == "rf" and not a.codes:
        # KHNP dam-area gauges (29) are left out of round 1 to keep the throttled pull short
        codes = [s["obscd"] for s in rf if s.get("mngorg") != "한국수력원자력"]
    if a.cmd == "info":
        info(a.kind, codes)
    else:
        hourly(a.kind, codes, a.months)


if __name__ == "__main__":
    main()
