"""Every comparison pitch: xSwing against what the batter did, with the least-squares line."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11.5, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    d = pd.read_parquet(ROOT / "data/interim/xswing_predictions.parquet")
    x, y = d["xswing"].to_numpy(), d["swing"].to_numpy(float)
    slope, intercept = np.polyfit(x, y, 1)
    r = np.corrcoef(x, y)[0, 1]
    pd.DataFrame({"pitches": [len(x)], "intercept": intercept, "slope": slope, "correlation": r, "r2_of_line": r**2}).to_csv(ROOT / "outputs/tables/xswing_regression.csv", index=False)
    print(len(x), "intercept", intercept.round(4), "slope", slope.round(4), "r", r.round(4), "R2", (r**2).round(4), "range", x.min().round(3), x.max().round(3), "swings", int(y.sum()))
    shown = y + np.random.default_rng(0).uniform(-0.11, 0.11, len(y))  # spread up and down only for the drawing
    fig = plt.figure(figsize=(13, 10), dpi=140, facecolor="white")
    fig.text(0.08, 0.95, f"All {len(x):,} pitches: xSwing and what the batter did", fontsize=19, weight="bold")
    fig.text(0.08, 0.90, "Each point is one out-of-zone pitch in a game the model did not see. The result is only ever swing (100%) or take (0%);\npoints are spread up and down so they can be seen. Darker means more pitches.", color=MUTED, linespacing=1.4)
    ax = fig.add_axes([0.08, 0.08, 0.89, 0.79])
    ax.plot(x * 100, shown * 100, ",", color=BLUE, alpha=0.06, rasterized=True)
    t = np.array([-35, 127])
    ax.plot(t, t, color=INK, lw=1.3, ls="--", zorder=5, label="Perfect prediction (actual = xSwing)")
    ax.plot(t, intercept * 100 + slope * t, color=ORANGE, lw=3, label=f"Regression line: actual = {intercept * 100:+.1f}% + {slope:.2f} × xSwing")
    ax.text(-36, 100, f"Swings\n{int(y.sum()):,}", va="center", weight="bold"); ax.text(129, 0, f"Takes\n{int(len(y) - y.sum()):,}", va="center", ha="right", weight="bold")
    ax.set_xlim(-38, 130); ax.set_ylim(-38, 130); ax.set_yticks(range(0, 101, 20)); ax.xaxis.set_major_formatter("{x:.0f}%"); ax.yaxis.set_major_formatter("{x:.0f}%")
    ax.set_xlabel("xSwing"); ax.set_ylabel("Actual result"); ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.66))
    fig.savefig(ROOT / "outputs/figures/xswing_all_pitches.png")


if __name__ == "__main__":
    main()
