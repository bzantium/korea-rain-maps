"""The post's cover (one 1600 x 900 PNG), three candidates on one contact sheet. No words on any.

The idea: a 10 km rain map meeting the ground truth at points. A, B and C draw it three ways from
the real Seoul hour (2022-08-08, hour ending 21:00 KST; results/raw/cpu-2026-12-18/e0c_seoul_map.json):

  A  isometric: PARDIG's cells as columns of rain, the 74 KMA gauges as thin glass tubes standing
     among them, the Dongjak gauge (136.5 mm) towering over its own cell (24 mm)
  B  side view under the storm: one row of map columns across Seoul and the gauges inside them,
     with the rain falling from a pixel sky
  C  a river staff gauge in the water, rain falling on it as map pixels and as drops into a
     funnel gauge on the bank

  D  the same hour on PARDIG (left) and IMERG Final (right), same scale and radar colours, the
     gauges as caps coloured by their own reading: one map lights up the storm, the other barely

    uv run python analysis/cover.py      # docs/figures/cover_[abcd].png and docs/figures/covers.png
"""
import json
import math
import os

import numpy as np
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

import plotkit as pk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
TITLE = "How Well Does Google's AI Rain Map See Korean Rain?"  # contact sheet only
D = json.load(open(os.path.join(ROOT, "results", "raw", "cpu-2026-12-18", "e0c_seoul_map.json")))

# radar rain colours (pale blue -> blue -> green -> yellow), like a weather radar's light end;
# the accent (orange) is kept for the one gauge the cover is about
HOT = "#e8731c"    # the one gauge the cover is about, the same orange on every surface
RADAR = LinearSegmentedColormap.from_list(
    "radar", ["#e3eef7", "#9fd0f2", "#4a9be0", "#2a7f9e", "#35a66b", "#9cc83f", "#f0d23a"])
NORM = PowerNorm(0.6, vmin=0, vmax=45)
ANG = 16          # view angle of the grid (30 = isometric; lower = flatter, more room for height)


def rc(mm):
    return RADAR(NORM(max(mm, 0.0)))


def _iso(i, j, z, x0, y0, c, k):
    """grid (i east, j north) and height z -> screen (x, y)."""
    return (x0 + (i - j) * c * math.cos(math.radians(ANG)),
            y0 + (i + j) * c * math.sin(math.radians(ANG)) + z * k)


def _prism(ax, i, j, h, x0, y0, c, k, col, edge, z):
    p = lambda a, b, zz: _iso(a, b, zz, x0, y0, c, k)  # noqa: E731
    top = [p(i, j, h), p(i + 1, j, h), p(i + 1, j + 1, h), p(i, j + 1, h)]
    left = [p(i, j, 0), p(i, j, h), p(i, j + 1, h), p(i, j + 1, 0)]
    front = [p(i, j, 0), p(i + 1, j, 0), p(i + 1, j, h), p(i, j, h)]
    for poly, sh in ((left, -0.25), (front, -0.12), (top, 0.08)):
        ax.add_patch(Polygon(poly, closed=True, facecolor=pk.shade(col, sh), edgecolor=edge, lw=0.5, zorder=z))


def _tube(ax, x, y, h, w, col, glass, z, ink):
    """a glass gauge tube standing at screen (x, y), filled to h."""
    ax.add_patch(Rectangle((x - w / 2, y), w, h, facecolor=col, edgecolor="none", zorder=z))
    ax.add_patch(Ellipse((x, y + h), w, w * 0.45, facecolor=pk.shade(col, 0.25), edgecolor="none", zorder=z + 0.01))
    ax.add_patch(Rectangle((x - w / 2, y), w, h + 1.2, facecolor="none", edgecolor=glass, lw=0.6, zorder=z + 0.02))
    ax.add_patch(Ellipse((x, y), w, w * 0.45, facecolor=pk.shade(col, -0.3), edgecolor=ink, lw=0.3, zorder=z - 0.01))


