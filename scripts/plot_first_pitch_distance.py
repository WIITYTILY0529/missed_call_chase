"""Extra swings by how far outside the zone the first pitch was, from first_pitch_distance.csv."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.comparisons import FIRST_PITCH_GROUPS, SLOPE
from missed_call_chase.design import ROOT

INK, MUTED, GRID, BLUE = "#191919", "#666666", "#e6e6e6", "#257de0"
PANELS = (("all later", "All later out-of-zone pitches"), ("within 3 in", "Only later pitches within 3 inches of the first"))


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    t = pd.read_csv(ROOT / "outputs/tables/first_pitch_distance.csv", index_col=[0, 1])
    fig, axes = plt.subplots(1, 2, figsize=(13, 7), dpi=140, sharey=True, gridspec_kw={"left": 0.07, "right": 0.98, "top": 0.79, "bottom": 0.17, "wspace": 0.06})
    fig.text(0.07, 0.935, "Extra swings by how far outside the wrong strike was", fontsize=18, weight="bold")
    fig.text(0.07, 0.895, "Actual minus xSwing, after a wrong strike compared with after a correct ball. Bias-corrected, with 95% intervals.", color=MUTED)
    x = np.arange(len(FIRST_PITCH_GROUPS))
    for ax, (name, title) in zip(axes, PANELS):
        r, s = t.loc[name].loc[FIRST_PITCH_GROUPS] * 100, t.loc[(name, SLOPE)] * 100
        ax.errorbar(x, r["corrected"], yerr=[r["corrected"] - r["corrected_low"], r["corrected_high"] - r["corrected"]], fmt="o", ms=9, color=BLUE, elinewidth=2)
        for i, v in zip(x, r["corrected"]):
            ax.annotate(f"+{v:.1f}", (i, v), xytext=(9, 0), textcoords="offset points", va="center", weight="bold")
        ax.set_title(f"{title}\n", loc="left", fontsize=13, weight="bold", color=INK)
        ax.text(0, 1.02, f"Trend: +{s['corrected']:.1f} points per inch ({s['corrected_low']:.1f} to {s['corrected_high']:.1f})", transform=ax.transAxes, color=MUTED)
        ax.set_xticks(x, [f"{g}\nn = {n:,.0f}" for g, n in zip(FIRST_PITCH_GROUPS, r["pitches_after_wrong"] / 100)])
        ax.set_xlim(-0.5, len(x) - 0.3); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
        ax.set_xlabel("Inches the first pitch was outside the zone")
    axes[0].set_ylim(0, t["corrected_high"].max() * 105)
    axes[0].set_ylabel("Extra swings, points")
    fig.text(0.07, 0.03, "n = later pitches after a wrong strike. Designed after the main results were seen.", color=MUTED)
    fig.savefig(ROOT / "outputs/figures/first_pitch_distance.png")


if __name__ == "__main__":
    main()
