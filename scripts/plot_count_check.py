"""Draw the count check and the batter check as one figure from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
STRIKES = {0: "#257de0", 1: "#f47230", 2: "#00b894"}


def main():
    t = ROOT / "outputs/tables"
    rates = pd.read_csv(t / "count_swing_rates.csv")
    effects = pd.read_csv(t / "count_effect_by_control.csv")
    career = pd.read_csv(t / "two_strike_gap_by_batter.csv")
    s = pd.read_csv(t / "two_strike_gap_summary.csv", index_col="measure")["value"]
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 9.6), dpi=150)
    top = fig.add_gridspec(1, 4, left=0.06, right=0.98, top=0.83, bottom=0.55, wspace=0.12)
    low = fig.add_gridspec(1, 2, left=0.06, right=0.98, top=0.39, bottom=0.07, wspace=0.16)
    fig.text(0.06, 0.955, "Batters chase more with two strikes than at 0-0, in every season from 2015 to 2025",
             fontsize=17, weight="bold")
    fig.text(0.06, 0.928, "Swing rate on out-of-zone pitches, MLB regular seasons 2015–2025", fontsize=11, color=MUTED)

    fig.text(0.06, 0.875, "1. By season and count, with batter and pitch held equal", fontsize=12, weight="bold")
    by = rates[rates["season"].ne("all")].assign(season=lambda d: d["season"].astype(int))
    ref = None
    for b in range(4):
        ax = ref = fig.add_subplot(top[b], sharey=ref)
        for k, color in STRIKES.items():
            d = by[by["count"].eq(f"{b}-{k}")]
            ax.plot(d["season"], d["adjusted_rate"] * 100, color=color, lw=2, marker="o", ms=4.5, label=f"{k} strike{'s' * (k != 1)}")
            ax.annotate(f"{b}-{k}", (2025, d["adjusted_rate"].iloc[-1] * 100), xytext=(7, 0),
                        textcoords="offset points", va="center", fontsize=9)
        ax.set(xlim=(2014.5, 2026.6), ylim=(0, 52), xticks=[2015, 2020, 2025])
        ax.set_title(f"{b} ball{'s' * (b != 1)}", loc="left", fontsize=10, color=MUTED)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter("{x:.0f}%")
        ax.tick_params(length=0, labelleft=b == 0)
    fig.legend(*ref.get_legend_handles_labels(), loc="upper right", bbox_to_anchor=(0.985, 0.9), ncol=3, frameon=False)

    ax = fig.add_subplot(low[0])
    fig.text(0.06, 0.465, "2. Is it just which batters reach each count? No", fontsize=12, weight="bold")
    fig.text(0.06, 0.443, "Difference in swing rate from 0-0, percentage points", color=MUTED)
    styles = {"nothing": ("Nothing held equal", "o", "#a8a8a8"), "batter": ("Same batter and season", "s", "#666666"),
              "batter and pitch": ("Same batter, season and similar pitch", "D", "#191919")}
    for i, (key, (label, marker, color)) in enumerate(styles.items()):
        d = effects[effects["held_equal"].eq(key)].set_index("count").loc[COUNTS[1:]]
        ax.scatter([x + (i - 1) * 0.22 for x in range(11)], d["diff_vs_0-0"] * 100, marker=marker, s=34, color=color, label=label, zorder=3)
    ax.axhline(0, color="#999999", lw=1)
    ax.set_xticks(range(11), COUNTS[1:]); ax.set_ylim(-14, 40)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.yaxis.set_major_formatter("{x:+.0f}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.09), ncol=3, frameon=False, fontsize=9, columnspacing=1.2, handletextpad=0.2)

    ax = fig.add_subplot(low[1])
    x0 = ax.get_position().x0
    fig.text(x0, 0.465, "3. Do individual batters differ? Yes, in size", fontsize=12, weight="bold")
    fig.text(x0, 0.443, f"Two-strike minus 0-0 swing rate per batter, similar pitches; above zero for {(career['gap'] > 0).sum()} of {len(career)} batters", color=MUTED)
    ax.hist(career["gap"] * 100, bins=range(-10, 62, 2), color="#8c8c8c", edgecolor="white", lw=1.2)
    ax.axvline(0, color=INK, lw=1); ax.axvline(s["mean_gap"] * 100, color=INK, lw=1.5, ls=(0, (4, 3)))
    ax.annotate(f"average {s['mean_gap'] * 100:+.1f}", (s["mean_gap"] * 100, 1), xycoords=("data", "axes fraction"),
                xytext=(6, -4), textcoords="offset points", va="top")
    ax.annotate("no difference", (0, 1), xycoords=("data", "axes fraction"), xytext=(-6, -4), textcoords="offset points", va="top", ha="right")
    ax.set(xlabel="Percentage points", ylabel="Batters", xlim=(-14, 60), ylim=(0, 130))
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)

    (ROOT / "outputs/figures").mkdir(exist_ok=True)
    fig.savefig(ROOT / "outputs/figures/count_check.png")


if __name__ == "__main__":
    main()
