"""Draw checks A to C of feature 04 from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY, BLUE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0"
EDGE = {"inside": "#257de0", "away": "#f47230", "high": "#00b894", "low": "#6a4ce2"}
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/04_location" for k in ("tables", "figures"))


def canvas(title, subtitle, size, columns, left=0.08, **kw):
    fig, axes = plt.subplots(1, columns, figsize=size, dpi=140, **kw)
    fig.subplots_adjust(left=left, right=0.97, top=0.74, bottom=0.13, wspace=0.22)
    fig.text(0.03, 0.935, title, fontsize=15, weight="bold")
    fig.text(0.03, 0.84, subtitle, fontsize=10, color=MUTED, linespacing=1.4)
    for ax in np.atleast_1d(axes):
        ax.set_axisbelow(True); ax.tick_params(length=0)
    return fig, axes


def dots(ax, rows, label, unit=100, form="{:+.2f}"):
    for y, (v, lo, hi, color) in enumerate(rows[::-1]):
        ax.plot([lo * unit, hi * unit], [y, y], color=color, lw=2); ax.plot(v * unit, y, "o", ms=9, color=color)
        ax.annotate(form.format(v * unit), (v * unit, y), xytext=(0, 9), textcoords="offset points", ha="center")
    ax.set_ylim(-0.5, len(rows) - 0.4); ax.set_xlabel(label); ax.grid(axis="x", color=GRID, lw=0.8)


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    s, y = (pd.read_csv(TABLES / f"A_batter_{k}.csv").set_index("group") for k in ("split_half", "year_to_year"))
    fig, axes = canvas("A. Batters have their own edges, and they keep them", "A batter's chasing at an edge beyond his own level and the league's location values. Career halves are random halves of his games.\n"
                       "At least 50 pitches at that edge on both sides. Bars are 95% intervals.", (14, 5.4), 3, sharey=True)
    for ax, t, c, label, unit, form in ((axes[0], s, "correlation", "Correlation between career halves", 1, "{:.2f}"),
                                        (axes[1], y, "correlation", "Correlation between seasons", 1, "{:.2f}"),
                                        (axes[2], s, "true_sd", "Spread of true habits between batters (SD, points)", 100, "{:.1f}")):
        lo, hi = ("low", "high") if c == "correlation" else ("true_sd_low", "true_sd_high")
        dots(ax, [(t.loc[e, c], t.loc[e, lo], t.loc[e, hi], EDGE[e]) for e in EDGE], label, unit, form)
        ax.set_xlim(0, 1 if unit == 1 else 9)
    axes[0].set_yticks(range(4), [e.capitalize() for e in list(EDGE)[::-1]])
    fig.savefig(FIGURES / "A_batter_habits.png")

    c = pd.read_csv(TABLES / "A_batter_models.csv").set_index("measure")
    row = lambda k, color: (c.loc[k, "estimate"], c.loc[k, "low"], c.loc[k, "high"], color)
    fig, ax = canvas("A. His own edges add more accuracy than any count habit", "Change in R² on unseen games against the present model. Bars are 95% intervals; for another batter's edges, the range\n"
                     "of 1,000 shuffles among batters with 300+ pitches. For comparison, the two-strike response adds 0.30.", (11, 5), 1, left=0.25)
    dots(ax, [row("gain_edge", BLUE), row("gain_distance", BLUE), row("gain_edge_and_distance", BLUE), row("shuffled_edge_gain_300plus", GREY)],
         "Change in R², percentage points")
    ax.set_yticks(range(4), ["Another batter's edges", "Own, by edge and distance", "Own, by distance only", "Own, by edge (4 values)"]); ax.axvline(0, color=INK, lw=1)
    fig.savefig(FIGURES / "A_batter_models.png")

    d, q = pd.read_csv(TABLES / "B_league_by_season.csv"), pd.read_csv(TABLES / "B_league_year_to_year.csv")
    fig, axes = canvas("B. League location values move little each year; the largest drift is just above the zone",
                       "Out-of-zone swing rate with the other inputs held equal and the same mix of locations in every season. Each season fitted separately; bars are 95% intervals.\n"
                       f"The 36 groups move {q.mean_abs_change.mean() * 100:.1f} points a year on average. Correlation with the season before: {q.correlation_with_last.min():.3f} or higher.", (15, 6.2), 4, left=0.05, sharey=True)
    for ax, e in zip(axes, EDGE):
        for band, name, style in ((0, "0–1 in", "-"), (3, "3–4.5 in", "--"), (5, "6–9 in", ":")):
            g = d[d["location"].eq(f"{e}{band}")]
            ax.errorbar(g["season"], g["adjusted_rate"] * 100, yerr=g["se"] * 196, color=EDGE[e], lw=2, ls=style, marker="o", ms=4, elinewidth=1)
            ax.text(2015, g["adjusted_rate"].max() * 100 + 2, name, fontsize=9, color=MUTED)
        ax.set_title(e.capitalize(), loc="left", weight="bold"); ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_xticks(range(2015, 2026, 2)); ax.set_ylim(0, 65); ax.yaxis.set_major_formatter("{x:.0f}%")
    fig.savefig(FIGURES / "B_league_by_season.png")

    t = pd.read_csv(TABLES / "C_form.csv").set_index("form")
    fig, ax = canvas("C. Finer location groups help, mostly through the position along the edge", "Gain in R² on unseen games from correcting the 36-group model with finer groups, one kind at a time.\n"
                     "Bars are 95% intervals. Experiment 5 already uses position along the edge, separately for each count.", (11, 5.4), 1, left=0.25)
    order = ["exact distance", "corners", "position along the edge", "2-inch squares", "experiment 5's correction"]
    dots(ax, [(*t.loc[k, ["gain", "low", "high"]], INK if "exp" in k else BLUE) for k in order], "Gain in R², percentage points")
    ax.set_yticks(range(5), [k.capitalize() for k in order[::-1]]); ax.set_xlim(0, 2)
    fig.savefig(FIGURES / "C_form.png")


if __name__ == "__main__":
    main()
