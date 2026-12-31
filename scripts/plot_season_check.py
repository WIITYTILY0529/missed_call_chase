"""Draw predicted against actual season chase rates from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, PRED, ACTUAL = "#191919", "#666666", "#e6e6e6", "#257de0", "#191919"
# Chosen before the results were seen
NAMED = {592450: "Aaron Judge", 514888: "Jose Altuve", 660271: "Shohei Ohtani", 665742: "Juan Soto", 595879: "Javier Báez",
         518692: "Freddie Freeman", 547180: "Bryce Harper", 521692: "Salvador Perez", 605141: "Mookie Betts", 608070: "José Ramírez"}


def main():
    g = pd.read_csv(ROOT / "outputs/tables/season_check.csv")
    b = g[(g["pitches"] >= 300) & (g["pitches_last"] >= 300)]
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(17, 7), dpi=130, gridspec_kw={"width_ratios": [1, 1, 1.05]})
    fig.subplots_adjust(left=0.045, right=0.985, top=0.77, bottom=0.1, wspace=0.27)
    fig.text(0.02, 0.945, "Predicted a season ahead, a batter's chase rate is typically off by 2.7 points", fontsize=18, weight="bold")
    fig.text(0.02, 0.9, f"{len(b):,} batter-seasons, 2016–2025, with at least 300 out-of-zone pitches in that season and the one before. "
             "Pitches after a wrong call are left out", fontsize=11, color=MUTED)
    for ax, c, title in ((axes[0], "next_season", "Trained on earlier seasons only"),
                         (axes[1], "same_season", "Also trained on his other games that season\n(partly told the answer)")):
        x, y = b[c] * 100, b["actual"] * 100
        ax.plot([5, 55], [5, 55], color=INK, lw=1)
        ax.plot(x, y, "o", ms=4, color=PRED, alpha=0.3, mew=0)
        ax.set(xlim=(5, 55), ylim=(5, 55), xlabel="Predicted chase rate", ylabel="Actual chase rate", aspect="equal")
        ax.set_title(title, loc="left", weight="bold")
        ax.text(0.04, 0.96, f"correlation {np.corrcoef(x, y)[0, 1]:.3f}\naverage miss {(x - y).abs().mean():.1f} points", transform=ax.transAxes, va="top")
        ax.xaxis.set_major_formatter("{x:.0f}%"); ax.yaxis.set_major_formatter("{x:.0f}%"); ax.grid(color=GRID, lw=0.8)
    ax = axes[2]
    d = g[g["season"].eq(2024) & g["batter"].isin(NAMED)].sort_values("actual").reset_index(drop=True)
    ax.hlines(d.index, d["next_season"] * 100, d["actual"] * 100, color="#bbbbbb", lw=2)
    ax.plot(d["next_season"] * 100, d.index, "o", ms=9, color=PRED, label="Predicted from earlier seasons")
    ax.plot(d["actual"] * 100, d.index, "o", ms=9, mfc="white", mec=ACTUAL, mew=2, label="Actual")
    ax.set_yticks(d.index, d["batter"].map(NAMED)); ax.tick_params(axis="y", colors=INK)
    ax.set_title("Ten batters chosen beforehand, 2024", loc="left", weight="bold", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, frameon=False)
    ax.set_xlabel("Chase rate"); ax.xaxis.set_major_formatter("{x:.0f}%"); ax.grid(axis="x", color=GRID, lw=0.8)
    for ax in axes:
        ax.set_axisbelow(True); ax.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/season_check.png")


if __name__ == "__main__":
    main()