def candidate_a():
    fig, ax, s = pk.cover_canvas("paper")
    f = D["pardig_nrt"]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    ni, nj = lo.size, la.size
    kk = 0.05                   # height per mm, in cell units (cells and gauges share it)
    g = D["gauges"]
    gmax = int(np.argmax(g["mm"]))
    # fit the scene (grid plus the tallest gauge) into the frame with 6-unit margins
    cs, sn = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
    xmin, xmax = -nj * cs, ni * cs
    ymin, ymax = 0, max((ni + nj) * sn, (ni + nj) / 2 * sn + max(g["mm"]) * kk + 0.3)
    c = min(148 / (xmax - xmin), 84 / (ymax - ymin))
    k = kk * c
    x0 = 80 - (xmin + xmax) / 2 * c
    y0 = 3 - ymin * c + (84 - (ymax - ymin) * c) / 2
    water = "#5aa9e6"
    items = []                  # (depth, kind, payload): far (large i + j) first
    for jj in range(nj):
        for ii in range(ni):
            items.append((ii + jj + 1.0, "cell", (ii, jj, mm[jj, ii])))
    for n, (a, b, v) in enumerate(zip(g["lat"], g["lon"], g["mm"])):
        gi = (b - (lo[0] - 0.05)) / 0.1
        gj = (a - (la[0] - 0.05)) / 0.1
        if 0.15 <= gi < ni - 0.15 and 0.15 <= gj < nj - 0.15:
            items.append((gi + gj + 0.2, "gauge", (gi, gj, v, n == gmax)))
    for depth, kind, pay in sorted(items, key=lambda t: -t[0]):
        z = 3 + (40 - depth) * 0.1
        if kind == "cell":
            ii, jj, v = pay
            _prism(ax, ii, jj, max(v, 0.3), x0, y0, c, k, rc(v), pk.shade(s.bg, -0.04), z)
        else:
            gi, gj, v, hot = pay
            ci, cj = int(gi), int(gj)
            base = max(mm[cj, ci], 0.3)                  # the tube stands on its cell's top
            x, y = _iso(gi, gj, base, x0, y0, c, k)
            if hot:     # the one gauge drawn as a tube, at its real reading on the same scale
                _tube(ax, x, y, max(v - base, 0.0) * k, 2.6, HOT, s.ink2, z + 0.05, s.ink2)
            else:       # every other gauge as a cap on its cell, coloured by its own reading
                ax.add_patch(Ellipse((x, y), 1.9, 0.8, facecolor=rc(v), edgecolor=s.ink2, lw=0.5, zorder=z + 0.05))
    return fig


def _glass_box(ax, i, j, h, H, x0, y0, c, k, water, glass, edge, z):
    """a glass cell box of height H holding water to h, in the same projection."""
    p = lambda a, b, zz: _iso(a, b, zz, x0, y0, c, k)  # noqa: E731
    back = [[p(i, j + 1, 0), p(i + 1, j + 1, 0), p(i + 1, j + 1, H), p(i, j + 1, H)],
            [p(i + 1, j, 0), p(i + 1, j + 1, 0), p(i + 1, j + 1, H), p(i + 1, j, H)]]
    for poly in back:
        ax.add_patch(Polygon(poly, closed=True, facecolor=glass, edgecolor=edge, lw=0.6, alpha=0.35, zorder=z))
    _prism(ax, i, j, max(h, 0.3), x0, y0, c, k, water, pk.shade(water, -0.2), z + 0.01)
    front = [[p(i, j, 0), p(i, j, H), p(i, j + 1, H), p(i, j + 1, 0)],
             [p(i, j, 0), p(i + 1, j, 0), p(i + 1, j, H), p(i, j, H)]]
    for poly in front:
        ax.add_patch(Polygon(poly, closed=True, facecolor=glass, edgecolor=edge, lw=0.8, alpha=0.08, zorder=z + 0.03))
    top = [p(i, j, H), p(i + 1, j, H), p(i + 1, j + 1, H), p(i, j + 1, H)]
    ax.add_patch(Polygon(top, closed=True, facecolor="none", edgecolor=edge, lw=0.8, zorder=z + 0.04))


