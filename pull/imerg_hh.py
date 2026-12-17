"""NASA IMERG V07 half-hourly (Early and Final), Korea box, by OPeNDAP hyperslab.

One request per half-hour file returns the Korea box (43 lon x 58 lat, about 11 KB). A UTC day is
48 files; results are cached one .npy per product and UTC day under .cache/imerg/, so the pull is
resumable and a crash loses at most the days in flight.

Credentials: curl is handed --netrc and a cookie jar in a 0700 scratch directory, which is
removed at exit. Nothing here reads, prints or copies credentials (pattern from the landslide repo).

Index order is precipitation[time][lon][lat] (longitude first); units mm/h (a half-hour mean
rate). Korea indices are checked against the file's own axes on the first call.

Usage: python pull/imerg_hh.py --product early|final [--days 2022-08-08,...] [--threads 6]
"""
import argparse
import concurrent.futures as cf
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, jjas_days  # noqa: E402

HOSTS = ["https://gpm2.gesdisc.eosdis.nasa.gov/opendap/GPM_L3",
         "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3"]
PRODUCTS = {"final": ("GPM_3IMERGHH.07", "3B-HHR.MS.MRG.3IMERG"),
            "early": ("GPM_3IMERGHHE.07", "3B-HHR-E.MS.MRG.3IMERG")}
LON_I0, LON_I1 = 3055, 3097   # 125.55 .. 129.75 (cell centres)
LAT_I0, LAT_I1 = 1230, 1287   # 33.05 .. 38.75
NLON, NLAT = LON_I1 - LON_I0 + 1, LAT_I1 - LAT_I0 + 1


def fname(prefix, day, k):
    s = pd.Timestamp(day) + pd.Timedelta(minutes=30 * k)
    e = s + pd.Timedelta(minutes=29, seconds=59)
    return f"{prefix}.{s:%Y%m%d}-S{s:%H%M%S}-E{e:%H%M%S}.{30 * k:04d}.V07B.HDF5"


def parse_ascii(text, n):
    nums = []
    for line in text.splitlines():
        if not line.startswith("precipitation[") and not re.match(r"^(lon|lat)", line):
            if "," not in line or line.startswith("Dataset"):
                continue
        parts = line.split(",")
        if parts[0].startswith(("precipitation[", "lon", "lat")):
            parts = parts[1:]
        for t in parts:
            t = t.strip()
            if re.fullmatch(r"[-+0-9.eE]+", t or ""):
                nums.append(float(t))
    a = np.array(nums[-n:], dtype=np.float32)
    if a.size != n:
        raise ValueError(f"expected {n} values, got {a.size}")
    return a


