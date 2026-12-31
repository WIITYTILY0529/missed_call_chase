"""Draw the distance comparison from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BANDS = ["0-3", "3-6", "6-12", "12+"]


def main():
    t = pd.read_csv(ROOT / "outputs/tables/distance_results.csv").set_index(["edge", "measure", "band"]).sort_index()
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": INK, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 6.4), dpi=150)
    fig.text(0.05, 0.93, "The closer a pitch is to the wrongly called one, the more batters chase it", fontsize=17, weight="bold")
    fig.text(0.05, 0.89, "Out-of-zone pitches later in the plate appearance, 2015–2025. Percentage points; bars are 95% intervals, before bias correction",
             fontsize=11, color=MUTED)
    panels = (([0.08, 0.13, 0.38, 0.56], "1. Swing rate against the batter's expected rate",
               (("any", "after_wrong", "Taken pitch called a strike (wrong)", "#257de0"), ("any", "after_ball", "Taken pitch called a ball (correct)", "#f47230"))),
              ([0.57, 0.13, 0.4, 0.56], "2. Difference, wrong strike minus correct ball",
               (("any", "diff", "All later pitches", INK), ("same", "diff", "Same edge only", "#9a9a9a"))))
    for box, title, series in panels:
        ax = fig.add_axes(box)
        fig.text(box[0] - 0.03, 0.8, title, fontsize=12, weight="bold")
        for i, (edge, measure, label, color) in enumerate(series):
            r, shift = t.loc[(edge, measure)].loc[BANDS], (-0.1, 0.1)[i]
            x = [k + shift for k in range(4)]
            ax.errorbar(x, r["estimate"] * 100, yerr=r["se"] * 196, fmt="o", ms=9, lw=2, color=color, label=label)
            for a, b in zip(x, r["estimate"] * 100):
                ax.annotate(f"{b:+.1f}" if abs(b) >= 0.05 else "0.0", (a, b), xytext=(-9 if i == 0 else 9, 8 if abs(b) < 0.05 else 0), textcoords="offset points", va="center",
                            ha="right" if i == 0 else "left", fontsize=9)
        ax.set_xticks(range(4), ["0–3 in", "3–6 in", "6–12 in", "Over 12 in"]); ax.set_xlim(-0.6, 3.6)
        ax.set_xlabel("Distance from the taken pitch")
        ax.axhline(0, color="#777777", lw=1); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.tick_params(length=0); ax.yaxis.set_major_formatter("{x:+.0f}")
        fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(box[0] - 0.035, 0.785), ncol=2, frameon=False, fontsize=9)
    fig.savefig(ROOT / "outputs/figures/distance_effect.png")


if __name__ == "__main__":
    main()
