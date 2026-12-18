"""Cover candidates, round 3: candidate G (the Han river from above) polished, and photographic
versions of it. No words on any.

Everything that carries meaning is drawn here from real data, never by an image model:
  - the Han River and its tributaries (OSM water polygons, analysis/seoul_geom.py) and major roads
  - the 74 KMA gauges at their real positions, for the hour ending 2022-08-08 21:00 KST, and the
    PARDIG cells for that hour (results/raw/cpu-2026-12-18/e0c_seoul_map.json)
  - each gauge glows by how much rain the map missed there: gauge reading minus the PARDIG value
    of the cell it sits in (Dongjak: 136.5 - 24.1 = 112.4 mm)
  - rain streaks fall as densely as PARDIG says for each cell

The photographic plates (.cache/plates/*.png, made by analysis/cover_plate.py with Vertex AI Gemini)
are background only: city texture, wet light, rain haze.

  H  code only: real river and roads as night city light, rain, gauges glowing by the miss
  I  photo plate seen from straight above (nadir1), the real Han cut into it, same overlay
  J  photo plate made from a layout of the real river and roads (guided1), same overlay
  K  oblique photo plate (south1), gauges projected with an assumed camera and drawn as light
     columns as tall as the miss (positions approximate: the photo's geography is not real)

    uv run python analysis/cover_v3.py   # docs/figures/cover_[hijk].png and docs/figures/covers_v3.png
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seoul_geom import load  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
PLATES = os.path.join(ROOT, ".cache", "plates")
D = json.load(open(os.path.join(ROOT, "results", "raw", "cpu-2026-12-18", "e0c_seoul_map.json")))
G = D["gauges"]
F = D["pardig_nrt"]
LA, LO, MM = np.array(F["lat"]), np.array(F["lon"]), np.array(F["mm"], float)
W, H = 1600, 900
SS = 2                                     # supersampling for drawn layers
LAT0, LAT1 = 37.40, 37.68
SPAN_Y = LAT1 - LAT0
SPAN_X = SPAN_Y * 111.0 / 88.2 * W / H     # same km per pixel both ways
LON0 = 127.013 - SPAN_X / 2
WATER, HAN, ROADS = load()


def xy(lon, lat, s=1):
    """lon/lat -> pixel (x right, y down) in the frame, times s."""
    return ((np.asarray(lon) - LON0) / SPAN_X * W * s, (LAT1 - np.asarray(lat)) / SPAN_Y * H * s)


def cell_of(lon, lat):
    i = int(np.clip(np.round((lon - LO[0]) / 0.1), 0, LO.size - 1))
    j = int(np.clip(np.round((lat - LA[0]) / 0.1), 0, LA.size - 1))
    return j, i


def gauges():
    """(x, y, mm, miss) for every gauge in the frame; miss = gauge minus its PARDIG cell."""
    out = []
    for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
        x, y = xy(b, a)
        if 0 <= x < W and 0 <= y < H:
            j, i = cell_of(b, a)
            out.append((float(x), float(y), float(v), max(float(v) - MM[j, i], 0.0)))
    return out


def rain_field():
    """PARDIG mm for every pixel (nearest cell), 0 outside the map."""
    yy, xx = np.mgrid[0:H, 0:W]
    lon = LON0 + (xx + 0.5) / W * SPAN_X
    lat = LAT1 - (yy + 0.5) / H * SPAN_Y
    i = np.clip(np.round((lon - LO[0]) / 0.1).astype(int), 0, LO.size - 1)
    j = np.clip(np.round((lat - LA[0]) / 0.1).astype(int), 0, LA.size - 1)
    ok = (lon >= LO[0] - 0.05) & (lon <= LO[-1] + 0.05) & (lat >= LA[0] - 0.05) & (lat <= LA[-1] + 0.05)
    return np.where(ok, MM[j, i], 0.0)


def _polys(geom):
    return list(getattr(geom, "geoms", [geom]))


def water_mask():
    im = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(im)
    for p in _polys(WATER):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        dr.polygon(list(zip(*xy(*p.exterior.xy, s=SS))), fill=255)
        for r in p.interiors:
            dr.polygon(list(zip(*xy(*r.xy, s=SS))), fill=0)
    return np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255


def road_layer():
    im = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(im)
    for kind, pts in ROADS:
        x, y = xy(*zip(*pts), s=SS)
        wd, val = {"motorway": (4, 255), "trunk": (3, 220), "primary": (2, 170)}[kind]
        dr.line(list(zip(x, y)), fill=val, width=wd)
    return np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255


def screen(a, b):
    return 1 - (1 - a) * (1 - b)


def blob_layer(points, shape=(H, W)):
    """sum of round gaussian glows: points = (x, y, radius_px, (r, g, b), amplitude)."""
    out = np.zeros((*shape, 3))
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    for x, y, r, col, amp in points:
        x0, x1 = int(max(x - 4 * r, 0)), int(min(x + 4 * r + 1, shape[1]))
        y0, y1 = int(max(y - 4 * r, 0)), int(min(y + 4 * r + 1, shape[0]))
        if x1 <= x0 or y1 <= y0:
            continue
        g = np.exp(-(((xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2) / (2 * r * r)))
        out[y0:y1, x0:x1] += amp * g[..., None] * np.array(col)
    return out


def miss_colour(miss):
    """cool cyan for a small miss, to violet-white for the biggest (112 mm)."""
    t = float(np.clip(miss / 110, 0, 1))
    c0, c1 = np.array([0.35, 0.85, 1.0]), np.array([0.86, 0.55, 1.0])
    return tuple(c0 * (1 - t) + c1 * t)


def gauge_glow(gs):
    pts = []
    for x, y, v, miss in gs:
        if miss > 3:
            r = 5 + 2.6 * math.sqrt(miss)
            pts.append((x, y, r, miss_colour(miss), 0.25 + 0.75 * min(1, miss / 90)))
            pts.append((x, y, r * 0.35, (1, 1, 1), 0.35 * min(1, miss / 60)))
    halo = blob_layer(pts)
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for x, y, v, miss in sorted(gs, key=lambda t: t[3]):
        r = (2.2 + 0.9 * math.sqrt(miss) * 0.35) * SS
        c = tuple(int(255 * k) for k in miss_colour(miss))
        dr.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=(*c, 255),
                   outline=(255, 255, 255, 230), width=SS)
    dots = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255
    return halo, dots


def rain_layer(val, rng, base=0.6, k=26, angle=0.28, lmin=10, lmax=26, alpha=0.42):
    """rain streaks: density per cell from the map (plus a light drizzle everywhere)."""
    im = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(im)
    for j in range(LA.size):
        for i in range(LO.size):
            v = MM[j, i]
            (x0, x1), (y1, y0) = xy([LO[i] - 0.05, LO[i] + 0.05], [LA[j] - 0.05, LA[j] + 0.05])
            x0, x1, y0, y1 = max(x0, -30), min(x1, W + 30), max(y0, -30), min(y1, H + 30)
            if x1 <= x0 or y1 <= y0:
                continue
            area = (x1 - x0) * (y1 - y0) / (255 * 321)
            n = int((v * k + base * k) * area)
            for _ in range(n):
                a, b = rng.uniform(x0, x1), rng.uniform(y0, y1)
                L = rng.uniform(lmin, lmax) * (0.8 + min(v, 40) / 80)
                c = int(255 * rng.uniform(0.45, 1.0))
                dr.line([(a * SS, b * SS), ((a - angle * L) * SS, (b + L) * SS)], fill=c, width=SS)
    lay = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255
    lay = gaussian_filter(lay, 0.5)
    return lay[..., None] * np.array([0.78, 0.86, 1.0]) * alpha


def map_grid():
    """the map's cell edges, faint (the pixels of the AI map)."""
    im = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(im)
    for lo in np.r_[LO - 0.05, LO[-1] + 0.05]:
        x = xy(lo, LAT0, SS)[0]
        y0, y1 = xy(0, [LA[-1] + 0.05, LA[0] - 0.05], SS)[1]
        dr.line([(x, y0), (x, y1)], fill=255, width=SS)
    for la in np.r_[LA - 0.05, LA[-1] + 0.05]:
        y = xy(0, la, SS)[1]
        x0, x1 = xy([LO[0] - 0.05, LO[-1] + 0.05], 0, SS)[0]
        dr.line([(x0, y), (x1, y)], fill=255, width=SS)
    return np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255