def candidate_b():
    fig, ax, s = pk.cover_canvas("mint")
    f = D["pardig_nrt"]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    g = D["gauges"]
    hot = int(np.argmax(g["mm"]))
    ci = int(np.argmin(np.abs(lo - g["lon"][hot])))
    cj = int(np.argmin(np.abs(la - g["lat"][hot])))
    block = mm[cj - 1:cj + 2, ci - 1:ci + 2]           # the 3x3 cells around the gauge
    H = 150.0                                           # every glass box is as tall as the gauge's scale
    cs, sn = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
    kk = 0.0175                                         # height per mm in cell units
    c = 84 / (6 * sn + H * kk)
    k = kk * c
    x0, y0 = 80, 3
    water = "#4a9be0"
    for jj in (2, 1, 0):
        for ii in (2, 1, 0):
            if (ii, jj) == (1, 1):
                continue
            if ii + jj < 2:
                continue
            _glass_box(ax, ii, jj, block[jj, ii], H, x0, y0, c, k, rc(block[jj, ii]), "#ffffff", s.ink2, 3 + (6 - ii - jj))
    # the gauge's own cell, with the gauge tube inside it at its real position in the cell
    _glass_box(ax, 1, 1, block[1, 1], H, x0, y0, c, k, rc(block[1, 1]), "#ffffff", s.ink2, 8)
    gi = 1 + (g["lon"][hot] - (lo[ci] - 0.05)) / 0.1
    gj = 1 + (g["lat"][hot] - (la[cj] - 0.05)) / 0.1
    x, y = _iso(gi, gj, 0, x0, y0, c, k)
    _tube(ax, x, y, g["mm"][hot] * k, 3.2, HOT, s.ink, 20, s.ink)
    for jj in (1, 0):
        for ii in (1, 0):
            if ii + jj < 2 and (ii, jj) != (1, 1):
                _glass_box(ax, ii, jj, block[jj, ii], H, x0, y0, c, k, rc(block[jj, ii]), "#ffffff", s.ink2, 9 + (2 - ii - jj))
    return fig


def candidate_c():
    fig, ax, s = pk.cover_canvas("blueprint")
    rng = np.random.default_rng(7)
    # river banks and water
    xs = np.linspace(0, 160, 300)
    water = 52 + 1.2 * np.sin(xs / 6)
    ax.fill_between(xs, 0, water, color=pk.shade(s.accent2, -0.35), alpha=0.9, lw=0, zorder=2)
    for yy in (46, 40, 34, 28, 22, 16, 10, 4):
        ax.plot(xs, yy + 0.8 * np.sin(xs / 4 + yy), color=pk.shade(s.accent2, 0.1), lw=0.7, alpha=0.6, zorder=2.1)
    bank = Polygon([(0, 0), (0, 62), (24, 58), (36, 50), (44, 0)], closed=True, facecolor=pk.shade(s.bg, 0.12),
                   edgecolor=s.line, lw=1, zorder=3)
    ax.add_patch(bank)
    # the staff gauge: a white board with E-shaped marks, the water near the first flood mark
    bx, bw = 92, 13
    ax.add_patch(Rectangle((bx, 2), bw, 74, facecolor="#f4f6fb", edgecolor=s.ink, lw=1, zorder=4))
    for m in range(0, 38):
        y = 4 + m * 1.9
        col = "#d3362b" if 25 <= m < 29 else "#20232b"
        if m % 5 == 0:
            ax.add_patch(Rectangle((bx + 0.6, y), bw * 0.75, 1.0, facecolor=col, lw=0, zorder=5))
        else:
            ax.add_patch(Rectangle((bx + 0.6 + (bw * 0.4 if m % 2 else 0), y), bw * 0.35, 1.0, facecolor=col, lw=0, zorder=5))
    sel = (xs > bx - 1) & (xs < bx + bw + 1)
    ax.fill_between(xs[sel], 0, water[sel], color=pk.shade(s.accent2, -0.35), alpha=0.55, lw=0, zorder=6)
    # rain from above: map pixels (big squares in radar colours) over the river
    for i in range(16):
        for r in range(2):
            v = float(np.clip(60 * math.exp(-((i - 10) / 4.0) ** 2) * (1 - 0.3 * r) + rng.uniform(0, 6), 0, 140))
            ax.add_patch(Rectangle((i * 10 + 0.5, 80 - r * 9.5), 9, 9, facecolor=rc(v), alpha=0.92, lw=0, zorder=2.5))
    for _ in range(140):
        x = rng.uniform(42, 158)
        y = rng.uniform(water.max() + 2, 70)
        ax.plot([x, x - 0.6], [y, y - 3], color="#cfe6ff", lw=0.8, alpha=0.75, zorder=2.4)
    # a funnel rain gauge on the bank, a drop falling in, its tube full (accent)
    gx, gy = 16, 60
    ax.add_patch(Polygon([(gx - 6, gy + 9), (gx + 6, gy + 9), (gx + 2.3, gy + 4.6), (gx - 2.3, gy + 4.6)],
                         closed=True, facecolor="#e8edf5", edgecolor=s.ink, lw=0.8, zorder=7))
    _tube(ax, gx, gy, 4.0, 4.6, HOT, s.ink, 7, s.ink)
    ax.add_patch(Ellipse((gx, gy + 14), 1.6, 2.4, facecolor="#cfe6ff", edgecolor="none", zorder=7))
    return fig


