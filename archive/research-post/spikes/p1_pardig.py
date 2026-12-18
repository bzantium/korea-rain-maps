"""P1: PARDIG LR and NRT stores over Korea: metadata, one Seoul tile read, live frame age.

Anonymous reads only. Writes results/probe/p1_pardig.json.
"""
import json, time, datetime as dt
import numpy as np, xarray as xr, gcsfs

OUT = "results/probe/p1_pardig.json"
STORES = {
    "nrt_ts": "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr",
    "lr_ts": "gs://pardig_1/LR/zarr_rechunked_as_timeseries/1999_to_2023/predictions.zarr",
}
SEOUL = (37.5, 127.0)  # tile containing KMA ASOS 108 (37.571, 126.966)
rep = {}
for k, url in STORES.items():
    t0 = time.time()
    ds = xr.open_zarr(url, storage_options={"token": "anon"}, consolidated=True)
    r = {"open_s": round(time.time() - t0, 2), "vars": list(ds.data_vars),
         "dims": {d: int(n) for d, n in ds.sizes.items()},
         "time0": str(ds.time.values[0]), "time1": str(ds.time.values[-1]),
         "lat_first": float(ds.latitude[0]), "lon_first": float(ds.longitude[0]),
         "attrs": {a: str(v)[:200] for a, v in ds.attrs.items()}}
    v = ds["precipitation"]
    r["var_attrs"] = {a: str(x)[:200] for a, x in v.attrs.items()}
    r["chunks"] = [list(c)[:2] for c in v.chunks] if v.chunks else None
    # nearest cell to Seoul ASOS, whole record
    t0 = time.time()
    s = v.sel(latitude=37.6, longitude=127.0, method="nearest").values * 1000.0  # mm/h
    r["seoul_read_s"] = round(time.time() - t0, 2)
    r["seoul_cell"] = [float(v.latitude.sel(latitude=37.6, method="nearest")),
                       float(v.longitude.sel(longitude=127.0, method="nearest"))]
    r["seoul_n"] = int(s.size); r["seoul_nan"] = int(np.isnan(s).sum())
    r["seoul_max_mmh"] = float(np.nanmax(s))
    for th in (0.1, 1, 10, 30):
        r[f"seoul_frac_ge_{th}"] = float(np.nanmean(s >= th))
    # 2022-08-08 Seoul (Gangnam) storm: KMA Seoul ASOS 141.5 mm/h at Dongjak AWS; hourly max of cell
    tt = ds.time.values
    sel = (tt >= np.datetime64("2022-08-08T09:00")) & (tt < np.datetime64("2022-08-08T15:00"))
    if sel.any():
        q = s[sel]
        hourly = q[: q.size // 4 * 4].reshape(-1, 4).mean(1)
        r["seoul_2022_08_08_hourly_mm_09to15utc"] = [round(float(x), 1) for x in hourly]
    rep[k] = r
    print(k, json.dumps(r)[:600], flush=True)

# live NRT: newest folder and its age
fs = gcsfs.GCSFileSystem(token="anon")
now = dt.datetime.now(dt.timezone.utc)
day = now.strftime("%Y%m%d")
names = sorted(p.rsplit("/", 1)[-1] for p in fs.ls(f"pardig_1/NRT/zarr/2026_to_present/", detail=False)
               if p.rsplit("/", 1)[-1].startswith(day[:6]))
newest = names[-1]
vt = dt.datetime.strptime(newest, "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)
rep["nrt_live"] = {"checked_utc": now.isoformat(timespec="seconds"), "newest_valid": newest,
                   "age_h": round((now - vt).total_seconds() / 3600, 2), "n_this_month": len(names)}
print(rep["nrt_live"])
json.dump(rep, open(OUT, "w"), indent=1)