def wet_water(img, wmask, lights, rng):
    """the river: dark water, lights from the banks smeared on it, rain rings, a bright bank edge."""
    refl = gaussian_filter(lights, (14, 2.5, 0)) * 1.4
    ripple = gaussian_filter(rng.normal(size=(H, W)), (0.8, 6))
    ripple = np.clip(ripple * 1.8, -1, 1)[..., None]
    water = np.array([0.035, 0.055, 0.09]) + refl * (0.6 + 0.4 * ripple) + 0.025 * np.clip(ripple, 0, 1)
    m = wmask[..., None]
    out = img * (1 - m) + water * m
    edge = np.clip(gaussian_filter(wmask, 1.2) - gaussian_filter(wmask, 3.0), 0, 1)[..., None]
    return out + edge * np.array([0.45, 0.58, 0.75]) * 1.6


def finish(img, val, gs, rng, grid=True, veil_rgb=(0.20, 0.25, 0.34), rain_kw=None):
    """rain veil (heavy cells look hazy), map grid, rain streaks, gauge glows, vignette."""
    t = np.clip(val / 40, 0, 1)[..., None]
    t = gaussian_filter(t, (45, 45, 0))
    img = img * (1 - 0.35 * t) + np.array(veil_rgb) * 0.45 * t
    if grid:
        img = screen(img, map_grid()[..., None] * np.array([0.6, 0.72, 0.9]) * 0.16)
    img = screen(img, rain_layer(val, rng, **(rain_kw or {})))
    halo, dots = gauge_glow(gs)
    img = screen(img, np.clip(halo, 0, 1))
    img = img * (1 - dots[..., 3:]) + dots[..., :3] * dots[..., 3:]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    return np.clip(img * vig[..., None], 0, 1)


