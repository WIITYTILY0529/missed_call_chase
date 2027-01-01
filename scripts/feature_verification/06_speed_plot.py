"""Draw the check of feature 06 from the saved tables."""

import importlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, SIDES

pitch_type = importlib.import_module("05_pitch_type_plot")
canvas, INK, MUTED, GRID, COLOR = (getattr(pitch_type, k) for k in ("canvas", "INK", "MUTED", "GRID", "COLOR"))
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/06_speed" for k in ("tables", "figures"))


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    step, edge, bins = (pd.read_csv(TABLES / f"speed_effect_by_{k}.csv") for k in ("step", "edge", "bin"))
    fig, axes = canvas("Faster breaking balls are chased more; faster fastballs and offspeed pitches are chased less",
                       "Out-of-zone pitches. Left: change in swing rate per extra 1 mph as more is held equal. Middle and right: against the same pitcher's same pitch type that season,\n"
                       "with batter, count and location held equal. Bars are 95% intervals.", (17, 6), 3, left=0.05)
    for i, g in enumerate(COLOR):
        t = step[step["set"].eq(g)]
        x = np.arange(4) + (i - 1) * 0.1
        axes[0].errorbar(x, t["points_per_mph"], yerr=[t["points_per_mph"] - t["low"], t["high"] - t["points_per_mph"]], color=COLOR[g], marker="o", ms=8, lw=2, elinewidth=1.5, label=g.capitalize())
        b = bins[bins["group"].eq(g)]
        axes[1].errorbar(b["mean_gap_mph"], b["points"], yerr=b["se"] * 1.96, color=COLOR[g], marker="o", ms=8, lw=2, elinewidth=1.5)
        e = edge[edge["set"].str.startswith(g)]
        x = np.arange(4) + (i - 1) * 0.27
        axes[2].bar(x, e["points_per_mph"], 0.25, color=COLOR[g])
        axes[2].errorbar(x, e["points_per_mph"], yerr=[e["points_per_mph"] - e["low"], e["high"] - e["points_per_mph"]], fmt="none", ecolor=INK, elinewidth=1)
    axes[0].set_xticks(range(4), ["Raw", "+ pitch type", "+ batter, count,\nlocation", "+ same\npitcher"]); axes[0].legend(frameon=False, loc="upper left")
    axes[0].set_ylabel("Points per extra 1 mph"); axes[1].set_ylabel("Points against his average speed"); axes[2].set_ylabel("Points per extra 1 mph")
    axes[1].set_xlabel("Speed against the pitcher's own average for that pitch (mph)"); axes[2].set_xticks(range(4), [e.capitalize() for e in SIDES])
    for ax, title in zip(axes, ("By what is held equal", "By size of the speed difference", "By edge")):
        ax.axhline(0, color=INK, lw=1); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_title(title, loc="left", weight="bold")
    fig.savefig(FIGURES / "speed_effect.png")


if __name__ == "__main__":
    main()
