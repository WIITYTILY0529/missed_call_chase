"""Draw the checks of feature 03 from the saved table."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#a8a8a8"
COLOR = {"0 strikes": "#257de0", "1 strike": "#f47230", "2 strikes": "#6a4ce2"}


def main():
    t = pd.read_csv(ROOT / "outputs/tables/feature_verification/03_two_strike_response/A_gain_by_count_group.csv").set_index("group")
    out = ROOT / "outputs/figures/feature_verification/03_two_strike_response"
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.4), dpi=140)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.75, bottom=0.11, wspace=0.42)
    fig.text(0.03, 0.935, "Batters' own habits matter most with two strikes, but almost as much with none", fontsize=16, weight="bold")
    fig.text(0.03, 0.855, "Gain in R² on unseen games from giving batters their own response in these counts, over the league's count effect for everyone.\n"
             "Bars are 95% intervals.", fontsize=10.5, color=MUTED, linespacing=1.4)
    panels = (("One group of counts at a time", ["2 strikes", "0 strikes", "1 strike", "0 balls", "3 balls", "1 ball", "2 balls"]),
              ("Two strikes only, or every count", ["2 strikes", "0, 1 and 2 strikes", "all 12 counts"]))
    names = {"0, 1 and 2 strikes": "Separate at\n0, 1 and 2 strikes", "all 12 counts": "Separate at\nall 12 counts"}
    for ax, (title, groups) in zip(axes, panels):
        for y, g in enumerate(groups[::-1]):
            r, c = t.loc[g] * 100, COLOR.get(g, GREY if "," not in g and "all" not in g else INK)
            ax.plot([r.low, r.high], [y, y], color=c, lw=2); ax.plot(r.gain, y, "o", ms=9, color=c)
            ax.annotate(f"{r.gain:.2f}", (r.gain, y), xytext=(0, 9), textcoords="offset points", ha="center")
        ax.set_yticks(range(len(groups)), [("2 strikes only\n(model now)" if "only" in title and g == "2 strikes" else names.get(g, g)) for g in groups[::-1]])
        ax.set(xlim=(0, 0.56), ylim=(-0.5, len(groups) - 0.4), xlabel="Gain in R², percentage points")
        ax.set_title(title, loc="left", weight="bold"); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    fig.savefig(out / "A_gain_by_count_group.png")


if __name__ == "__main__":
    main()