class Session:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="imerg-", dir=os.environ.get("TMPDIR"))
        os.chmod(self.dir, 0o700)
        self.local = threading.local()

    def jar(self):
        if not hasattr(self.local, "jar"):
            self.local.jar = os.path.join(self.dir, f"c{threading.get_ident()}")
        return self.local.jar

    def get(self, url, retries=6):
        j = self.jar()
        cmd = ["curl", "-sS", "-L", "-g", "--netrc", "--cookie", j, "--cookie-jar", j,
               "--max-time", "120", "-w", "\n%{http_code}"]
        for i in range(retries):
            p = subprocess.run(cmd + [url], capture_output=True, text=True)
            body, _, code = p.stdout.rpartition("\n")
            if p.returncode == 0 and code == "200" and body:
                return body
            if p.returncode == 0 and code == "404":
                # not in the archive: a fact about the data, fail once
                raise FileNotFoundError(url.split("?")[0].rsplit("/", 1)[-1])
            # 5xx and throttling (503/429) and connection errors: back off and retry
            time.sleep(min(60, 3 * 2 ** i))
        # never echo curl's stderr: a redirect URL can carry a token
        raise RuntimeError(f"failed after {retries} tries: {url.split('?')[0].rsplit('/', 1)[-1]}")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def pick_host(s, sub, prefix):
    d = pd.Timestamp("2022-08-08")
    for h in HOSTS:
        base = f"{h}/{sub}/{d:%Y}/{d.day_of_year:03d}/{fname(prefix, d, 22)}"
        try:
            lon = parse_ascii(s.get(f"{base}.ascii?lon[{LON_I0}:1:{LON_I1}]", retries=2), NLON)
            lat = parse_ascii(s.get(f"{base}.ascii?lat[{LAT_I0}:1:{LAT_I1}]", retries=2), NLAT)
        except Exception as e:  # noqa: BLE001
            print(f"host {h.split('/')[2]} unusable: {type(e).__name__}", flush=True)
            continue
        assert abs(lon[0] - 125.55) < 0.01 and abs(lon[-1] - 129.75) < 0.01, (lon[0], lon[-1])
        assert abs(lat[0] - 33.05) < 0.01 and abs(lat[-1] - 38.75) < 0.01, (lat[0], lat[-1])
        print(f"host {h.split('/')[2]}: axes checked", flush=True)
        return h
    raise RuntimeError("no GES DISC host answered")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", required=True, choices=sorted(PRODUCTS))
    ap.add_argument("--days", default="", help="comma list; default JJAS 2021-2025, held-out years first")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--years", default="", help="restrict the default day list, e.g. 2024,2025")
    a = ap.parse_args(argv)
    sub, prefix = PRODUCTS[a.product]
    out = CACHE / "imerg" / a.product
    out.mkdir(parents=True, exist_ok=True)
    if a.days:
        days = [pd.Timestamp(d) for d in a.days.split(",")]
    else:
        # UTC days: a KST JJAS hour can fall on 05-31 UTC, so pull one day either side.
        ds = jjas_days()
        extra = [pd.Timestamp(f"{y}-05-31") for y in range(2021, 2026)] + \
                [pd.Timestamp(f"{y}-10-01") for y in range(2021, 2026)]
        ds = sorted(set(ds + extra), key=lambda d: (d.year < 2024, d))  # 2024-2025 first
        if a.years:
            ds = [d for d in ds if d.year in {int(y) for y in a.years.split(",")}]
        days = [pd.Timestamp("2022-08-08")] + [d for d in ds if d != pd.Timestamp("2022-08-08")]
    # a file cut short by a crash (seen once after a PC restart) is pulled again
    todo = [d for d in days if not (out / f"{d:%Y%m%d}.npy").exists()
            or (out / f"{d:%Y%m%d}.npy").stat().st_size < 400_000]
    print(f"{a.product}: {len(days)} days, {len(todo)} to pull", flush=True)
    s = Session()
    t0 = time.time()
    missing = []
    try:
        host = pick_host(s, sub, prefix)

        def one(day, k):
            base = f"{host}/{sub}/{day:%Y}/{day.day_of_year:03d}/{fname(prefix, day, k)}"
            q = f"{base}.ascii?precipitation[0:1:0][{LON_I0}:1:{LON_I1}][{LAT_I0}:1:{LAT_I1}]"
            try:
                v = parse_ascii(s.get(q), NLON * NLAT).reshape(NLON, NLAT).T  # -> (lat, lon)
            except FileNotFoundError:
                return k, None
            v[v < 0] = np.nan
            return k, v

        with cf.ThreadPoolExecutor(a.threads) as ex:
            for i, day in enumerate(todo):
                arr = np.full((48, NLAT, NLON), np.nan, dtype=np.float32)
                for k, v in ex.map(lambda k: one(day, k), range(48)):
                    if v is None:
                        missing.append(f"{day:%Y%m%d}-{k:02d}")
                    else:
                        arr[k] = v
                tmp = out / f".{day:%Y%m%d}.npy"
                np.save(tmp, arr)
                os.replace(tmp, out / f"{day:%Y%m%d}.npy")
                if i % 10 == 0:
                    el = time.time() - t0
                    print(f"{day.date()} done {i + 1}/{len(todo)} {el / 60:.1f} min "
                          f"({el / (i + 1):.0f} s/day), missing slots {len(missing)}", flush=True)
    finally:
        s.close()
    (out / "missing.txt").write_text("\n".join(missing) + "\n")
    print(f"done in {(time.time() - t0) / 60:.1f} min, missing slots {len(missing)}", flush=True)


if __name__ == "__main__":
    main()
