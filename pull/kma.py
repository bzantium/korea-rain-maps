"""KMA API Hub (key in KMA_APIHUB_KEY): station lists, ASOS hourly, AWS hourly rain.

Calls (one API Hub item each, all approved for this key, 2026-12-18):
  stn_inf.php inf=SFC|AWS     station lists with coordinates, one call per network per year
  kma_sfctm3.php stn=0        ASOS hourly, all stations, one call per month (about 19 MB)
  awsh.php var=RN             AWS hourly rain with QC counts, all stations (ASOS included),
                              one call per KST hour

Raw text goes to .cache/kma/ (gitignored; KOGL type 1, source 기상청, but raw stays out of git).
Every file is written whole and atomically, so a stopped run resumes by skipping what exists.

The key never leaves this process: it is read from the environment, sent only in the request,
and scrubbed from any error text. No URL is ever printed or logged.

A regular member may make 20,000 calls a day. A counter per KST day under .cache/kma/calls/
stops the run (exit 75) before 19,000; scripts/pull_kma.sh then waits for the next KST day.

Usage:
  python pull/kma.py stn                 # station lists 2021-2025
  python pull/kma.py asos                # JJAS 2021-2025, one call per month
  python pull/kma.py aws [--days 20220801-20220831,...]   # default order: 2022-08, 2024-25, rest
"""
import argparse
import datetime as dt
import gzip
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, MONTHS, YEARS  # noqa: E402

BASE = "https://apihub.kma.go.kr/api/typ01/url/"
OUT = CACHE / "kma"
DAILY_STOP = 19_000
PAUSE = 0.3
THREADS = 6          # requests in flight; hung requests dominate the wall time
BLOCK = 5            # days submitted at once
# Calls made by hand on the first day (probes) were not counted; start that day's counter here.
FIRST_DAY_OFFSET = {"20261218": 60}


class Budget(Exception):
    pass


def _key():
    k = os.environ.get("KMA_APIHUB_KEY", "")
    if not k:
        sys.exit("KMA_APIHUB_KEY not set (eval the export line from ~/.secrets)")
    return k


def _scrub(s, key):
    return str(s).replace(key, "***").replace(urllib.parse.quote(key), "***")


def _today_kst():
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).strftime("%Y%m%d")


_LOCK = threading.Lock()


def _count():
    with _LOCK:
        return _count_locked()


def _count_locked():
    d = _today_kst()
    f = OUT / "calls" / d
    f.parent.mkdir(parents=True, exist_ok=True)
    n = int(f.read_text()) if f.exists() else FIRST_DAY_OFFSET.get(d, 0)
    if n >= DAILY_STOP:
        raise Budget(f"{n} calls today ({d} KST), stopping before {DAILY_STOP}")
    f.write_text(str(n + 1))
    return n + 1


def get(path, tries=12, timeout=None, **params):
    """One API call, text decoded from EUC-KR. Retries network errors and 5xx; a 4xx stops.
    About one request in five hangs with no answer while the rest answer in about 0.2 s
    (measured 2026-12-18), so small answers get a short timeout and an early retry."""
    timeout = timeout or (4 if path == "awsh.php" else 120)
    key = _key()
    url = BASE + path + "?" + urllib.parse.urlencode({**params, "authKey": key})
    last = ""
    for i in range(tries):
        _count()
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                text = r.read().decode("euc-kr", "replace")
            time.sleep(PAUSE)
            if "#7777END" not in text:
                last = "response without end marker"
                time.sleep(min(1 + 2 * i, 30))
                continue
            return text
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code < 500:
                raise RuntimeError(f"{path}: {last}") from None
        except Exception as e:  # noqa: BLE001
            last = _scrub(e, key)
        time.sleep(min(1 + 2 * i, 30))
    raise RuntimeError(f"{path}: gave up after {tries} tries ({last})")


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def stn():
    for y in YEARS:
        for inf in ("SFC", "AWS"):
            f = OUT / "stn" / f"{inf}_{y}.txt.gz"
            if not f.exists():
                _write(f, get("stn_inf.php", inf=inf, stn="", tm=f"{y}08011200"))
                print("stn", inf, y, flush=True)


def asos():
    for y in YEARS:
        for m in MONTHS:
            f = OUT / "asos" / f"{y}{m:02d}.txt.gz"
            if f.exists():
                continue
            s = dt.datetime(y, m, 1, 1)
            e = dt.datetime(y + (m == 12), m % 12 + 1, 1, 0)
            t0 = time.time()
            _write(f, get("kma_sfctm3.php", tm1=f"{s:%Y%m%d%H%M}", tm2=f"{e:%Y%m%d%H%M}", stn=0))
            print(f"asos {y}{m:02d} {time.time() - t0:.0f} s", flush=True)


def _jjas(y):
    d = dt.date(y, 6, 1)
    while d <= dt.date(y, 9, 30):
        yield d
        d += dt.timedelta(days=1)


def default_days():
    """2022-08 first (E0), then the held-out years, then the rest of 2022, 2021, 2023."""
    first = [d for d in _jjas(2022) if d.month == 8]
    order = first + [d for y in (2024, 2025) for d in _jjas(y)]
    order += [d for d in _jjas(2022) if d.month != 8]
    order += [d for y in (2021, 2023) for d in _jjas(y)]
    return order


def parse_days(spec):
    out = []
    for part in spec.split(","):
        a, b = part.split("-")
        d = dt.datetime.strptime(a, "%Y%m%d").date()
        e = dt.datetime.strptime(b, "%Y%m%d").date()
        while d <= e:
            out.append(d)
            d += dt.timedelta(days=1)
    return out


def aws(days):
    """One file per KST day: the 24 hour-ends 01:00 .. 24:00 (= next day 00:00), data lines only
    plus the column header of the first hour."""
    t0, n = time.time(), 0
    todo = [d for d in days if not (OUT / "awsh" / f"{d:%Y%m%d}.txt.gz").exists()]
    print(f"aws: {len(days)} days, {len(todo)} to pull", flush=True)
    def hours_of(d):
        return [f"{dt.datetime(d.year, d.month, d.day) + dt.timedelta(hours=h):%Y%m%d%H%M}" for h in range(1, 25)]

    # One pool kept busy over a block of days, so a hung request holds one worker, not a day.
    with ThreadPoolExecutor(THREADS) as ex:
        for b in range(0, len(todo), BLOCK):
            block = todo[b:b + BLOCK]
            futs = {d: [ex.submit(get, "awsh.php", var="RN", tm=tm) for tm in hours_of(d)] for d in block}
            for d in block:
                texts = [f.result() for f in futs[d]]
                parts = [ln for ln in texts[0].splitlines() if ln.startswith("# YYMMDDHHMI")]
                for text in texts:
                    parts += [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
                _write(OUT / "awsh" / f"{d:%Y%m%d}.txt.gz", "\n".join(parts) + "\n")
                n += 1
                print(f"aws {d:%Y%m%d} {n}/{len(todo)} {(time.time() - t0) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["stn", "asos", "aws", "all"])
    ap.add_argument("--days", default="")
    a = ap.parse_args()
    try:
        if a.cmd in ("stn", "all"):
            stn()
        if a.cmd in ("asos", "all"):
            asos()
        if a.cmd in ("aws", "all"):
            aws(parse_days(a.days) if a.days else default_days())
    except Budget as e:
        print("budget:", e, flush=True)
        sys.exit(75)


if __name__ == "__main__":
    main()
