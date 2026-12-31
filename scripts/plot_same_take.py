"""Draw the wrong-strike against correct-ball comparison from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
WRONG, BALL = "#257de0", "#f47230"


def main():
    t = pd.read_csv(ROOT / "outputs/tables/same_take_results.csv", dtype={"season": str}).set_index(["season", "measure"])
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": INK, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 6.4), dpi=150)
    fig.text(0.05, 0.93, "Batters chase more at the same edge after a wrong strike, and less after a correct ball", fontsize=17, weight="bold")
    fig.text(0.05, 0.89, "After taking a pitch over 1 inch outside, 2015–2025. Percentage points; bars are 95% intervals, before bias correction",
             fontsize=11, color=MUTED)

    fig.text(0.05, 0.8, "1. Swing rate against the batter's expected rate", fontsize=12, weight="bold")
    left = fig.add_axes([0.08, 0.12, 0.38, 0.57])
    for group, label, color, shift in (("after_wrong", "Taken pitch called a strike (wrong)", WRONG, -0.12),
                                       ("after_ball", "Taken pitch called a ball (correct)", BALL, 0.12)):
        for x, edge in enumerate(("same_edge", "other_edges")):
            r = t.loc[("all", f"{edge}_{group}")]
            left.errorbar(x + shift, r["estimate"] * 100, yerr=r["se"] * 196, fmt="o", ms=9, lw=2, color=color, label=label if x == 0 else None)
            left.annotate(f"{r['estimate'] * 100:+.2f}", (x + shift, r["estimate"] * 100), xytext=(-10 if shift < 0 else 10, 0),
                          textcoords="offset points", va="center", ha="right" if shift < 0 else "left", weight="bold")
    left.set_xticks([0, 1], ["Later pitch at the same edge", "Later pitch at another edge"]); left.set_xlim(-0.6, 1.6); left.set_ylim(-3, 5)
    fig.legend(*left.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.045, 0.785), ncol=2, frameon=False, fontsize=9)

    fig.text(0.54, 0.8, "2. Same-edge difference, wrong strike minus correct ball", fontsize=12, weight="bold")
    right = fig.add_axes([0.57, 0.12, 0.4, 0.57])
    d = t.xs("same_edge_diff", level="measure").drop("all")
    right.errorbar(d.index.astype(int), d["estimate"] * 100, yerr=d["se"] * 196, fmt="o", ms=8, lw=2, color=INK)
    right.set_xticks(range(2015, 2026)); right.set_ylim(-0.5, 8)
    for a in (left, right):
        a.axhline(0, color="#777777", lw=1); a.grid(axis="y", color=GRID, lw=0.8); a.set_axisbelow(True)
        a.tick_params(length=0); a.yaxis.set_major_formatter("{x:+.0f}")
    fig.savefig(ROOT / "outputs/figures/same_take_effect.png")


if __name__ == "__main__":
    main()
