"""Cover candidates, round 2: covers that read as rain at a glance. No words on any.

All three draw the real Seoul hour (2022-08-08, hour ending 21:00 KST;
results/raw/cpu-2026-12-18/e0c_seoul_map.json) at night, rain in radar colours (the same scale for
map cells and gauges, so a gauge hotter than the cell above it is rain the map missed):

  E  street view: PARDIG's cells as a glowing ceiling of radar pixels over a wet Seoul street grid,
     rain falling from each cell as thick as the cell says, the 74 KMA gauges as glass cylinders
     standing at their real places, each filled to its own reading
  F  one gauge in the downpour: the pixel above it and its neighbours (the real row through the
     gauge), rain falling through them; the Dongjak gauge (136.5 mm) beside a square glass "pixel"
     that collected what PARDIG says fell (24.1 mm) and a fainter one for IMERG Final (7.9 mm)
  G  the Han river from above in the storm: city blocks, the river, rain streaks coloured by
     PARDIG's cells, every gauge a light in its own colour, glowing brighter the more the map missed

    uv run python analysis/cover_v2.py   # docs/figures/cover_[efg].png and docs/figures/covers_v2.png
"""
import io
import json
import math
import os

import numpy as np
from matplotlib.pyplot import close as plt_close
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Ellipse, Polygon, Rectangle
from PIL import Image
from scipy.ndimage import gaussian_filter

import plotkit as pk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
D = json.load(open(os.path.join(ROOT, "results", "raw", "cpu-2026-12-18", "e0c_seoul_map.json")))
G = D["gauges"]
HOT = int(np.argmax(G["mm"]))   # the Dongjak gauge, 136.5 mm

# a weather-radar scale (mm/h): sky blue, blue, green, yellow, orange, red, magenta, violet
_MM = [0, 1, 4, 10, 20, 30, 50, 80, 140]
_COL = ["#2a6fb0", "#4fc3f7", "#2f7ff0", "#22c55e", "#e9e51a", "#ff9f1a", "#ff3b30", "#e026c8", "#b06cff"]
_RGB = np.array([[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] for c in _COL])
NIGHT = "#0a0f1a"


def rc(mm):
    """radar colour (r, g, b) for a rain amount in mm."""
    mm = float(np.clip(mm, 0, 140))
    return tuple(float(np.interp(mm, _MM, _RGB[:, i])) for i in range(3))


def mix(c, w, t):
    return tuple(a * (1 - t) + b * t for a, b in zip(c, w))


def canvas():
    sur = pk.Surface("rain", NIGHT, "#eef2f8", "#9fb0c8", "#1c2638", "#e026c8", "#22c55e") \
        if hasattr(pk, "Surface") else "night"
    try:
        fig, ax, s = pk.cover_canvas(sur)
    except Exception:
        fig, ax, s = pk.cover_canvas("night")
    return fig, ax


def to_array(fig):
    buf = io.BytesIO()
    fig.savefig(buf, dpi=200, facecolor=fig.get_facecolor(), format="png")
    buf.seek(0)
    return np.asarray(Image.open(buf).convert("RGB"), float) / 255


def put_raster(ax, img, z=0, alpha=1.0):
    ax.imshow(np.clip(img, 0, 1), extent=(0, 160, 0, 90), origin="upper", zorder=z, alpha=alpha,
              interpolation="bilinear", aspect="auto")


def glow_layer(ax, img, z, gain=1.0):
    """draw an additive glow raster (black = nothing) as an RGBA layer over what is below."""
    a = np.clip(img.max(-1) * gain, 0, 1)
    rgb = np.clip(img / np.maximum(img.max(-1, keepdims=True), 1e-6), 0, 1)
    ax.imshow(np.dstack([rgb, a]), extent=(0, 160, 0, 90), origin="upper", zorder=z,
              interpolation="bilinear", aspect="auto")


def grad(top, bottom, h=900, w=1600):
    t = np.linspace(0, 1, h)[:, None, None]
    return np.broadcast_to(np.array(top) * (1 - t) + np.array(bottom) * t, (h, w, 3)).copy()


