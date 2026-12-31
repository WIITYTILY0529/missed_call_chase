"""Draw the wrong-call test and its placebos from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
AFTER, BEFORE = "#257de0", "#f47230"
ROWS = [
    ("after_call", "observed", "After the call: observed"),
    ("after_call", "count_adjusted", "After the call: count-adjusted"),
    ("after_call", "fully_adjusted", "After the call: count, batter and pitch"),
    ("placebo_before_call", "fully_adjusted", "Before the call: count, batter and pitch"),
    ("placebo_before_call_over_3_in", "fully_adjusted", "Before the call: same, over 3 in outside"),
]


def main():
    r = pd.read_csv(ROOT / "outputs/tables/wrong_call_results.csv").set_index(["sample", "season", "measure"])
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 9), dpi=150)
    fig.text(0.03, 0.95, "Batters chase more after a wrong strike call, but they already did before it", fontsize=17, weight="bold")
    fig.text(0.03, 0.922, "Out-of-zone swing rate, wrong minus correct strike calls, MLB regular seasons 2015–2025; bars are 95% intervals",
             fontsize=11, color=MUTED)

    ax = fig.add_axes([0.27, 0.56, 0.43, 0.27])
    fig.text(0.03, 0.865, "1. All seasons", fontsize=12, weight="bold")
    for x, t in ((0.73, "After/before\nwrong strike"), (0.82, "After/before\ncorrect strike"), (0.91, "Difference\n(points)")):
        fig.text(x, 0.84, t, color=MUTED, fontsize=9, va="bottom")
    for i, (sample, kind, label) in enumerate(ROWS):
        d = r.loc[(sample, "all", f"{kind}_diff")]
        color = AFTER if sample == "after_call" else BEFORE
        ax.plot([d["low"] * 100, d["high"] * 100], [i, i], color=color, lw=2)
        ax.plot(d["estimate"] * 100, i, "o", color=color, ms=9)
        y = ax.get_position().y1 - (i + 0.5) / len(ROWS) * ax.get_position().height
        for x, m in ((0.73, "wrong"), (0.82, "correct")):
            fig.text(x, y, f"{r.loc[(sample, 'all', f'{kind}_{m}'), 'estimate']:.1%}", va="center")
        fig.text(0.91, y, f"{d['estimate'] * 100:+.2f}", va="center", weight="bold")
    ax.set_yticks(range(len(ROWS)), [x[2] for x in ROWS]); ax.set_ylim(len(ROWS) - 0.5, -0.5)

    fig.text(0.03, 0.475, "2. By season, with count, batter and pitch held equal", fontsize=12, weight="bold")
    low = fig.add_axes([0.06, 0.07, 0.91, 0.34])
    for sample, label, color, shift in (("after_call", "After the call", AFTER, -0.12),
                                        ("placebo_before_call", "Before the call (placebo)", BEFORE, 0.12)):
        d = r.xs((sample, "fully_adjusted_diff"), level=("sample", "measure")).drop("all")
        x = d.index.astype(int) + shift
        low.vlines(x, d["low"] * 100, d["high"] * 100, color=color, lw=2)
        low.plot(x, d["estimate"] * 100, "o", color=color, ms=8, label=label)
    low.set_xticks(range(2015, 2026)); low.yaxis.set_major_formatter("{x:+.0f}")
    low.axhline(0, color="#777777", lw=1); ax.axvline(0, color="#777777", lw=1)
    low.set_ylabel("Percentage points"); ax.set_xlim(-0.2, 2.2); ax.xaxis.set_major_formatter("{x:+.1f}")
    low.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2, frameon=False)
    low.grid(axis="y", color=GRID, lw=0.8); ax.grid(axis="x", color=GRID, lw=0.8)
    for a in (ax, low):
        a.set_axisbelow(True); a.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/wrong_call_effect.png")


if __name__ == "__main__":
    main()
