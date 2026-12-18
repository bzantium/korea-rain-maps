"""Real Seoul geometry for the cover: Han River water polygons and major roads from OpenStreetMap
(© OpenStreetMap contributors, ODbL), fetched once with the Overpass API into .cache/osm/river.json:

    [out:json];(way["natural"="water"]["water"="river"](37.33,126.62,37.70,127.36);
                relation["natural"="water"]["water"="river"](37.33,126.62,37.70,127.36);
                way["highway"~"^(motorway|trunk|primary)$"](37.33,126.62,37.70,127.36););out geom;
"""
import json
import os
import pickle

from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import linemerge, polygonize, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, ".cache", "osm", "river.json")
OUT = os.path.join(ROOT, ".cache", "osm", "seoul_geom.pkl")


def _ring(geom):
    return [(p["lon"], p["lat"]) for p in geom]


def load():
    """(water, han, roads): water = all river polygons (MultiPolygon), han = the Han River's own
    polygons, roads = list of (kind, [(lon, lat), ...])."""
    if os.path.exists(OUT):
        return pickle.load(open(OUT, "rb"))
    d = json.load(open(SRC))
    polys, han, roads = [], [], []
    for e in d["elements"]:
        t = e.get("tags", {})
        if "highway" in t:
            roads.append((t["highway"], _ring(e["geometry"])))
            continue
        if e["type"] == "way" and len(e.get("geometry", [])) > 3:
            p = Polygon(_ring(e["geometry"])).buffer(0)
            polys.append(p)
            if t.get("name") == "한강":
                han.append(p)
        elif e["type"] == "relation":
            outer = [LineString(_ring(m["geometry"])) for m in e["members"]
                     if m.get("role") == "outer" and m.get("geometry")]
            inner = [LineString(_ring(m["geometry"])) for m in e["members"]
                     if m.get("role") == "inner" and m.get("geometry")]
            o = unary_union(list(polygonize(linemerge(outer)))) if outer else None
            if o is None or o.is_empty:
                continue
            if inner:
                i = unary_union(list(polygonize(linemerge(inner))))
                o = o.difference(i)
            polys.append(o)
            if t.get("name") == "한강":
                han.append(o)
    water = unary_union(polys)
    han = unary_union(han)
    res = (water, han, roads)
    pickle.dump(res, open(OUT, "wb"))
    return res


if __name__ == "__main__":
    w, h, r = load()
    print(w.geom_type, round(w.area, 5), h.geom_type, round(h.area, 5), h.bounds, len(r))
