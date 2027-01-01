"""One image that explains the xSwing model, from the tables of model_accuracy.py."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0", "#f47230"
T = ROOT / "outputs/tables"
STEPS = [("batter's level", "Batter's level, same\nkinds of pitches", ORANGE), ("count", "Count\n1-2", BLUE), ("location", "Location\n3–4.5 in away", BLUE),
         ("pitch group", "Pitch group\nbreaking ball", BLUE), ("own strikes", "His 2-strike\nresponse", ORANGE), ("own edge", "His response\nto away pitches", ORANGE)]


def box(ax, x, w, title, text, color):
    ax.add_patch(FancyBboxPatch((x, 0.05), w, 0.9, boxstyle="round,pad=0,rounding_size=0.06", fc="white", ec=color, lw=2, mutation_aspect=0.13, clip_on=False))
    ax.text(x + w / 2, 0.70, title, ha="center", va="center", weight="bold", fontsize=11.5)
    ax.text(x + w / 2, 0.33, text, ha="center", va="center", fontsize=9.5, color=MUTED, linespacing=1.35)


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    a = pd.read_csv(T / "xswing_accuracy.csv").set_index("measure")["value"]
    fig = plt.figure(figsize=(18, 12), dpi=130, facecolor="white")
    fig.text(0.04, 0.955, "xSwing: how likely is this batter to swing at this out-of-zone pitch?", fontsize=23, weight="bold")
    fig.text(0.04, 0.925, "The sum of six parts, learned from 3.47 million out-of-zone pitches with no earlier wrong call in the plate appearance (2015–2025). Each game is predicted without using that game.", fontsize=12, color=MUTED)

    ax = fig.add_axes([0.04, 0.775, 0.93, 0.125]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    parts = [("Batter's level", "his usual chase rate\nthat season", ORANGE), ("Count", "12 counts, separately\nfor each season", BLUE), ("Location", "180 regions: edge, distance\nand position along the edge", BLUE),
             ("Pitch group × location", "fastball, breaking ball,\noffspeed in 36 regions", BLUE), ("His strike response", "how much more he swings at\n0, 1 and 2 strikes", ORANGE), ("His edge response", "inside, away,\nhigh, low", ORANGE)]
    for i, p in enumerate(parts):
        box(ax, i * 0.1685, 0.15, *p)
        if i:
            ax.text(i * 0.1685 - 0.0093, 0.5, "+", ha="center", va="center", fontsize=20, weight="bold")
    fig.text(0.04, 0.75, "■", color=ORANGE, fontsize=13); fig.text(0.053, 0.751, "the batter's own", fontsize=11)
    fig.text(0.145, 0.75, "■", color=BLUE, fontsize=13); fig.text(0.158, 0.751, "the same for every batter in the league", fontsize=11)

    # Worked example
    e = pd.read_csv(T / "xswing_example.csv").set_index("batter")
    r = e.iloc[0] * 1
    ax = fig.add_axes([0.06, 0.40, 0.57, 0.27])
    level = r["league average"] * 100
    ax.bar(0, level, 0.62, color=GREY); ax.text(0, level + 1.2, f"{level:.1f}%", ha="center", weight="bold")
    for i, (k, _, color) in enumerate(STEPS, 1):
        v = r[k] * 100
        ax.bar(i, v, 0.62, bottom=level, color=color); ax.plot([i - 0.69, i + 0.31], [level, level], color=MUTED, lw=0.8)
        ax.text(i, max(level, level + v) + 1.2, f"{v:+.1f}", ha="center", weight="bold"); level += v
    ax.bar(7, level, 0.62, color=INK); ax.text(7, level + 1.2, f"{level:.1f}%", ha="center", weight="bold", fontsize=13)
    ax.set_xticks(range(8), ["League\naverage", *[s[1] for s in STEPS], "xSwing"], color=INK); ax.set_ylim(0, 66); ax.yaxis.set_major_formatter("{x:.0f}%")
    ax.set_title("Example: Aaron Judge in 2024, 1-2 count, breaking ball 3–4.5 inches off the away edge at mid-height", loc="left", weight="bold", fontsize=13, pad=12)

    ax2 = fig.add_axes([0.72, 0.40, 0.25, 0.27])
    v = e["xswing"].to_numpy() * 100
    ax2.barh(range(3), v, 0.55, color=[INK, GREY, GREY])
    for i, q in enumerate(v):
        ax2.text(q + 1, i, f"{q:.1f}%", va="center", weight="bold")
    ax2.set_yticks(range(3), e.index, color=INK); ax2.invert_yaxis(); ax2.set_xlim(0, 88); ax2.xaxis.set_major_formatter("{x:.0f}%")
    ax2.set_title("The same pitch, other batters (2024)", loc="left", weight="bold", fontsize=13, pad=12)

    # Map
    ax3 = fig.add_axes([0.06, 0.055, 0.25, 0.265])
    g = pd.read_csv(T / "xswing_by_location.csv")
    grid = g[g["x"].abs().le(23) & g["z"].between(-13, 35)].pivot(index="z", columns="x", values="mean").reindex(index=np.arange(-13, 36, 2), columns=np.arange(-23, 24, 2))
    cmap = LinearSegmentedColormap.from_list("b", ["#f2f7fd", "#9cc4f2", "#257de0", "#0d3f7a"])
    im = ax3.imshow(grid.to_numpy() * 100, origin="lower", extent=[-24, 24, -14, 36], cmap=cmap, vmin=0, vmax=70, aspect="equal")
    ax3.add_patch(Rectangle((-8.5, 0), 17, 22, fc="white", ec=INK, lw=2)); ax3.text(0, 11, "strike zone\n(not used)", ha="center", va="center", color=MUTED, fontsize=9)
    ax3.set_xticks([-20, 20], ["away", "inside"]); ax3.set_yticks([]); ax3.spines[:].set_visible(False); ax3.tick_params(length=0)
    bar = fig.colorbar(im, ax=ax3, shrink=0.8, pad=0.03, format="{x:.0f}%"); bar.outline.set_visible(False); bar.ax.tick_params(length=0)
    ax3.set_title("Average xSwing by location", loc="left", weight="bold", fontsize=13, pad=10)

    # Calibration
    ax4 = fig.add_axes([0.39, 0.085, 0.24, 0.235])
    c = pd.read_csv(T / "xswing_calibration_1pt.csv")
    c = c[c["pitches"].ge(500)]
    ax4.plot([-21, 102], [-21, 102], color=GREY, lw=1.5); ax4.plot(c["rounded_xswing"], c["actual"] * 100, "o", ms=3.5, color=BLUE)
    ax4.text(66, 50, "perfect\nprediction", color=MUTED, fontsize=9)
    ax4.set_xlabel("xSwing"); ax4.set_ylabel("Actual swing rate"); ax4.xaxis.set_major_formatter("{x:.0f}%"); ax4.yaxis.set_major_formatter("{x:.0f}%"); ax4.grid(color=GRID, lw=0.8); ax4.set_axisbelow(True)
    ax4.set_title("Predicted and actual, unseen games", loc="left", weight="bold", fontsize=13, pad=10)
    ax4.text(-22, 101, "Each dot: all pitches whose\nxSwing rounds to that 1%", color=MUTED, fontsize=9, va="top")

    ax5 = fig.add_axes([0.70, 0.055, 0.27, 0.285]); ax5.axis("off"); ax5.set_xlim(0, 1); ax5.set_ylim(0, 1)
    ax5.text(0, 0.96, "How good is it?", weight="bold", fontsize=13)
    for i, (big, text) in enumerate(((f"{a['r2'] * 100:.1f}%", "R² on single pitches (each a swing or a take),\nin games the model did not see"),
                                     (f"{a['r2 of 1% group averages'] * 100:.1f}%", "R² on the average of each 1% group\n(the plot on the left)"),
                                     (f"{a['correlation of batter-season rates']:.2f}", "correlation with a batter's actual season chase rate\n(300+ pitches; uses his other games that season)"),
                                     (f"{a['largest average error by count x season'] * 100:.1f} pts", "largest average error at any count in any season"))):
        ax5.text(0, 0.83 - i * 0.165, big, fontsize=19, weight="bold", color=BLUE, va="center"); ax5.text(0.30, 0.83 - i * 0.165, text, va="center", fontsize=10, linespacing=1.3)
    ax5.text(0, 0.08, "Left out: speed, the pitcher's hand, fouls with two strikes, the umpire.\nIt is a straight sum, so 9% of pitches get an xSwing below 0%\n(batters swung at 1.2% of them).", color=MUTED, fontsize=10, va="center", linespacing=1.4)
    for x in (ax, ax2):
        x.grid(axis="y" if x is ax else "x", color=GRID, lw=0.8); x.set_axisbelow(True)
    for x in (ax, ax2, ax4):
        x.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/xswing_model.png")


if __name__ == "__main__":
    main()
