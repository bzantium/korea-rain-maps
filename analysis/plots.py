"""Figures from results/*.tsv (and one raw JSON for the Seoul map) with plotkit: name.png and
name-dark.png in docs/figures/.

    uv run python analysis/plots.py            # docs/figures/
    uv run python analysis/plots.py <outdir>   # e.g. the blog's img/posts/20261228/
"""
import csv
import json
import os
import sys

import numpy as np

import plotkit as pk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
# The post's run; set RUN_TAG to draw the Seoul map from another run (captions describe the post's run).
RUN = os.path.join(ROOT, "results", "raw", os.environ.get("RUN_TAG", "cpu-2026-12-18"))
NAMES = {"pardig_nrt": "PARDIG NRT", "imerg_final": "IMERG Final", "imerg_early": "IMERG Early",
         "era5": "ERA5", "gauges": "Rain gauges", "pardig_lr": "PARDIG LR"}
HELD = "heldout_2024_2025"


def tsv(name):
    with open(os.path.join(ROOT, "results", f"{name}.tsv")) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def colors():
    t = pk.current()
    return {"pardig_nrt": t.blue, "imerg_final": t.orange, "imerg_early": t.aqua, "era5": t.gray,
            "gauges": t.ink}


def csi_by_intensity(size="blog"):
    rows = [r for r in tsv("detection") if r["split"] == HELD]
    ceil = {float(r["threshold_mmh"]): float(r["csi_gauge_pair"])
            for r in tsv("ceiling") if r["split"] == HELD}
    thr = [1.0, 4.0, 10.0, 20.0, 30.0]          # 0.1 mm/h has only 99 fine-step stations
    t, c = pk.current(), colors()
    fig, ax = pk.figure(size, title="PARDIG sees more of the rain at every intensity",
                        subtitle="Critical success index at 639 KMA gauges, hourly, June-September "
                                 "2024-2025 (years PARDIG did not train on)",
                        note="Source: korea-rain-maps, results/detection.tsv and ceiling.tsv; gauges: KMA", right=1.35)
    pk.style_axes(ax, "CSI (1 = perfect)", yfmt="{:.1f}")
    pk.category_axis(ax, [f"{x:g}" for x in thr], "rain at the gauge, at least (mm/h)")
    ax.set_ylim(0, 0.72)
    xs = range(len(thr))
    pk.line(ax, xs, [ceil[x] for x in thr], t.ink2, "One gauge vs another 10 km cell", None,
            markers=False, z=2)
    ax.lines[-1].set_linestyle((0, (3, 3)))
    for i, p in enumerate(["era5", "imerg_early", "imerg_final", "pardig_nrt"]):
        ys = [float(next(r["csi"] for r in rows if r["product"] == p and float(r["threshold_mmh"]) == x))
              for x in thr]
        pk.line(ax, xs, ys, c[p], NAMES[p], NAMES[p], z=3 + i)
    pk.value_label(ax, "gauge vs gauge, same cell", (0, ceil[1.0]), 0, 6, ha="left", color=t.ink2)
    return fig


def seoul_map(size="blog"):
    d = json.load(open(os.path.join(RUN, "e0c_seoul_map.json")))
    t = pk.current()
    fig, axs = pk.figure(size, height=4.7, ncols=2, wspace=0.08,
                         title="Both maps soften Seoul's worst hour; PARDIG keeps more of it",
                         subtitle="Hour ending 21:00 KST, 2022-08-08. Squares: map cells (0.1 deg). "
                                  "Circles: 74 KMA gauges. One colour scale.",
                         note="Source: korea-rain-maps, E0c; gauges: KMA", right=1.1)
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm
    cm = LinearSegmentedColormap.from_list("rain", [t.bg] + list(t.seq) + [t.orange])
    norm = PowerNorm(0.5, vmin=0, vmax=140)
    g = d["gauges"]
    order = np.argsort(g["mm"])
    for ax, p in zip(axs, ["pardig_nrt", "imerg_final"]):
        f = d[p]
        la, lo, mm = np.array(f["lat"]), np.array(f["lon"]), np.array(f["mm"], float)
        ext = (lo[0] - 0.05, lo[-1] + 0.05, la[0] - 0.05, la[-1] + 0.05)
        im = ax.imshow(mm, origin="lower", extent=ext, cmap=cm, norm=norm, interpolation="nearest",
                       zorder=1)
        ax.scatter(np.array(g["lon"])[order], np.array(g["lat"])[order], c=np.array(g["mm"])[order],
                   cmap=cm, norm=norm, s=pk.fs(46), edgecolors=t.ink, linewidths=0.6, zorder=3)
        ax.set_xlim(d["box"][2], d["box"][3]); ax.set_ylim(d["box"][0], d["box"][1])
        ax.set_aspect(1 / np.cos(np.deg2rad(37.55)))
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(t.axis)
        pk.panel_title(ax, f"{NAMES[p]}: wettest cell {np.nanmax(mm):.0f} mm")
    pk.colorbar(fig, im, axs[-1], "mm in the hour", fmt="{:.0f}", ticks=[0, 5, 20, 40, 80, 140])
    return fig


