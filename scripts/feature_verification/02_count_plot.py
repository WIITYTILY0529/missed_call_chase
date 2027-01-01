"""Draw checks A to D of feature 02 from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT

INK, MUTED, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#a8a8a8"
STRIKE = ["#257de0", "#f47230", "#6a4ce2"]
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/02_count" for k in ("tables", "figures"))


def canvas(title, subtitle, size, columns=1, **kw):
    fig, axes = plt.subplots(1, columns, figsize=size, dpi=140, **kw)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.12, wspace=0.22)
    fig.text(0.03, 0.935, title, fontsize=15, weight="bold")
    fig.text(0.03, 0.845, subtitle, fontsize=10, color=MUTED, linespacing=1.4)
    for ax in np.atleast_1d(axes):
        ax.set_axisbelow(True); ax.tick_params(length=0)
    return fig, axes


def by_count(name, title, subtitle):
    t = pd.read_csv(TABLES / f"{name}.csv").query("n >= 100").iloc[::-1].reset_index(drop=True)
    color = [STRIKE[int(c[0] if "strike" in c else c[2])] for c in t["count"]]
    fig, axes = canvas(title, subtitle, (12, 7.2), 2, sharey=True)
    for ax, c, lo, hi, k, label in ((axes[0], "correlation", "low", "high", 1, "Correlation"),
                                    (axes[1], "true_sd", "true_sd_low", "true_sd_high", 100, "Spread of true deviations between batters (SD, points)")):
        for i, r in t.iterrows():
            ax.plot([r[lo] * k, r[hi] * k], [i, i], color=color[i], lw=2); ax.plot(r[c] * k, i, "o", ms=8, color=color[i])
        ax.set_xlabel(label); ax.grid(axis="x", color=GRID, lw=0.8); ax.axhline(2.5, color="#bbbbbb", lw=1)
    axes[0].set_xlim(0, 1); axes[1].set_xlim(0, 7)
    axes[0].set_yticks(t.index, [f"{c}  (n = {n:,})" for c, n in zip(t["count"], t["n"])]); axes[0].tick_params(axis="y", colors=INK)
    fig.subplots_adjust(left=0.13)
    fig.savefig(FIGURES / f"{name}.png")


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    note = "Deviation: a batter's chasing at a count beyond his own level and the league's count effect. Blue: 0 strikes, orange: 1, purple: 2.\n"
    by_count("A_batter_split_half", "A. Batters' own count habits repeat between random halves of their games",
             note + "n = batters with 50+ pitches at that count in each half. Bars are 95% intervals; 3-0 has too few batters to show.")
    by_count("B_batter_year_to_year", "B. They also repeat from one season to the next, less closely",
             note + "n = pairs of seasons with 50+ pitches at that count in both. Bars are 95% intervals; 2-0, 3-0 and 3-1 have too few pairs.")

    c = pd.read_csv(TABLES / "C_batter_models.csv").set_index("measure")
    fig, ax = canvas("C. Batters' own count habits add a little accuracy, if they belong to the right batter",
                     "Change in R² on unseen games against giving every batter the league's count effect. Bars are 95% intervals;\n"
                     "for the shuffled profiles, the range of 1,000 shuffles among batters with 300+ pitches.", (10, 5))
    names = ["Own two-strike response (model now)", "Own response at all 12 counts", "Another batter's 12-count response"]
    keys = ["two_strikes_minus_none", "all_12_minus_none", "shuffled_profile_gain_300plus"]
    for y, (k, color) in enumerate(zip(keys[::-1], (GREY, STRIKE[0], STRIKE[2]))):
        r = c.loc[k] * 100
        ax.plot([r.low, r.high], [y, y], color=color, lw=2); ax.plot(r.estimate, y, "o", ms=10, color=color)
        ax.annotate(f"{r.estimate:+.2f}", (r.estimate, y), xytext=(0, 12), textcoords="offset points", ha="center")
    ax.axvline(0, color=INK, lw=1); ax.set_yticks(range(3), names[::-1]); ax.tick_params(axis="y", colors=INK)
    ax.set(ylim=(-0.5, 2.6), xlim=(-0.7, 0.7), xlabel="Change in R², percentage points"); ax.grid(axis="x", color=GRID, lw=0.8)
    fig.subplots_adjust(left=0.29)
    fig.savefig(FIGURES / "C_batter_models.png")

    s, y2y = pd.read_csv(TABLES / "D_league_by_season.csv"), pd.read_csv(TABLES / "D_league_year_to_year.csv")
    s["points"], s["bar"] = s["adjusted_rate"] * 100, s["se"] * 196
    fig, axes = canvas(f"D. League counts move {y2y.mean_abs_change.mean() * 100:.1f} points a year on average, but two-strike counts drift down",
                       "Out-of-zone swing rate with batter and pitch held equal and the same mix of counts in every season. Each season fitted separately;\n"
                       f"bars are 95% intervals. Correlation with the season before, across the 12 counts: {y2y.correlation_with_last.min():.3f} or higher.", (14, 7), 3, sharey=True)
    for k, ax in enumerate(axes):
        for b, style in enumerate(("-", "--", "-.", ":")):
            g = s[s["count"].eq(f"{b}-{k}")]
            ax.errorbar(g["season"], g["points"], yerr=g["bar"], color=STRIKE[k], lw=2, ls=style, marker="o", ms=4, elinewidth=1)
            shift = {"1-0": 6, "2-0": -6, "1-1": -6, "2-1": 6, "0-1": -3, "1-2": -5, "2-2": 9, "3-2": 1}.get(f"{b}-{k}", 0)
            ax.annotate(f"{b}-{k}", (2025, g["points"].iloc[-1]), xytext=(10, shift), textcoords="offset points", va="center", weight="bold")
        ax.set_title(f"{k} strike{'s' * (k != 1)}", loc="left", weight="bold"); ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_xticks(range(2015, 2026, 2)); ax.set_xlim(2014.5, 2026.3); ax.yaxis.set_major_formatter("{x:.0f}%")
    axes[0].set_ylim(0, 50)
    fig.savefig(FIGURES / "D_league_by_season.png")


if __name__ == "__main__":
    main()
