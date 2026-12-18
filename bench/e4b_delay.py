"""E4b: publishing delay of every live hour, from the servers' own timestamps (round E2, E2-1).

E4 samples "how old is the newest frame" a few times a day; that mixes the delay with the wait
for the next batch and, with a handful of samples, says little. Both servers stamp each file:

  PARDIG NRT  gs://pardig_1/NRT/zarr/2026_to_present/<valid>/ objects carry timeCreated. Frames
              before 2026-10-23 were backfilled on 2026-10-22, so only later frames are live.
  IMERG Early https://gpm1.gesdisc.eosdis.nasa.gov/data/GPM_L3/GPM_3IMERGHHE.07/<yyyy>/<doy>/
              lists each half-hour file with its modification time (UTC).

An hour (UTC hour-end H) is usable when its last part exists: PARDIG's frame at H:00 (with
H-0:45, -0:30, -0:15), IMERG's half-hour starting H-0:30 (with H-1:00). Delay = that time - H.
Saved: per-hour delays (for E3's resampling) and their quantiles. Off-season (Oct-Dec) only.
"""
import datetime as dt
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import gcsfs
import numpy as np

import harness

START = dt.datetime(2026, 10, 23, tzinfo=dt.timezone.utc)
fs = gcsfs.GCSFileSystem(token="anon")
PREF = "pardig_1/NRT/zarr/2026_to_present/"


def frame_created(path):
    objs = [i for i in fs.ls(path, detail=True) if i["type"] == "file"]
    if not objs:
        return None
    tc = max(o["timeCreated"] for o in objs)     # the frame is complete when its last file lands
    return dt.datetime.fromisoformat(tc.replace("Z", "+00:00"))


frames = [p for p in fs.ls(PREF) if re.search(r"/\d{8}T\d{6}$", p)]
frames = {dt.datetime.strptime(p.rsplit("/", 1)[-1], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc): p
          for p in frames}
live = sorted(t for t in frames if t >= START)
with ThreadPoolExecutor(8) as ex:
    created = dict(zip(live, ex.map(lambda t: frame_created(frames[t]), live)))

p_hours = {}
for t in live:
    if t.minute == 0:
        parts = [t - dt.timedelta(minutes=m) for m in (45, 30, 15, 0)]
        if all(created.get(x) for x in parts):
            p_hours[t] = max(created[x] for x in parts)
p_delay = {t: (c - t).total_seconds() / 3600 for t, c in p_hours.items()}
# The first live week (2026-10-23 to 10-29, 150 hours) was created in one batch about 7.7 days
# late, the tail of the backfill rather than live running (round E2): a leading run of hours
# more than 24 h late is reported separately and left out of the live distribution.
lead_run = []
for t in sorted(p_delay):
    if p_delay[t] > 24:
        lead_run.append(t)
    else:
        break
p_delay_all = dict(p_delay)
for t in lead_run:
    del p_delay[t]

i_files = {}
day = START
now = dt.datetime.now(dt.timezone.utc)
while day < now:
    url = (f"https://gpm1.gesdisc.eosdis.nasa.gov/data/GPM_L3/GPM_3IMERGHHE.07/"
           f"{day:%Y}/{day.timetuple().tm_yday:03d}/")
    html = subprocess.run(["curl", "-sS", "--max-time", "60", url], capture_output=True, text=True).stdout
    for d8, s6, mod in re.findall(r"3IMERG\.(\d{8})-S(\d{6})-E\d{6}[^\"]*\.HDF5\">[^<]*</a></td><td[^>]*>([\d-]+ [\d:]+)", html):
        start = dt.datetime.strptime(d8 + s6, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
        i_files[start] = dt.datetime.strptime(mod, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
    day += dt.timedelta(days=1)
i_delay = {}
for s in i_files:
    if s.minute == 30 and (s - dt.timedelta(minutes=30)) in i_files:
        h = s + dt.timedelta(minutes=30)
        i_delay[h] = (max(i_files[s], i_files[s - dt.timedelta(minutes=30)]) - h).total_seconds() / 3600


def q(v):
    v = np.array(sorted(v))
    return {"n": int(v.size), "min": float(v.min()), "p10": float(np.percentile(v, 10)),
            "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "max": float(v.max()),
            "mean": float(v.mean())}


i_delay = {t: v for t, v in i_delay.items() if t >= min(p_delay)}   # same window for both
common = sorted(set(p_delay) & set(i_delay))
diff = [p_delay[t] - i_delay[t] for t in common]
res = {"window_utc": [min(p_delay).isoformat(), max(p_delay).isoformat()],
       "pardig_leading_late_run": {"hours": len(lead_run),
                                   "from": lead_run[0].isoformat() if lead_run else None,
                                   "to": lead_run[-1].isoformat() if lead_run else None,
                                   "delay_h_range": [round(min(p_delay_all[t] for t in lead_run), 2),
                                                     round(max(p_delay_all[t] for t in lead_run), 2)] if lead_run else None},
       "pardig_share_over_8h": float(np.mean(np.array(list(p_delay.values())) > 8)),
       "pardig_nrt": q(p_delay.values()), "imerg_early": q(i_delay.values()),
       "pardig_minus_early_same_hour": q(diff),
       "pardig_batches_distinct_create_minutes": len({c.replace(second=0, microsecond=0) for c in created.values() if c}),
       "per_hour": {"pardig_nrt": [round(v, 3) for v in p_delay.values()],
                    "imerg_early": [round(v, 3) for v in i_delay.values()]}}
print({k: v for k, v in res.items() if k != "per_hour"})
harness.save("e4b_delay", res, run={"window_start": START.date().isoformat()})
