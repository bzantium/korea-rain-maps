"""Upstream catchments of water-level stations from HydroBASINS level 12 (Lehner and Grill 2013).

The station's basin is the level-12 unit within 3 km of the station whose upstream area
(UP_AREA) is closest to the area WAMIS gives for the station (bsnara, km2); its catchment is that
unit plus every unit whose NEXT_DOWN chain reaches it. Cells of each product grid whose centres
fall inside the catchment are averaged for basin-mean rain.
HydroSHEDS licence: free use with attribution (cached in .cache/hydrobasins, not committed).
"""
from __future__ import annotations

import functools
import os
import sys

import numpy as np
import shapefile
from shapely import contains_xy
from shapely.geometry import Point, shape
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pull"))
from common import CACHE  # noqa: E402

SHP = CACHE / "hydrobasins" / "hybas_as_lev12_v1c.shp"
BBOX = (124.5, 33.0, 131.0, 39.5)


@functools.lru_cache(1)
def units():
    r = shapefile.Reader(str(SHP))
    names = [f[0] for f in r.fields[1:]]
    out = {}
    for sr in r.iterShapeRecords(bbox=BBOX):
        rec = dict(zip(names, sr.record))
        out[rec["HYBAS_ID"]] = (rec["NEXT_DOWN"], rec["UP_AREA"], shape(sr.shape.__geo_interface__))
    return out


@functools.lru_cache(1)
def upstream_index():
    up = {}
    for hid, (nd, _, _) in units().items():
        up.setdefault(nd, []).append(hid)
    return up


def catchment(lat, lon, area_km2, search_km=3.0):
    u = units()
    p = Point(lon, lat)
    deg = search_km / 111.0
    cands = [(hid, v) for hid, v in u.items() if v[2].distance(p) <= deg]
    if not cands:
        return None
    if area_km2 and area_km2 > 0:
        hid = min(cands, key=lambda kv: abs(np.log(max(kv[1][1], 1e-3) / area_km2)))[0]
    else:
        hid = min(cands, key=lambda kv: kv[1][2].distance(p))[0]
    ups, stack = set(), [hid]
    idx = upstream_index()
    while stack:
        h = stack.pop()
        if h in ups:
            continue
        ups.add(h)
        stack.extend(idx.get(h, []))
    geom = unary_union([u[h][2] for h in ups])
    return {"hybas_id": int(hid), "up_area_km2": float(u[hid][1]), "n_units": len(ups), "geom": geom}


def cells_inside(geom, lats, lons):
    """Boolean (lat, lon) mask of grid-cell centres inside geom."""
    LO, LA = np.meshgrid(lons, lats)
    return contains_xy(geom, LO, LA)
