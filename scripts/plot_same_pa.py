"""Draw the same-plate-appearance test from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
RAW, CORRECTED = "#a8a8a8", "#257de0"


def bars(ax, x, d, prefix, color, label, horizontal=False):
    mid = d["estimate" if prefix == "" else "corrected"] * 100
    half = d["se" if prefix == "" else "corrected_se"] * 196
    kw = {"xerr" if horizontal else "yerr": half}
    ax.errorbar(*((mid, x) if horizontal else (x, mid)), **kw, fmt="o", ms=8, lw=2, color=color, label=label)


def main():
    t = pd.read_csv(ROOT / "outputs/tables/same_pa_results.csv", dtype={"season": str})
    t = t[t["sample"].eq("after_call")].set_index(["model", "season", "measure"])
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 9), dpi=150)
    fig.text(0.04, 0.95, "After a wrong strike call, batters chase about 1 point more in the same plate appearance", fontsize=17, weight="bold")
    fig.text(0.04, 0.922, "Out-of-zone swing rate minus the batter's own expected rate, percentage points, 2015–2025; bars are 95% intervals",
             fontsize=11, color=MUTED)

    fig.text(0.04, 0.865, "1. All seasons, by what is held equal", fontsize=12, weight="bold")
    ax = fig.add_axes([0.2, 0.54, 0.34, 0.26])
    rows = [("count", "fully_adjusted_diff", "Own average at the\nsame count (main)"), ("count", "same_game_diff", "Main, against the\nsame game"),
            ("count_and_pitch", "fully_adjusted_diff", "Own average, same\ncount and similar pitch")]
    d = pd.DataFrame([t.loc[(m, "all", k)] for m, k, _ in rows])
    y = pd.Series(range(len(rows)), dtype=float)
    bars(ax, y + 0.13, d, "", RAW, "Before bias correction", True)
    bars(ax, y - 0.13, d, "c", CORRECTED, "After bias correction", True)
    ax.set_yticks(y, [r[2] for r in rows]); ax.set_ylim(2.5, -0.5); ax.set_xlim(-0.3, 2.1)
    ax.axvline(0, color="#777777", lw=1); ax.grid(axis="x", color=GRID, lw=0.8); ax.xaxis.set_major_formatter("{x:+.1f}")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.19, 0.85), ncol=2, frameon=False)

    fig.text(0.6, 0.865, "2. The increase is where the wrong call was", fontsize=12, weight="bold")
    fig.text(0.6, 0.842, "Similar pitches, before bias correction", color=MUTED)
    ax = fig.add_axes([0.63, 0.54, 0.33, 0.27])
    for x, k in enumerate(("same_edge_rest", "other_edge_rest")):
        r = t.loc[("count_and_pitch", "all", k)]
        ax.bar(x, r["estimate"] * 100, width=0.45, color=RAW)
        ax.errorbar(x, r["estimate"] * 100, yerr=r["se"] * 196, color=INK, lw=1.5)
        ax.annotate(f"{r['estimate'] * 100:+.2f}", (x + 0.27, r["estimate"] * 100), va="center", weight="bold")
    ax.set_xticks([0, 1], ["Same edge as the wrong call", "Other edges"]); ax.set_xlim(-0.6, 1.7)
    ax.axhline(0, color="#777777", lw=1); ax.grid(axis="y", color=GRID, lw=0.8); ax.yaxis.set_major_formatter("{x:+.0f}")

    fig.text(0.04, 0.455, "3. By season, against the batter's own average at the same count", fontsize=12, weight="bold")
    low = fig.add_axes([0.06, 0.07, 0.91, 0.34])
    d = t.xs(("count", "fully_adjusted_diff"), level=("model", "measure")).drop("all")
    x = d.index.astype(int)
    bars(low, x - 0.1, d, "", RAW, "", False); bars(low, x + 0.1, d, "c", CORRECTED, "", False)
    low.axhline(0, color="#777777", lw=1); low.set_xticks(range(2015, 2026))
    low.grid(axis="y", color=GRID, lw=0.8); low.yaxis.set_major_formatter("{x:+.0f}")
    for a in fig.axes:
        a.set_axisbelow(True); a.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/same_pa_effect.png")


if __name__ == "__main__":
    main()