def save(img, name):
    p = os.path.join(FIG, f"cover_{name}.png")
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(p, optimize=True)
    return p


def plate(name):
    im = Image.open(os.path.join(PLATES, f"{name}.png")).convert("RGB")
    w, h = im.size
    th = int(w * H / W)                      # crop to 16:9 from the centre, then scale
    top = max((h - th) // 2, 0)
    im = im.crop((0, top, w, top + min(th, h))).resize((W, H), Image.LANCZOS)
    return np.asarray(im, float) / 255


# ---------------------------------------------------------------------------------------- H
def cand_h():
    rng = np.random.default_rng(8)
    val = rain_field()
    wm = water_mask()
    roads = road_layer()
    tex = gaussian_filter(rng.normal(size=(H, W)), 1.2) * 0.012
    land = np.array([0.030, 0.038, 0.058]) + tex[..., None]
    warm = np.array([1.0, 0.66, 0.32])
    lights = gaussian_filter(roads, 0.6)[..., None] * warm * 0.85 + gaussian_filter(roads, 5)[..., None] * warm * 0.45
    # scattered building lights between the roads, denser near them
    near = gaussian_filter(roads, 10)
    dens = np.clip(near * 5, 0.08, 1)
    dots = (rng.random((H, W)) < 0.05 * dens) * rng.uniform(0.15, 0.8, (H, W))
    lights = lights + gaussian_filter(dots, 0.7)[..., None] * np.array([1.0, 0.8, 0.55]) * 1.3
    lights = lights + gaussian_filter(dens, 20)[..., None] * np.array([0.5, 0.33, 0.18]) * 0.22   # city glow
    lights = lights * (1 - wm[..., None])
    img = screen(land, np.clip(lights, 0, 1))
    img = wet_water(img, wm, lights, rng)
    return finish(img, val, gauges(), rng)


# ---------------------------------------------------------------------------------------- I, J
def plate_nadir(name, seed):
    rng = np.random.default_rng(seed)
    val = rain_field()
    wm = water_mask()
    p = plate(name)
    p = p * np.array([0.78, 0.82, 0.95]) * 0.85            # a little cooler and darker under the storm
    lum = p.max(-1, keepdims=True)
    lights = np.clip(lum - 0.45, 0, 1) * p * 2.0             # the plate's bright lights, for reflections
    img = wet_water(p, wm, lights * (1 - wm[..., None]), rng)
    return finish(img, val, gauges(), rng, rain_kw={"alpha": 0.36})


def guide_image(path):
    """a layout of the real river and major roads, for the image model to follow."""
    wm = water_mask()
    roads = road_layer()
    img = np.zeros((H, W, 3)) + 0.08
    img = img * (1 - wm[..., None]) + np.array([0.05, 0.12, 0.30]) * wm[..., None]
    img = screen(img, roads[..., None] * np.array([1.0, 0.7, 0.3]))
    Image.fromarray((img * 255).astype(np.uint8)).save(path)
    return path


# ---------------------------------------------------------------------------------------- K
def plate_south1():
    """south1 with its one flaw removed: a tower wall near the bottom left carries a garbled
    emblem with fake letters (plate pixels x 446-486, y 1300-1345). It is painted over, at the
    plate's own resolution, with the wall colour above and below it plus the wall's own grain."""
    a = np.asarray(Image.open(os.path.join(PLATES, "south1.png")).convert("RGB"), float) / 255
    y0, y1, x0, x1 = 1298, 1348, 444, 488
    top, bot = a[y0 - 4:y0, x0:x1].mean(0), a[y1:y1 + 4, x0:x1].mean(0)   # wall just above and below
    t = np.linspace(0, 1, y1 - y0)[:, None, None]
    fill = top[None] * (1 - t) + bot[None] * t
    fill = gaussian_filter(fill, (0, 1.5, 0))
    grain = a[y1 + 10:y1 + 10 + (y1 - y0), x0:x1] - gaussian_filter(a[y1 + 10:y1 + 10 + (y1 - y0), x0:x1], (2, 2, 0))
    m = np.zeros((y1 - y0, x1 - x0))
    m[3:-3, 3:-3] = 1
    m = gaussian_filter(m, 1.5)[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + (fill + grain) * m
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return np.asarray(im, float) / 255


def rain_streaks(base, rng, n=4200):
    """rain lit by the city, in depth: short faint streaks far away near the horizon, longer and
    thicker ones close to the camera at the bottom, in gusts (a slow noise field thins and
    thickens it), slanting like the plate's own rain (down and to the left) with a little
    jitter, each as bright as the light behind it."""
    gust = gaussian_filter(rng.normal(size=(H // 10, W // 10)), 6)
    gust = (gust - gust.min()) / (gust.max() - gust.min())
    im1 = Image.new("L", (W * SS, H * SS), 0)
    im2 = Image.new("L", (W * SS, H * SS), 0)
    d1, d2 = ImageDraw.Draw(im1), ImageDraw.Draw(im2)
    k = 0
    while k < n:
        x, y = rng.uniform(-60, W + 60), rng.uniform(-40, H)
        g = gust[int(np.clip(y, 0, H - 1)) // 10, int(np.clip(x, 0, W - 1)) // 10]
        sky = y < 290
        if rng.random() > (0.25 + 0.75 * g) * (0.25 if sky else 1.0):
            continue
        k += 1
        dpt = np.clip(y / H, 0, 1)
        L = (8 + 55 * dpt ** 1.4) * rng.uniform(0.7, 1.3)
        sl = 0.22 + rng.normal(0, 0.03)
        c = int(255 * rng.uniform(0.3, 1.0) * (0.55 + 0.45 * g))
        dr, wd = (d2, 2) if dpt > 0.62 and rng.random() < 0.5 else (d1, 1)
        dr.line([(x * SS, y * SS), ((x - sl * L) * SS, (y + L) * SS)], fill=c, width=wd * SS)
    a1 = np.asarray(im1.resize((W, H), Image.LANCZOS), float) / 255
    a2 = np.asarray(im2.resize((W, H), Image.LANCZOS), float) / 255
    lay = gaussian_filter(a1, 0.6) * 0.45 + gaussian_filter(a2, 1.4) * 0.4
    light = gaussian_filter(base.max(-1), 10)
    lit = lay * (0.10 + 1.9 * light)
    return np.clip(lit[..., None] * np.array([0.80, 0.86, 0.95]), 0, 1)


def cand_k2(glints, seed=21):
    rng = np.random.default_rng(seed)
    p = plate_south1()
    p = np.clip((p - 0.02) * 1.04, 0, 1) * np.array([0.92, 0.95, 1.0])
    # rain softens the far city: a little blur and mist that grow toward the horizon
    yy = np.arange(H)[:, None, None]
    far = np.clip((620 - yy) / 330, 0, 1) * (yy > 250)
    p = p * (1 - far * 0.6) + gaussian_filter(p, (1.6, 1.6, 0)) * far * 0.6
    mist = np.array([0.30, 0.34, 0.42])
    p = p * (1 - 0.22 * far) + mist * 0.22 * far
    # lights bloom in the wet air, and bleed down into the wet ground and water below them
    lum = p.max(-1, keepdims=True)
    hot = np.clip(lum - 0.5, 0, 1) * p
    bloom = gaussian_filter(hot, (5, 5, 0)) * 0.9 + gaussian_filter(hot, (22, 22, 0)) * 0.7
    sheen = np.roll(gaussian_filter(hot, (12, 1.5, 0)), 10, axis=0) * 0.7
    img = screen(p, np.clip(bloom + sheen, 0, 1))
    haze = np.exp(-((yy - 300) / 110.0) ** 2) * np.array([0.32, 0.36, 0.44]) * 0.26
    img = screen(img, haze)
    img = screen(img, rain_streaks(p, rng))
    if glints:
        pts = []
        for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
            j, i = cell_of(b, a)
            miss = max(v - MM[j, i], 0.0)
            x, y, z = proj(b, a, 0.0)
            if z < 0.3 or not (0 < x < W and 0 < y < H) or miss < 20:
                continue
            pts.append((x, y, 2.5 + miss / 30, (0.85, 0.92, 1.0), 0.3 + 0.45 * min(1, miss / 110)))
        img = screen(img, np.clip(blob_layer(pts), 0, 1))
    return np.clip(img, 0, 1)


CAM = (126.893, 37.552, 0.55, 120.0, 12.0, 1000.0, 800.0, 502.0)   # fitted by eye to south1


def proj(lon, lat, z_km, cam=CAM):
    lon_c, lat_c, hc, hd, pt, f, cx, cy = cam
    e = (np.asarray(lon) - lon_c) * 88.2
    n = (np.asarray(lat) - lat_c) * 111.0
    h, p = math.radians(hd), math.radians(pt)
    d = e * math.sin(h) + n * math.cos(h)
    r = e * math.cos(h) - n * math.sin(h)
    u = np.asarray(z_km) - hc
    zc = d * math.cos(p) - u * math.sin(p)
    yc = -d * math.sin(p) - u * math.cos(p)
    return cx + f * r / zc, cy + f * yc / zc, zc


def cand_k(name="south1"):
    p = plate(name) * np.array([0.85, 0.88, 0.98])
    if name == "south1":
        p = plate_south1() * np.array([0.85, 0.88, 0.98])
    cols = []
    for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
        j, i = cell_of(b, a)
        miss = max(v - MM[j, i], 0.0)
        x0, y0, z = proj(b, a, 0.0)
        if z < 0.3 or not (-20 < x0 < W + 20 and 0 < y0 < H):
            continue
        x1, y1, _ = proj(b, a, miss * 0.022)                 # a column as tall as the miss (22 m per mm)
        cols.append((z, x0, y0, y1, v, miss))
    glow = np.zeros((H, W, 3))
    core = np.zeros((H, W, 3))
    yy = np.arange(H)[:, None]
    for z, x0, y0, y1, v, miss in sorted(cols, key=lambda t: -t[0]):
        c = np.array(miss_colour(miss))
        w = max(1.8, 22.0 / z)
        xs = np.arange(W)[None, :]
        prof = np.exp(-((xs - x0) ** 2) / (2 * w * w))
        span = (yy <= y0) & (yy >= y1)
        fade = np.clip((yy - y1) / max(y0 - y1, 1), 0, 1) ** 0.6
        a = 0.35 + 0.9 * min(1, miss / 90)
        core += (span * fade * prof)[..., None] * c * a
        glow += blob_layer([(x0, y0, 3 + 30 / z + miss / 12, tuple(c), 0.5 * a)])
    glow = gaussian_filter(glow, (0, 0, 0))
    halo = gaussian_filter(core, (6, 6, 0)) * 1.6
    img = screen(p, np.clip(glow, 0, 1))
    img = screen(img, np.clip(halo, 0, 1))
    img = screen(img, np.clip(core * 1.3, 0, 1))
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------------------------------- R
# r1: a natural, low-contrast plate (see docs/brief.md for the prompt). Three spots in it carry
# fake writing or a sign; each is painted over at the plate's own resolution.
R1_PATCHES = [(66, 118, 988, 1034),     # a facade logo with fake letters (left, x0, x1, y0, y1)
              (1998, 2030, 688, 712),   # small fake letters on a tower (right, in the mist)
              (2280, 2312, 940, 958)]   # a green road sign above the expressway (right)


def paint_over(a, x0, x1, y0, y1):
    """fill a box with the colours just above and below it plus the image's own grain."""
    top, bot = a[y0 - 4:y0, x0:x1].mean(0), a[y1:y1 + 4, x0:x1].mean(0)
    t = np.linspace(0, 1, y1 - y0)[:, None, None]
    fill = gaussian_filter(top[None] * (1 - t) + bot[None] * t, (0, 1.5, 0))
    src = a[y1 + 8:y1 + 8 + (y1 - y0), x0:x1]
    grain = src - gaussian_filter(src, (2, 2, 0))
    m = np.zeros((y1 - y0, x1 - x0))
    m[3:-3, 3:-3] = 1
    m = gaussian_filter(m, 1.5)[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + (fill + grain) * m


def plate_r1():
    a = np.asarray(Image.open(os.path.join(PLATES, "r1.png")).convert("RGB"), float) / 255
    for box in R1_PATCHES:
        paint_over(a, *box)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return np.asarray(im, float) / 255


def cand_r(seed=4):
    """light touches only: soft veils of rain drifting across the far city and the sky, a faint
    bloom on the lights, and sparse fine streaks close to the camera that fade with distance."""
    rng = np.random.default_rng(seed)
    p = plate_r1()
    yy = np.arange(H)[:, None]
    # veils: noise stretched along the rain's slant (made wider than the frame, then sheared
    # and cropped, so nothing wraps), hanging from the cloud base and fading by the horizon,
    # thicker in a few drifting shafts than elsewhere
    pad = int(0.22 * H) + 2
    n = gaussian_filter(rng.normal(size=(H, W + pad)), (70, 10))
    sh = np.stack([n[y, pad - int(0.22 * y): pad - int(0.22 * y) + W] for y in range(H)])
    sh = (sh - sh.min()) / (sh.max() - sh.min())
    shafts = gaussian_filter(rng.normal(size=(1, W)), (0, 140))
    shafts = np.clip((shafts - shafts.min()) / (shafts.max() - shafts.min()) * 1.4 - 0.3, 0, 1)
    band = np.clip((yy - 120) / 120, 0, 1) * np.clip((470 - yy) / 120, 0, 1)
    veil = np.clip(sh * 1.5 - 0.5, 0, 1) * band * (0.25 + 0.75 * shafts)
    img = screen(p, veil[..., None] * np.array([0.42, 0.40, 0.38]) * 0.28)
    lum = img.max(-1, keepdims=True)
    hot = np.clip(lum - 0.55, 0, 1) * img
    img = screen(img, np.clip(gaussian_filter(hot, (6, 6, 0)) * 0.6, 0, 1))
    # sparse fine streaks, only in the near half, longer and brighter toward the bottom
    im = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(im)
    for _ in range(900):
        x, y = rng.uniform(-40, W + 40), rng.uniform(380, H)
        d = (y - 380) / (H - 380)
        L = (6 + 40 * d ** 1.3) * rng.uniform(0.6, 1.3)
        sl = 0.22 + rng.normal(0, 0.04)
        dr.line([(x * SS, y * SS), ((x - sl * L) * SS, (y + L) * SS)], fill=int(255 * rng.uniform(0.3, 1) * d),
                width=SS)
    st = gaussian_filter(np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255, 0.8)
    light = gaussian_filter(p.max(-1), 12)
    img = screen(img, np.clip((st * (0.05 + 0.9 * light))[..., None] * np.array([0.85, 0.85, 0.82]) * 0.5, 0, 1))
    return np.clip(img, 0, 1)


def contact(paths, out):
    full = [Image.open(p).convert("RGB") for p in paths]
    gap, cols = 24, 2
    rows = math.ceil(len(full) / cols)
    tw, th = 360, 203
    width = cols * W + (cols + 1) * gap
    height = rows * (H + gap) + gap + th + 2 * gap
    sheet = Image.new("RGB", (width, height), (128, 128, 128))
    for n, im in enumerate(full):
        r, c = divmod(n, cols)
        sheet.paste(im, (gap + c * (W + gap), gap + r * (H + gap)))
    y = rows * (H + gap) + gap
    for n, im in enumerate(full):
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + n * (tw + gap), y))
    sheet.save(out, optimize=True)
    return out


if __name__ == "__main__":
    which = sys.argv[1:] or ["h", "i", "j", "k"]
    if "guide" in which:
        print(guide_image(os.path.join(PLATES, "guide_layout.png")))
        sys.exit()
    for n in which:
        if n == "h":
            print(save(cand_h(), "h"))
        if n == "i":
            print(save(plate_nadir("nadir1", 9), "i"))
        if n == "j" and os.path.exists(os.path.join(PLATES, "guided1.png")):
            print(save(plate_nadir("guided1", 10), "j"))
        if n == "k":
            print(save(cand_k(), "k"))
        if n == "r":
            print(save(cand_r(), "r1"))
            print(save(plate_r1(), "r1_bare"))   # the plate alone, signs painted over
            sys.exit()
        if n == "k2":
            print(save(cand_k2(False), "k2a"))
            print(save(cand_k2(True), "k2b"))
            sys.exit()
    paths = [os.path.join(FIG, f"cover_{n}.png") for n in "hijk" if os.path.exists(os.path.join(FIG, f"cover_{n}.png"))]
    paths.append(os.path.join(FIG, "cover_g.png"))
    print(contact(paths, os.path.join(FIG, "covers_v3.png")))
