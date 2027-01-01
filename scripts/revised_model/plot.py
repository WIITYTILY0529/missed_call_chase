"""Draw experiments 3 to 5 with the old and the revised model from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, SEASONS

INK, MUTED, GRID, OLD, NEW = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0"
ROWS = {"3 own average": "3. Own count-corrected average", "3 same game": "3. Same game", "3 same edge": "3. Same edge minus other edges",
        "4 same edge": "4. Same edge, wrong strike\nminus correct ball", "4 all later": "4. All later pitches", "5 any 0-3": "5. Within 3 inches",
        "5 any 0-3 minus 12+": "5. Within 3 minus beyond 12 inches"}


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                         "ytick.color": INK, "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    t = pd.read_csv(ROOT / "outputs/tables/revised_model/results.csv", dtype={"season": str})
    for c in t.columns[t.columns.str.contains("corrected|estimate")]:
        t[c] = t[c] * 100
    a = t[t["season"].eq("all")].set_index("measure")
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.4), dpi=140, width_ratios=[1.35, 1, 1])
    fig.subplots_adjust(left=0.13, right=0.985, top=0.75, bottom=0.1, wspace=0.2)
    fig.text(0.02, 0.935, "With the revised model the extra chasing is slightly smaller in most tests, and the pattern stays", fontsize=16, weight="bold")
    fig.text(0.02, 0.85, "Extra swings at out-of-zone pitches after a ball wrongly called a strike, in points, after bias correction. Grey: old model. Blue: revised model.\n"
                         "Bars are 95% intervals. Regular seasons 2015–2025.", color=MUTED, linespacing=1.4)

    def both(axis, x, rows, horizontal=False):
        for prefix, color, shift, label in (("old_", OLD, -0.13, "Old model"), ("", NEW, 0.13, "Revised model")):
            v, lo, hi = (rows[f"{prefix}{c}"].to_numpy() for c in ("corrected", "corrected_low", "corrected_high"))
            kw = dict(color=color, fmt="o", ms=8, lw=2, label=label)
            if horizontal:
                axis.errorbar(v, x + shift, xerr=[v - lo, hi - v], **kw)
            else:
                axis.errorbar(x + shift, v, yerr=[v - lo, hi - v], **kw)
            if not prefix and len(v) < 9:
                for p, q, h in zip(x, v, hi):
                    at = (h, p + shift) if horizontal else (p + shift, h)
                    axis.annotate(f"{q:+.1f}", at, xytext=(5, 0) if horizontal else (0, 4), textcoords="offset points", va="center" if horizontal else "bottom", ha="left" if horizontal else "center")

    both(ax[0], np.arange(7), a.loc[list(ROWS)], True)
    ax[0].set_yticks(range(7), ROWS.values()); ax[0].invert_yaxis(); ax[0].axvline(0, color=INK, lw=1); ax[0].set_xlabel("Points"); ax[0].set_title("The seven tests", loc="left", weight="bold")
    both(ax[1], np.arange(4), a.loc[[f"5 any {b}" for b in ("0-3", "3-6", "6-12", "12+")]])
    ax[1].set_xticks(range(4), ["0–3", "3–6", "6–12", "12+"]); ax[1].set_xlabel("Inches from the wrongly called pitch"); ax[1].set_title("Experiment 5, by distance", loc="left", weight="bold")
    both(ax[2], np.arange(11), t[t["measure"].eq("3 own average") & t["season"].ne("all")].sort_values("season"))
    ax[2].set_xticks(range(11), [f"’{s % 100}" for s in SEASONS]); ax[2].set_title("Experiment 3, own average by season", loc="left", weight="bold"); ax[2].legend(frameon=False, loc="upper right")
    for x in ax:
        x.grid(axis="x" if x is ax[0] else "y", color=GRID, lw=0.8); x.set_axisbelow(True); x.tick_params(length=0)
    for x in ax[1:]:
        x.axhline(0, color=INK, lw=1)
    fig.savefig(ROOT / "outputs/figures/revised_model/old_and_revised.png")


if __name__ == "__main__":
    main()
