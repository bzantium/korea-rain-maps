"""The post's cover (one 1600 x 900 PNG). Start from the closest layout in plotkit's
examples/covers.py and draw the post's one idea; see the plotkit skill's Covers section.
The cover carries no words at all: no title (it is printed next to the cover on the post, cards
and previews), no message line, no labels. The picture alone states the idea.

    uv run python analysis/cover.py      # docs/figures/cover_<name>.png and docs/figures/covers.png
"""
import os

import plotkit as pk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
TITLE = "POST TITLE"  # only for the contact sheet's card preview, never drawn on the cover


def candidate_a():
    fig, ax, s = pk.cover_canvas("paper")
    # DRAW: the one idea, with real proportions from docs/results.md; one accent element
    return fig


def candidate_b():
    fig, ax, s = pk.cover_canvas("night", glow=(80, 45))
    # DRAW: the same idea in a different layout
    return fig


def candidate_c():
    fig, ax, s = pk.cover_canvas("mint")
    # DRAW: a third layout and surface
    return fig


if __name__ == "__main__":
    paths = [pk.save_cover(f(), os.path.join(FIG, f"cover_{f.__name__}.png"))
             for f in (candidate_a, candidate_b, candidate_c)]
    print("wrote", pk.contact_sheet(paths, os.path.join(FIG, "covers.png"), title=TITLE))
