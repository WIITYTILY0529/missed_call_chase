"""Draw checks A to D of feature 05 from the saved tables."""

import importlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT

location = importlib.import_module("04_location_plot")
canvas, dots, INK, MUTED, GRID, GREY = (getattr(location, k) for k in ("canvas", "dots", "INK", "MUTED", "GRID", "GREY"))
COLOR = {"fastball": "#257de0", "breaking": "#f47230", "offspeed": "#00b894"}
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/05_pitch_type" for k in ("tables", "figures"))


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    a = pd.read_csv(TABLES / "A_batter_correlations.csv").set_index(["check", "group"])
    c = pd.read_csv(TABLES / "A_batter_models.csv").set_index("measure")
    fig, axes = canvas("A. Batters have pitch-type habits, but most of the gain overlaps with their edges",
                       "Left and middle: chasing a pitch group beyond the batter's own level and the league's values, at least 50 pitches on both sides.\n"
                       "Right: change in R² on unseen games from the batter's own responses. Bars are 95% intervals; for another batter's types, the range of 1,000 shuffles.", (15, 5.2), 3)
    fig.subplots_adjust(wspace=0.5)
    for ax, k in zip(axes, ("career halves", "seasons")):
        dots(ax, [(*a.loc[(k, g), ["correlation", "low", "high"]], COLOR[g]) for g in COLOR], f"Correlation between {k}", 1, "{:.2f}")
        ax.set_xlim(0, 1); ax.set_yticks(range(3), [g.capitalize() for g in list(COLOR)[::-1]])
    rows = {"Own edges": "gain_edge", "Own types": "gain_type", "Own types, after edges": "gain_type_after_edge", "Another batter's types": "shuffled_type_gain_300plus"}
    dots(axes[2], [(*c.loc[v, ["estimate", "low", "high"]], GREY if "shuffled" in v else INK) for v in rows.values()], "Change in R², percentage points")
    axes[2].set_yticks(range(4), list(rows)[::-1]); axes[2].axvline(0, color=INK, lw=1)
    fig.savefig(FIGURES / "A_batter_habits.png")

    d = pd.read_csv(TABLES / "B_league_by_season.csv")
    fig, ax = canvas("B. The gap to fastballs stays within a few points every season", "Extra swing rate against a fastball at the same location, count and speed. Each season fitted separately;\nbars are 95% intervals.",
                     (10, 5.4), 1)
    for g in ("breaking", "offspeed"):
        t = d[d["group"].eq(g)]
        ax.errorbar(t["season"], t["effect_vs_fastball"] * 100, yerr=t["se"] * 196, color=COLOR[g], lw=2, marker="o", ms=7, elinewidth=1)
        ax.text(2025.25, t["effect_vs_fastball"].iloc[-1] * 100, g.capitalize(), va="center")
    ax.set_ylim(0, 15); ax.set_xlim(2014.6, 2026.4); ax.set_xticks(range(2015, 2026)); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_ylabel("Points above a fastball")
    fig.savefig(FIGURES / "B_league_by_season.png")

    t = pd.read_csv(TABLES / "C_form.csv").set_index("form")
    m = pd.read_csv(TABLES / "C_miss_by_edge.csv").set_index("group")
    fig, axes = canvas("C. The pitch-type effect depends on the edge", "Left: gain in R² on unseen games over three groups with one value each. Bars are 95% intervals.\n"
                       "Right: actual minus expected swing rate. Below 0, batters swing less than the model with one value per group expects.", (14, 5.6), 2, left=0.17)
    order = ["12 types", "group by strikes", "group by count", "group by edge", "group by count and edge", "group by location (36)"]
    dots(axes[0], [(*t.loc[k, ["gain", "low", "high"]], INK) for k in order], "Gain in R², percentage points")
    axes[0].set_yticks(range(6), [k.capitalize() for k in order[::-1]]); axes[0].set_xlim(0, 1.9)
    edges = ["inside", "away", "high", "low"]
    for i, g in enumerate(COLOR):
        x, v = np.arange(4) + (i - 1) * 0.27, m.loc[g, edges].to_numpy()
        axes[1].bar(x, v, 0.25, color=COLOR[g], label=g.capitalize())
        for p, q in zip(x, v):
            axes[1].annotate(f"{q:+.0f}", (p, q), xytext=(0, 3 if q > 0 else -12), textcoords="offset points", ha="center", fontsize=9)
    axes[1].axhline(0, color=INK, lw=1); axes[1].set_xticks(range(4), [e.capitalize() for e in edges]); axes[1].set_ylabel("Points"); axes[1].set_ylim(-29, 10)
    axes[1].legend(frameon=False, ncol=3, loc="lower left"); axes[1].grid(axis="y", color=GRID, lw=0.8)
    fig.savefig(FIGURES / "C_form.png")

    mix, s = pd.read_csv(TABLES / "D_mix_by_count.csv").set_index("count"), pd.read_csv(TABLES / "D_separation.csv").set_index("comparison")
    fig, axes = canvas("D. Raw gaps mix count, pitch type and location; fitting them together pulls them apart",
                       "Left: share of out-of-zone pitches by count. Others: a raw gap in swing rate and the part due to each input, in points. The parts add up to the raw gap.\n"
                       "Pitcher's counts are 0-1, 0-2 and 1-2. Location is negative because these pitches are thrown further outside or to edges chased less.", (18, 6), 4, left=0.04)
    fig.subplots_adjust(wspace=0.55)
    left = np.zeros(12)
    for g in COLOR:
        v = mix.loc[COUNTS, g].to_numpy() * 100
        axes[0].barh(range(12), v, 0.8, left=left, color=COLOR[g], edgecolor="white", lw=1.5, label=g.capitalize()); left += v
    axes[0].set_yticks(range(12), COUNTS); axes[0].invert_yaxis(); axes[0].xaxis.set_major_formatter("{x:.0f}%"); axes[0].set_xlim(0, 100)
    axes[0].legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1), fontsize=8, handlelength=1, columnspacing=1)
    parts = ["raw_gap", "count", "pitch type", "location", "speed, hand, fouls", "batters and rest"]
    for ax, k in zip(axes[1:], ("pitcher's counts against 0-0", "breaking against fastball", "offspeed against fastball")):
        v = s.loc[k, parts].to_numpy(float) * 100
        ax.barh(range(6), v, 0.6, color=[GREY] + [INK] * 5)
        for y, q in enumerate(v):
            ax.annotate(f"{q:+.1f}", (q, y), xytext=(4 if q >= 0 else -4, 0), textcoords="offset points", va="center", ha="left" if q >= 0 else "right")
        ax.set_yticks(range(6), ["Raw gap", "Count", "Pitch type", "Location", "Speed, hand, fouls", "Batters and rest"]); ax.invert_yaxis()
        ax.axvline(0, color=INK, lw=1); ax.set_xlim(-10, 27); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_title(k[0].upper() + k[1:], loc="left", weight="bold", fontsize=11); ax.set_xlabel("Points")
    fig.savefig(FIGURES / "D_separation.png")


if __name__ == "__main__":
    main()