def blob(img, x, y, rx, ry, col, amp):
    """add a soft gaussian glow at frame (x, y) (units 0..160, 0..90)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    px, py = x * w / 160, (90 - y) * h / 90
    g = np.exp(-(((xx - px) / (rx * w / 160)) ** 2 + ((yy - py) / (ry * h / 90)) ** 2))
    img += amp * g[..., None] * np.array(col)


def hex_(c):
    return "#" + "".join(f"{round(v * 255):02x}" for v in np.clip(c, 0, 1))


# ------------------------------------------------------------------ E: street view under the map
def cand_e():
    rng = np.random.default_rng(3)
    f = D["pardig_nrt"]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    # ground box: lon/lat -> (u, v) in [0, 1]; camera looks north from south of the box
    lon0, lon1, lat0, lat1 = lo[0] - 0.05, lo[-1] + 0.05, 37.33, 37.75
    HZ, HC, Y0, DD, WD, F = 50.0, 1.0, 1.05, 2.6, 3.2, 54.0

    def P(u, v, z):
        Y = Y0 + v * DD
        return 80 + F * (u - 0.5) * WD / Y, HZ - F * (HC - z) / Y, Y

    uv = lambda lon, lat: ((lon - lon0) / (lon1 - lon0), (lat - lat0) / (lat1 - lat0))  # noqa: E731
    ZC = 1.55     # height of the map's ceiling

    # background: storm sky lit from below, dark wet street
    bg = grad((0.05, 0.07, 0.12), (0.02, 0.03, 0.05))
    blob(bg, 80, HZ + 6, 70, 14, (0.10, 0.16, 0.22), 1.0)
    # reflections of the ceiling cells on the wet ground (mirror about the ground: z -> -z)
    ref = np.zeros_like(bg)
    fig_r, ax_r = canvas()
    ax_r.set_facecolor("black")
    fig_r.patch.set_facecolor("black")
    cells = []
    for j in range(la.size):
        for i in range(lo.size):
            a0, b0 = uv(lo[i] - 0.05, la[j] - 0.05)
            a1, b1 = uv(lo[i] + 0.05, la[j] + 0.05)
            if b1 <= 0 or b0 >= 1:
                continue
            b0, b1 = max(b0, 0), min(b1, 1)
            cells.append((b0 + b1, a0, a1, b0, b1, mm[j, i]))
    for _, a0, a1, b0, b1, v in cells:
        pts = [P(a0, b0, -ZC)[:2], P(a1, b0, -ZC)[:2], P(a1, b1, -ZC)[:2], P(a0, b1, -ZC)[:2]]
        ax_r.add_patch(Polygon(pts, facecolor=rc(v), edgecolor="none", alpha=min(1, 0.15 + v / 40)))
    for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
        u, w = uv(b, a)
        if 0 <= u <= 1 and 0 <= w <= 1:
            x, y0, Y = P(u, w, 0)
            _, y1, _ = P(u, w, -v / 140 * 0.55)
            ax_r.add_patch(Rectangle((x - 0.35 / Y, y1), 0.7 / Y, y0 - y1, facecolor=rc(v), lw=0))
    ref = to_array(fig_r)
    ref = gaussian_filter(ref, (14, 3, 0))
    gy = int((90 - HZ + F * HC / (Y0 + DD)) / 90 * 900)   # ground starts below the horizon line
    mask = np.zeros((900, 1600, 1))
    mask[gy:] = 1
    bg = bg + 0.55 * ref * mask
    # the ceiling seen from below: the map's cells lighting a cloud base
    fig_c, ax_c = canvas()
    ax_c.set_facecolor("black")
    fig_c.patch.set_facecolor("black")
    for _, a0, a1, b0, b1, v in cells:
        pts = [P(a0, b0, ZC)[:2], P(a1, b0, ZC)[:2], P(a1, b1, ZC)[:2], P(a0, b1, ZC)[:2]]
        ax_c.add_patch(Polygon(pts, facecolor=rc(v), edgecolor="none", alpha=min(1, 0.1 + v / 30)))
    lit = to_array(fig_c)
    plt_close(fig_c)
    plt_close(fig_r)
    noise = sum(gaussian_filter(rng.normal(size=(900, 1600)), (s_ / 2.2, s_)) * (s_ ** 0.5)
                for s_ in (6, 14, 30, 60))
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    cloud = np.clip(noise * 1.6 - 0.35, 0, 1)[..., None]
    sky = np.zeros((900, 1600, 1))
    sky[: int((90 - HZ) / 90 * 900)] = 1
    sky = gaussian_filter(sky, (20, 0, 0))
    bg = bg + sky * (0.10 * cloud * np.array([0.5, 0.6, 0.8]) + gaussian_filter(lit, (30, 30, 0)) * (0.35 + 0.9 * cloud)
                     + lit * 0.35 * cloud)
    # wet street grid on the ground (faint lines) and the horizon haze
    fig, ax = canvas()
    put_raster(ax, bg, z=0)
    seg = []
    for k in np.linspace(-1.5, 2.5, 33):
        seg.append([P(k, 0, 0)[:2], P(k, 1.6, 0)[:2]])
    for k in np.linspace(0, 1.6, 26):
        seg.append([P(-1.5, k, 0)[:2], P(2.5, k, 0)[:2]])
    ax.add_collection(LineCollection(seg, colors="#6f86a6", lw=0.35, alpha=0.22, zorder=1))
    # thin pixel edges on the ceiling, so the cloud reads as a map
    for _, a0, a1, b0, b1, v in cells:
        pts = [P(a0, b0, ZC)[:2], P(a1, b0, ZC)[:2], P(a1, b1, ZC)[:2], P(a0, b1, ZC)[:2]]
        ax.add_patch(Polygon(pts, facecolor="none", edgecolor=hex_(mix(rc(v), (1, 1, 1), 0.3)), lw=0.5,
                             alpha=0.35 + min(0.4, v / 60), zorder=2))
    # rain from each cell, as dense as the cell says (falling vertical lines in perspective)
    for _, a0, a1, b0, b1, v in sorted(cells, key=lambda t: -t[0]):
        n = int(v * 7)
        if n == 0:
            continue
        us, vs = rng.uniform(a0, a1, n), rng.uniform(b0, b1, n)
        zs = rng.uniform(0.0, ZC, n)
        ls = rng.uniform(0.08, 0.18, n)
        segs, cols = [], []
        c = mix(rc(v), (0.85, 0.92, 1.0), 0.35)
        for u, w, z, L in zip(us, vs, zs, ls):
            x0, y0, Y = P(u, w, z + L)
            x1, y1, _ = P(u + 0.006, w, z)
            segs.append([(x0, y0), (x1, y1)])
            cols.append((*c, float(np.clip(0.25 + 0.5 / Y, 0, 0.8))))
        ax.add_collection(LineCollection(segs, colors=cols, lw=0.55, zorder=3))
    # splashes on the ground where it pours
    for _, a0, a1, b0, b1, v in cells:
        for _ in range(int(v * 1.2)):
            u, w = rng.uniform(a0, a1), rng.uniform(b0, b1)
            x, y, Y = P(u, w, 0)
            ax.add_patch(Ellipse((x, y), 1.6 / Y, 0.35 / Y, facecolor="none",
                                 edgecolor=hex_(mix(rc(v), (1, 1, 1), 0.5)), lw=0.4, alpha=0.45, zorder=3.5))
    # the gauges: glass cylinders filled to their own reading, far ones first
    gl = []
    for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
        u, w = uv(b, a)
        if 0 <= u <= 1 and 0 <= w <= 1:
            gl.append((w, u, v))
    for w, u, v in sorted(gl, key=lambda t: -t[0]):
        x, yb, Y = P(u, w, 0)
        _, yt, _ = P(u, w, 0.55)            # every glass is the same height (140 mm)
        _, yw, _ = P(u, w, v / 140 * 0.55)
        r = 0.9 / Y
        e = 0.32 * r
        z = 4 + (1 - w)
        ax.add_patch(Rectangle((x - r, yb), 2 * r, yt - yb, facecolor=(0.6, 0.7, 0.85, 0.10),
                               edgecolor=(0.75, 0.85, 1.0, 0.55), lw=0.4, zorder=z))
        if v > 0.2:
            ax.add_patch(Rectangle((x - r, yb), 2 * r, yw - yb, facecolor=rc(v), lw=0, alpha=0.95, zorder=z + 0.01))
            ax.add_patch(Ellipse((x, yw), 2 * r, 2 * e, facecolor=hex_(mix(rc(v), (1, 1, 1), 0.35)), lw=0,
                                 zorder=z + 0.02))
        ax.add_patch(Ellipse((x, yt), 2 * r, 2 * e, facecolor="none", edgecolor=(0.8, 0.9, 1, 0.7), lw=0.5,
                             zorder=z + 0.03))
    # a few rain streaks in front of everything (close to the camera)
    segs = []
    for _ in range(260):
        x, y = rng.uniform(0, 160), rng.uniform(0, 90)
        L = rng.uniform(3, 7)
        segs.append([(x, y), (x - 0.25, y - L)])
    ax.add_collection(LineCollection(segs, colors=[(0.8, 0.88, 1.0, 0.16)], lw=0.6, zorder=8))
    return fig


# ------------------------------------------------------------------ F: one gauge in the downpour
def _glass_cyl(ax, x, y0, r, h, fill, col, z):
    e = r * 0.28
    ax.add_patch(Ellipse((x, y0), 2 * r, 2 * e, facecolor=hex_(mix(col, (0, 0, 0), 0.4)), lw=0, zorder=z))
    ax.add_patch(Rectangle((x - r, y0), 2 * r, fill, facecolor=col, lw=0, zorder=z + 0.01))
    # darker sides for roundness
    for k, a in ((0.82, 0.25), (0.9, 0.35)):
        ax.add_patch(Rectangle((x + r * k, y0), r * (1 - k), fill, facecolor="black", alpha=a, lw=0, zorder=z + 0.02))
        ax.add_patch(Rectangle((x - r, y0), r * (1 - k), fill, facecolor="black", alpha=a, lw=0, zorder=z + 0.02))
    ax.add_patch(Ellipse((x, y0 + fill), 2 * r, 2 * e, facecolor=hex_(mix(col, (1, 1, 1), 0.35)), lw=0, zorder=z + 0.03))
    ax.add_patch(Rectangle((x - r, y0), 2 * r, h, facecolor=(0.7, 0.8, 0.95, 0.07),
                           edgecolor=(0.85, 0.92, 1, 0.8), lw=1.2, zorder=z + 0.04))
    ax.add_patch(Ellipse((x, y0 + h), 2 * r, 2 * e, facecolor=(0.05, 0.07, 0.1, 0.6),
                         edgecolor=(0.9, 0.95, 1, 0.9), lw=1.2, zorder=z + 0.05))
    ax.add_patch(Rectangle((x - r * 0.7, y0 + 1), r * 0.12, h - 2, facecolor="white", alpha=0.25, lw=0, zorder=z + 0.06))


def _glass_cube(ax, x, y0, w, h, fill, col, z, dx=3.2, dy=2.0, alpha=1.0):
    """an oblique glass box of width w and height h (front face from x), water to fill."""
    def box(hh, fc, ec, lw, a, zz):
        front = [(x, y0), (x + w, y0), (x + w, y0 + hh), (x, y0 + hh)]
        side = [(x + w, y0), (x + w + dx, y0 + dy), (x + w + dx, y0 + hh + dy), (x + w, y0 + hh)]
        top = [(x, y0 + hh), (x + w, y0 + hh), (x + w + dx, y0 + hh + dy), (x + dx, y0 + hh + dy)]
        for poly, sh in ((front, 0), (side, -0.35), (top, 0.3)):
            c = mix(fc, (0, 0, 0), -sh) if sh < 0 else mix(fc, (1, 1, 1), sh)
            ax.add_patch(Polygon(poly, facecolor=c, edgecolor=ec, lw=lw, alpha=a, zorder=zz))
    box(fill, col, "none", 0, alpha, z)
    glass = [(x, y0), (x + w, y0), (x + w + dx, y0 + dy), (x + w + dx, y0 + h + dy), (x + dx, y0 + h + dy), (x, y0 + h)]
    ax.add_patch(Polygon(glass, facecolor=(0.7, 0.8, 0.95, 0.06 * alpha), edgecolor=(0.85, 0.92, 1, 0.75 * alpha),
                         lw=1.0, zorder=z + 0.05))
    for seg in ([(x + w, y0), (x + w, y0 + h)], [(x, y0 + h), (x + w, y0 + h)], [(x + w, y0 + h), (x + w + dx, y0 + h + dy)]):
        ax.plot(*zip(*seg), color=(0.85, 0.92, 1, 0.75 * alpha), lw=1.0, zorder=z + 0.06)


def cand_f():
    rng = np.random.default_rng(11)
    f = D["pardig_nrt"]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    cj = int(np.argmin(np.abs(la - G["lat"][HOT])))
    ci = int(np.argmin(np.abs(lo - G["lon"][HOT])))
    row = mm[cj]                     # the real row of cells through the gauge
    imerg = 7.86                     # IMERG Final in the gauge's cell (results/case_seoul.tsv)
    k = 0.34                         # frame units per mm, gauge and boxes share it
    GY = 14.0                        # ground line
    cw = 26.0                        # one pixel on screen
    x_c = 66.0                       # the gauge's cell centre
    xs = x_c + (np.arange(row.size) - ci) * cw

    bg = grad((0.03, 0.05, 0.10), (0.06, 0.08, 0.12))
    for x, v in zip(xs, row):
        blob(bg, x, 82, cw * 0.7, 10, rc(v), 0.35 * min(1, v / 30))
    blob(bg, x_c, 40, 50, 30, (0.10, 0.14, 0.22), 0.6)
    # city silhouette in the rain haze
    fig, ax = canvas()
    put_raster(ax, bg, z=0)
    x = 0.0
    while x < 160:
        w = rng.uniform(3, 8)
        h = rng.uniform(6, 26) * (1.2 if 30 < x < 120 else 0.8)
        ax.add_patch(Rectangle((x, GY), w, h, facecolor=(0.12, 0.14, 0.20), lw=0, zorder=1))
        for _ in range(int(w * h / 14)):
            if rng.random() < 0.35:
                ax.add_patch(Rectangle((x + rng.uniform(0.4, w - 0.9), GY + rng.uniform(1, h - 1)), 0.5, 0.5,
                                       facecolor=(1.0, 0.82, 0.5), alpha=rng.uniform(0.15, 0.45), lw=0, zorder=1.1))
        x += w + rng.uniform(0, 1.5)
    # rain haze over the city
    ax.add_patch(Rectangle((0, GY), 160, 40, facecolor=(0.10, 0.13, 0.19), alpha=0.45, lw=0, zorder=1.2))
    # the map's pixels as the cloud base, a grid of glowing cells (two rows deep)
    for x, v in zip(xs, row):
        for r, (y, sc) in enumerate(((72, 1.0), (82, 0.75))):
            vv = mm[cj + 1, int(np.argmin(np.abs(xs - x)))] if r else v
            ax.add_patch(Rectangle((x - cw / 2 + 0.4, y), cw - 0.8, 10 if r == 0 else 9, facecolor=rc(vv),
                                   alpha=(0.25 + min(0.65, vv / 45)) * sc, lw=0.8,
                                   edgecolor=hex_(mix(rc(vv), (1, 1, 1), 0.4)), zorder=2))
    noise = sum(gaussian_filter(rng.normal(size=(900, 1600)), (s_ / 1.8, s_)) * (s_ ** 0.5) for s_ in (5, 12, 28))
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    band = np.zeros((900, 1600, 1))
    band[: int((90 - 70) / 90 * 900)] = 1
    band = gaussian_filter(band, (12, 0, 0))
    glow_layer(ax, band * np.clip(noise * 1.5 - 0.3, 0, 1)[..., None] * np.array([0.55, 0.62, 0.75]) * 0.55, z=2.5)
    # rain falling from each pixel, as dense as the pixel says
    for x, v in zip(xs, row):
        n = int(v * 18)
        px = rng.uniform(x - cw / 2, x + cw / 2, n)
        py = rng.uniform(GY - 2, 72, n)
        L = rng.uniform(2.5, 5.5, n)
        c = mix(rc(v), (0.88, 0.94, 1.0), 0.45)
        segs = [[(a, b + l), (a - 0.35, b)] for a, b, l in zip(px, py, L)]
        ax.add_collection(LineCollection(segs, colors=[(*c, 0.55)], lw=0.7, zorder=3))
    # wet ground with reflections and puddle rings
    gnd = np.zeros((900, 1600, 3))
    for x, v in zip(xs, row):
        blob(gnd, x, GY - 4, cw * 0.45, 7, rc(v), 0.25 * min(1, v / 30))
    blob(gnd, x_c - 7, GY - 5, 3, 9, rc(136.5), 0.6)
    gnd[: int((90 - GY) / 90 * 900)] = 0
    base = np.zeros((900, 1600, 3))
    base[int((90 - GY) / 90 * 900):] = (0.035, 0.045, 0.065)
    gi0 = int((90 - GY) / 90 * 900)
    ax.imshow(np.dstack([np.clip(base + gnd, 0, 1), np.r_[np.zeros(gi0), np.ones(900 - gi0)][:, None]
                         * np.ones((1, 1600))]), extent=(0, 160, 0, 90), origin="upper", zorder=3.5,
              interpolation="bilinear", aspect="auto")
    ax.plot([0, 160], [GY, GY], color=(0.5, 0.6, 0.75), lw=0.6, alpha=0.5, zorder=3.6)
    for x, v in zip(xs, row):
        for _ in range(int(v * 0.7)):
            px, py = rng.uniform(x - cw / 2, x + cw / 2), rng.uniform(1.5, GY - 1.5)
            sc = 0.5 + (GY - py) / GY
            ax.add_patch(Ellipse((px, py), 2.6 * sc, 0.55 * sc, facecolor="none",
                                 edgecolor=hex_(mix(rc(v), (1, 1, 1), 0.55)), lw=0.5, alpha=0.5, zorder=3.7))
    # the gauge (136.5 mm) and the two maps' pixel boxes for the same cell, same scale
    gx = x_c - 7
    H = 140 * k
    _glass_cyl(ax, gx, GY - 3, 3.2, H + 2, G["mm"][HOT] * k, rc(G["mm"][HOT]), 6)
    for t in range(0, 141, 10):     # graduation marks on the glass
        y = GY - 3 + t * k
        ax.plot([gx - 3.2, gx - (2.0 if t % 50 else 1.2)], [y, y], color=(0.9, 0.95, 1, 0.7), lw=0.6, zorder=6.1)
    _glass_cube(ax, x_c + 0.5, GY - 4, 10, H * 0.42, mm[cj, ci] * k, rc(mm[cj, ci]), 5)
    _glass_cube(ax, x_c + 14.5, GY - 4.5, 10, H * 0.42, imerg * k, rc(imerg), 5, alpha=0.8)
    # the gauge's funnel (a real rain gauge collects through a wide funnel on top)
    ft = GY - 3 + H + 2
    ax.add_patch(Polygon([(gx - 3.2, ft), (gx + 3.2, ft), (gx + 5.2, ft + 3.2), (gx - 5.2, ft + 3.2)],
                         facecolor=(0.75, 0.82, 0.92, 0.35), edgecolor=(0.9, 0.95, 1, 0.9), lw=1.2, zorder=6.3))
    ax.add_patch(Ellipse((gx, ft + 3.2), 10.4, 1.6, facecolor=(0.05, 0.07, 0.1, 0.8),
                         edgecolor=(0.9, 0.95, 1, 0.9), lw=1.2, zorder=6.31))
    # drops falling into the gauge's funnel
    for _ in range(14):
        px = gx + rng.uniform(-2.6, 2.6)
        py = GY + 2.5 + H + rng.uniform(3, 14)
        ax.plot([px, px - 0.15], [py + 2.5, py], color=(0.9, 0.95, 1, 0.8), lw=0.9, zorder=6.2)
    # foreground rain over everything
    segs = []
    for _ in range(320):
        a, b = rng.uniform(0, 160), rng.uniform(0, 90)
        L = rng.uniform(4, 9)
        segs.append([(a, b + L), (a - 0.5, b)])
    ax.add_collection(LineCollection(segs, colors=[(0.82, 0.9, 1.0, 0.14)], lw=0.7, zorder=8))
    return fig


# ------------------------------------------------------------------ G: the Han river from above
# the Han river through the frame, (lon, lat), approximate centre line, east to west
HAN = [(127.36, 37.53), (127.28, 37.525), (127.22, 37.548), (127.18, 37.572), (127.13, 37.555),
       (127.10, 37.528), (127.06, 37.523), (127.02, 37.527), (126.99, 37.514), (126.96, 37.516),
       (126.93, 37.531), (126.90, 37.546), (126.87, 37.562), (126.83, 37.590), (126.78, 37.615),
       (126.72, 37.640), (126.66, 37.675), (126.60, 37.70)]


def cand_g():
    rng = np.random.default_rng(5)
    f = D["pardig_nrt"]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    LAT0, LAT1 = 37.36, 37.665
    sx = 0.7930                                       # cos(37.5 deg): km per degree east / north
    span_y = LAT1 - LAT0
    span_x = span_y * 160 / 90 / sx
    LON0 = 126.985 - span_x / 2

    def P(lon, lat):
        return (lon - LON0) / span_x * 160, (lat - LAT0) / span_y * 90

    bg = np.zeros((900, 1600, 3)) + (0.03, 0.04, 0.07)
    # the map's rain as a soft radar wash under everything
    wash = np.zeros((900, 1600, 3))
    hh, ww = np.mgrid[0:900, 0:1600]
    lon_px = LON0 + ww / 1600 * span_x
    lat_px = LAT1 - hh / 900 * span_y
    ii = np.clip(np.round((lon_px - lo[0]) / 0.1).astype(int), 0, lo.size - 1)
    jj = np.clip(np.round((lat_px - la[0]) / 0.1).astype(int), 0, la.size - 1)
    inside = (lon_px >= lo[0] - 0.05) & (lon_px <= lo[-1] + 0.05)
    val = np.where(inside, mm[jj, ii], 0.0)
    cmap = np.stack([np.interp(np.clip(val, 0, 140), _MM, _RGB[:, c]) for c in range(3)], -1)
    wash = cmap * (0.06 + 0.16 * np.clip(val / 40, 0, 1))[..., None] * (val > 0.2)[..., None]
    wash = gaussian_filter(wash, (6, 6, 0))
    fig, ax = canvas()
    put_raster(ax, bg + wash, z=0)
    # city blocks: jittered rectangles on a slightly rotated street grid, dark with lit edges
    blocks = []
    lights = []
    step = 2.3
    for gx_ in np.arange(-4, 166, step):
        for gy_ in np.arange(-4, 96, step):
            if rng.random() < 0.12:
                continue
            w, h = step * rng.uniform(0.55, 0.85), step * rng.uniform(0.55, 0.85)
            blocks.append(Rectangle((gx_ + rng.uniform(0, step - w), gy_ + rng.uniform(0, step - h)), w, h))
            if rng.random() < 0.5:
                lights.append((gx_ + rng.uniform(0, step), gy_ - 0.15))
    ax.add_collection(PatchCollection(blocks, facecolor=(0.07, 0.085, 0.12, 0.8), edgecolor=(0.16, 0.19, 0.26, 0.5),
                                      lw=0.3, zorder=1))
    lx, ly = zip(*lights)
    ax.scatter(lx, ly, s=0.6, color=(1.0, 0.8, 0.45), alpha=0.5, lw=0, zorder=1.2)
    # the river: smooth the line and draw it wide, dark, with a sheen
    pts = np.array([P(*p) for p in HAN])
    t = np.linspace(0, 1, len(pts))
    tt = np.linspace(0, 1, 400)
    from scipy.interpolate import CubicSpline
    cs = CubicSpline(t, pts)
    line = cs(tt)
    ax.plot(line[:, 0], line[:, 1], color=(0.02, 0.03, 0.05), lw=17, solid_capstyle="round", zorder=2)
    ax.plot(line[:, 0], line[:, 1], color=(0.05, 0.08, 0.13), lw=13, solid_capstyle="round", zorder=2.1)
    ax.plot(line[:, 0], line[:, 1], color=(0.25, 0.35, 0.5), lw=0.6, alpha=0.6, zorder=2.2)
    # the map's pixel edges, faint
    for x_ in lo:
        xx = P(x_ - 0.05, 0)[0]
        ax.plot([xx, xx], [0, 90], color=(0.7, 0.8, 0.95), lw=0.4, alpha=0.18, zorder=2.4)
    for y_ in la:
        yy = P(0, y_ - 0.05)[1]
        ax.plot([0, 160], [yy, yy], color=(0.7, 0.8, 0.95), lw=0.4, alpha=0.18, zorder=2.4)
    # rain streaks coloured by the cell they fall in, as dense as the cell says
    segs, cols = [], []
    for j in range(la.size):
        for i in range(lo.size):
            v = mm[j, i]
            x0, y0 = P(lo[i] - 0.05, la[j] - 0.05)
            x1, y1 = P(lo[i] + 0.05, la[j] + 0.05)
            n = int(v * 14)
            c = mix(rc(v), (0.9, 0.95, 1.0), 0.2)
            for _ in range(n):
                a, b = rng.uniform(x0, x1), rng.uniform(y0, y1)
                L = rng.uniform(1.6, 3.4)
                segs.append([(a, b), (a + 0.35 * L, b - L)])
                cols.append((*c, 0.6))
    ax.add_collection(LineCollection(segs, colors=cols, lw=0.55, zorder=3))
    # the gauges: lights in their own reading's colour, haloed by how much more than the map they got
    glow = np.zeros((900, 1600, 3))
    gpts = []
    for a, b, v in zip(G["lat"], G["lon"], G["mm"]):
        x, y = P(b, a)
        if not (0 <= x <= 160 and 0 <= y <= 90):
            continue
        i_ = int(np.argmin(np.abs(lo - b)))
        j_ = int(np.argmin(np.abs(la - a)))
        miss = max(v - mm[j_, i_], 0)
        gpts.append((x, y, v, miss))
        if miss > 5:
            blob(glow, x, y, 0.8 + miss / 30, 0.8 + miss / 30, rc(v), min(1.2, miss / 60))
    glow_layer(ax, glow, z=4)
    # additive look for the halos: draw them again faintly on top
    for x, y, v, miss in sorted(gpts, key=lambda t: t[2]):
        r = 0.55 + v / 120
        ax.add_patch(Ellipse((x, y), 2 * r, 2 * r, facecolor=rc(v), edgecolor="white", lw=0.5, zorder=5))
    return fig


def contact(paths, out):
    full = [Image.open(p).convert("RGB") for p in paths]
    thumbs = [im.resize((360, 203), Image.LANCZOS) for im in full]
    gap, W = 24, 1600
    cols = 2
    rows = math.ceil(len(full) / cols)
    tw = 360
    width = cols * W + (cols + 1) * gap
    height = rows * (900 + gap) + gap + 203 + 2 * gap
    sheet = Image.new("RGB", (width, height), (128, 128, 128))
    for n, im in enumerate(full):
        r, c = divmod(n, cols)
        sheet.paste(im, (gap + c * (W + gap), gap + r * (900 + gap)))
    y = rows * (900 + gap) + gap
    for n, im in enumerate(thumbs):
        sheet.paste(im, (gap + n * (tw + gap), y))
    sheet.save(out)
    return out


if __name__ == "__main__":
    paths = []
    for name, fn in (("e", cand_e), ("f", cand_f), ("g", cand_g)):
        with pk.theme("dark"):
            fig = fn()
        p = os.path.join(FIG, f"cover_{name}.png")
        pk.save_cover(fig, p)
        paths.append(p)
        print(p)
    paths.append(os.path.join(FIG, "cover_d.png"))
    print(contact(paths, os.path.join(FIG, "covers_v2.png")))
