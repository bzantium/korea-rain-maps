"""P3: IMERG V07 half-hourly (Early and Final) by OPeNDAP, Korea box, 2022-08-08 11:00-11:30 UTC.

Uses curl --netrc (credentials never read here). Writes results/probe/p3_imerg_hh.json.
"""
import json, os, re, shutil, subprocess, tempfile, time
import numpy as np

HOST = "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3"
LON_I0, LON_I1 = 3055, 3097   # 125.55..129.75
LAT_I0, LAT_I1 = 1230, 1287   # 33.05..38.75
P = {
    "final": ("GPM_3IMERGHH.07", "3B-HHR.MS.MRG.3IMERG.{ymd}-S{hms}-E{hme}.{mmmm}.V07B.HDF5"),
    "early": ("GPM_3IMERGHHE.07", "3B-HHR-E.MS.MRG.3IMERG.{ymd}-S{hms}-E{hme}.{mmmm}.V07B.RT-H5"),
}
d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR")); os.chmod(d, 0o700); jar = os.path.join(d, "c")

def get(url):
    p = subprocess.run(["curl", "-sS", "-L", "-g", "--netrc", "--cookie", jar, "--cookie-jar", jar,
                        "--max-time", "120", "-w", "\n%{http_code}", url], capture_output=True, text=True)
    body, _, code = p.stdout.rpartition("\n")
    return code, body

rep = {}
try:
    for k, (sub, f) in P.items():
        name = f.format(ymd="20220808", hms="110000", hme="112959", mmmm="0660")
        base = f"{HOST}/{sub}/2022/220/{name}"
        t0 = time.time(); code, dds = get(base + ".dds"); t_dds = time.time() - t0
        r = {"file": name, "dds_http": code, "dds_s": round(t_dds, 2),
             "dds_head": re.sub(r"\s+", " ", dds)[:400]}
        if code == "200":
            q = f"{base}.ascii?precipitation[0:1:0][{LON_I0}:1:{LON_I1}][{LAT_I0}:1:{LAT_I1}]"
            t0 = time.time(); code2, txt = get(q); r["box_s"] = round(time.time() - t0, 2)
            r["box_http"] = code2; r["box_bytes"] = len(txt)
            nums = [float(x) for line in txt.splitlines() if line.startswith("[0][")
                    for x in line.split(",")[1:]]
            a = np.array(nums)
            r["n_values"] = int(a.size)
            if a.size:
                a[a < 0] = np.nan
                r["box_max_mmh"] = round(float(np.nanmax(a)), 1)
                # cell nearest 37.5N 127.0E: lon idx 3070 (127.05), lat idx 1275 (37.55)
                g = a.reshape(LON_I1 - LON_I0 + 1, LAT_I1 - LAT_I0 + 1)
                r["cell_37p55_126p95_mmh"] = round(float(g[3069 - LON_I0, 1275 - LAT_I0]), 1)
        rep[k] = r; print(k, r, flush=True)
finally:
    shutil.rmtree(d, ignore_errors=True)
json.dump(rep, open("results/probe/p3_imerg_hh.json", "w"), indent=1)
