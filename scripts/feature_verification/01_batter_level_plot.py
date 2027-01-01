"""Draw checks A, B and D of feature 01 from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY, BLUE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0"
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/01_batter_level" for k in ("tables", "figures"))


def canvas(title, subtitle, size, columns=1):
    fig, axes = plt.subplots(1, columns, figsize=size, dpi=140)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.76, bottom=0.13, wspace=0.25)
    fig.text(0.03, 0.935, title, fontsize=15, weight="bold")
    fig.text(0.03, 0.845, subtitle, fontsize=10, color=MUTED, linespacing=1.4)
    for ax in np.atleast_1d(axes):
        ax.set_axisbelow(True); ax.tick_params(length=0)
    return fig, axes


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    r = pd.read_csv(TABLES / "A_split_half.csv")
    h = pd.read_csv(TABLES / "A_split_half_levels.csv")
    fig, axes = canvas("A. A batter's level in one half of his games matches the other half",
                       f"{r.batter_seasons[0]:,} batter-seasons with 300+ out-of-zone pitches. Level in points above the season average.\n"
                       "Dots show one of 10 random splits; correlations are averages over the 10.", (12, 6.8), 2)
    for ax, c, t, i in ((axes[0], "half_2", "His own other half", 0), (axes[1], "random_batter", "Another batter's other half, same season", 1)):
        ax.plot([-30, 35], [-30, 35], color=INK, lw=1)
        ax.plot(h["half_1"] * 100, h[c] * 100, "o", ms=3.5, mew=0, alpha=0.3, color=BLUE if i == 0 else GREY)
        ax.set(xlim=(-30, 35), ylim=(-30, 35), xlabel="One random half of his games", ylabel="Other half", aspect="equal"); ax.grid(color=GRID, lw=0.8)
        ax.set_title(t, loc="left", weight="bold")
        v = r.loc[i, "estimate"]
        ax.text(0.04, 0.96, f"correlation {v if abs(v) >= 0.005 else 0:.2f}\n95% interval {r.low[i]:.2f} to {r.high[i]:.2f}", transform=ax.transAxes, va="top")
    fig.savefig(FIGURES / "A_split_half.png")

    b = pd.read_csv(TABLES / "B_shuffled_labels.csv").iloc[0]
    s = pd.read_csv(TABLES / "B_shuffled_labels_draws.csv")["r2_gain"] * 100
    fig, ax = canvas("B. The level helps only when it is attached to the right batter",
                     "Change in R² on unseen games against using the season average for everyone.\n"
                     "1,000 shuffles of levels among batters of the same season.", (10, 5.6))
    ax.hist(s, bins=20, color=GREY, edgecolor="white", lw=0.5)
    top = ax.get_ylim()[1]
    ax.vlines(b.gain_own * 100, 0, top * 0.85, color=BLUE, lw=3); ax.axvline(0, color=INK, lw=1)
    ax.text(b.gain_own * 100, top * 0.88, f"His own level\n{b.gain_own * 100:+.2f}", ha="center", weight="bold")
    ax.text(s.mean(), top * 1.0, f"Another batter's level\n{s.mean():+.2f} on average", ha="center", weight="bold")
    ax.text(0.03, top * 1.0, "Season average", color=MUTED)
    ax.set(xlim=(-2.3, 2.3), ylim=(0, top * 1.15), xlabel="Change in R², percentage points", ylabel="Shuffles"); ax.grid(axis="y", color=GRID, lw=0.8)
    fig.savefig(FIGURES / "B_shuffled_labels.png")

    d = pd.read_csv(TABLES / "D_level_models.csv").set_index("sample")
    rows = ["all", "800 or more", "300 to 799", "under 300 pitches"]
    names = ["All", "800 or more", "300 to 799", "Under 300"]
    fig, axes = canvas("D. One career level gives most of the gain; a level per season adds a little",
                       "Change in R² on unseen games, by out-of-zone pitches the batter saw that season. Bars are 95% intervals.\n"
                       "The two panels use different scales.", (12, 5.6), 2)
    for ax, c, t, color in ((axes[0], "career_minus_none", "Career level instead of no level", GREY),
                            (axes[1], "season_minus_career", "Season level instead of career level", BLUE)):
        v, lo, hi = (d.loc[rows, c + k] * 100 for k in ("", "_low", "_high"))
        y = np.arange(len(rows))[::-1]
        ax.errorbar(v, y, xerr=[v - lo, hi - v], fmt="o", ms=9, lw=2, color=color)
        for a, k in zip(v, y):
            ax.annotate(f"{a:+.2f}", (a, k), xytext=(0, 10), textcoords="offset points", ha="center")
        ax.axvline(0, color=INK, lw=1); ax.set_yticks(y, names); ax.set_ylim(-0.5, 3.6); ax.grid(axis="x", color=GRID, lw=0.8)
        ax.tick_params(axis="y", colors=INK); ax.set_title(t, loc="left", weight="bold"); ax.set_xlabel("Change in R², percentage points")
    axes[0].set_xlim(-0.1, 2.1)
    fig.savefig(FIGURES / "D_level_models.png")


if __name__ == "__main__":
    main()
