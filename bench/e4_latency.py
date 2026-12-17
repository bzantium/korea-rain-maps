"""E4: how fresh is each live map right now? One sample per run; run it several times a day.

PARDIG NRT: newest folder in gs://pardig_1/NRT/zarr/2026_to_present/ (valid time of the frame).
IMERG Early: newest half-hour file on GES DISC (end of the half-hour). Ages are hours before now.
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import tempfile

import gcsfs

import harness

now = dt.datetime.now(dt.timezone.utc)
fs = gcsfs.GCSFileSystem(token="anon")
names = []
for back in (0, 1):
    d = now - dt.timedelta(days=back)
    pref = d.strftime("%Y%m%d")
    names += [p.rsplit("/", 1)[-1] for p in fs.glob(f"pardig_1/NRT/zarr/2026_to_present/{pref}T*")]
pv = dt.datetime.strptime(max(names), "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)

tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.chmod(tmp, 0o700)
jar = os.path.join(tmp, "c")
newest = None
try:
    for back in (0, 1):
        d = now - dt.timedelta(days=back)
        url = (f"https://gpm2.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGHHE.07/"
               f"{d:%Y}/{d.timetuple().tm_yday:03d}/contents.html")
        p = subprocess.run(["curl", "-sS", "-L", "--netrc", "--cookie", jar, "--cookie-jar", jar,
                            "--max-time", "60", url], capture_output=True, text=True)
        m = re.findall(r"3IMERG\.(\d{8})-S\d{6}-E(\d{6})", p.stdout)
        if m:
            newest = max(dt.datetime.strptime(a + b, "%Y%m%d%H%M%S") for a, b in m)
            newest = (newest + dt.timedelta(seconds=1)).replace(tzinfo=dt.timezone.utc)
            break
finally:
    shutil.rmtree(tmp, ignore_errors=True)
res = {"checked_utc": now.isoformat(timespec="seconds"),
       "pardig_newest_valid": pv.isoformat(), "pardig_age_h": round((now - pv).total_seconds() / 3600, 2),
       "imerg_early_newest_end": newest.isoformat() if newest else None,
       "imerg_early_age_h": round((now - newest).total_seconds() / 3600, 2) if newest else None}
print(res)
harness.save(f"e4_latency_{now:%Y%m%dT%H%M}", res, run={"sample": now.strftime("%Y%m%dT%H%M")})