def heavy_ratio(size="blog"):
    rows = [r for r in tsv("heavy") if r["split"] == HELD and float(r["threshold_mmh"]) == 30.0]
    t, c = pk.current(), colors()
    order = ["pardig_nrt", "imerg_final", "imerg_early", "era5"]
    fig, ax = pk.figure(size, height=4.0,
                        title="In heavy hours every map reads low; PARDIG least",
                        subtitle="Median of gauge / map in hours when a gauge reads 30 mm/h or more, "
                                 "2024-2025 (2,759 gauge-hours); lower is better",
                        note="Source: korea-rain-maps, results/heavy.tsv; gauges: KMA", left=1.6, right=1.0)
    floor = float(rows[0]["floor_cell_mean_loo"])
    ys = list(range(len(order)))[::-1]
    for y, p in zip(ys, order):
        r = next(r for r in rows if r["product"] == p)
        v = float(r["median_ratio"])
        pk.bar(ax, y, v, 0.56, c[p], horizontal=True)
        pk.value_label(ax, f"{v:.1f}x", (v, y), 6, 0, ha="left", va="center", size=9)
    ax.axvline(floor, color=t.ink2, lw=pk.fs(1), ls=(0, (3, 3)), zorder=4)
    pk.category_axis(ax, [NAMES[p] for p in order][::-1], None, axis="y")
    pk.style_axes(ax, None, "gauge / map (x)", grid="x", yfmt=None, xfmt="{:.0f}")
    ax.set_xlim(0, 22)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_ylim(-0.5, len(order) - 0.1)
    pk.value_label(ax, f"{floor:.1f}x: what a perfect 10 km map would still read",
                   (floor, len(order) - 0.45), 4, 0, ha="left", va="center", color=t.ink2)
    return fig


FIGS = {
    "csi_by_intensity": (csi_by_intensity,
        "Lines of CSI against rain intensity at 639 KMA gauges in 2024-2025: PARDIG NRT is highest "
        "at every intensity (0.55 at 1 mm/h, 0.21 at 10 mm/h, 0.13 at 30 mm/h), IMERG Final next "
        "(0.38, 0.16, 0.02), then IMERG Early and ERA5; one gauge predicting another in the same "
        "cell reaches 0.66 at 1 mm/h."),
    "seoul_map": (seoul_map,
        "Two maps of the Seoul area for the hour ending 21:00 KST on 2022-08-08, with KMA gauges "
        "as circles on the same colour scale: the wettest gauges, up to 136.5 mm at Dongjak, sit in "
        "an east-west band; PARDIG NRT puts its heaviest cells (up to 40 mm) on that band, IMERG "
        "Final peaks at 15 mm."),
    "heavy_ratio": (heavy_ratio,
        "Bars of the median gauge-to-map ratio in hours with at least 30 mm/h at a gauge, "
        "2024-2025: PARDIG NRT 3.1x, IMERG Final 4.7x, IMERG Early 7.1x, ERA5 19x; a perfect "
        "10 km map would still read 1.3x."),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else FIG
    only = sys.argv[2:] or list(FIGS)
    for name in only:
        fn, alt = FIGS[name]
        r = pk.render_both(fn, name, out, alt=alt)
        print(name, "ok")