def _grid_scene(ax, s, key, cx, width, kk=0.17, ymax_mm=42.0):
    """one map's cells for the Seoul hour as prisms, gauges as caps coloured by their reading,
    centred at screen x = cx and fitted into `width` units (both maps share the height scale)."""
    f = D[key]
    la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
    ni, nj = lo.size, la.size
    cs, sn = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
    xmin, xmax = -nj * cs, ni * cs
    ymax = (ni + nj) * sn + ymax_mm * kk
    c = min(width / (xmax - xmin), 84 / ymax)
    k = kk * c
    x0 = cx - (xmin + xmax) / 2 * c
    y0 = 45 - ymax * c / 2
    g = D["gauges"]
    items = [(ii + jj + 1.0, "cell", (ii, jj, mm[jj, ii])) for jj in range(nj) for ii in range(ni)]
    for a, b, v in zip(g["lat"], g["lon"], g["mm"]):
        gi = (b - (lo[0] - 0.05)) / 0.1
        gj = (a - (la[0] - 0.05)) / 0.1
        if 0.15 <= gi < ni - 0.15 and 0.15 <= gj < nj - 0.15:
            items.append((gi + gj + 0.2, "gauge", (gi, gj, v)))
    for depth, kind, pay in sorted(items, key=lambda t: -t[0]):
        z = 3 + (40 - depth) * 0.1
        if kind == "cell":
            ii, jj, v = pay
            _prism(ax, ii, jj, max(v, 0.3), x0, y0, c, k, rc(v), pk.shade(s.bg, -0.04), z)
        else:
            gi, gj, v = pay
            base = max(mm[int(gj), int(gi)], 0.3)
            x, y = _iso(gi, gj, base, x0, y0, c, k)
            ax.add_patch(Ellipse((x, y), 1.5, 0.65, facecolor=rc(v), edgecolor=s.ink2, lw=0.45, zorder=z + 0.05))


def candidate_d():
    """the same Seoul hour on two maps, same scale and colours: PARDIG (left) lights up the storm
    the gauges (caps) report, IMERG Final (right) barely does. No tube: the difference is the map."""
    fig, ax, s = pk.cover_canvas("paper")
    _grid_scene(ax, s, "pardig_nrt", 41, 78)
    _grid_scene(ax, s, "imerg_final", 119, 78)
    return fig


if __name__ == "__main__":
    paths = []
    for name, fn in (("a", candidate_a), ("b", candidate_b), ("c", candidate_c), ("d", candidate_d)):
        with pk.theme("light"):
            fig = fn()
        p = os.path.join(FIG, f"cover_{name}.png")
        pk.save_cover(fig, p)
        paths.append(p)
    pk.contact_sheet(paths, os.path.join(FIG, "covers.png"), title=TITLE)
    print("\n".join(paths))
