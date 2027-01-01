"""Actual swing rate at every rounded xSwing value, from xswing_calibration_1pt.csv."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY, BLUE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0"
MIN_PITCHES = 500


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    c = pd.read_csv(ROOT / "outputs/tables/xswing_calibration_1pt.csv")
    total, c = c["pitches"].sum(), c[c["pitches"].ge(MIN_PITCHES)]
    x, y = c["rounded_xswing"], c["actual"] * 100
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 11), dpi=140, sharex=True, height_ratios=[4, 1], gridspec_kw={"left": 0.09, "right": 0.97, "top": 0.89, "bottom": 0.07, "hspace": 0.06})
    fig.text(0.09, 0.955, "Actual swing rate at every 1% of xSwing", fontsize=18, weight="bold")
    fig.text(0.09, 0.925, f"Each dot is all pitches whose xSwing rounds to that value, in games the model did not see. Values with under {MIN_PITCHES} pitches are left out.", color=MUTED)
    line = [min(x.min(), 0), x.max()]
    ax.plot(line, line, color=GREY, lw=1.5, label="Perfect prediction")
    ax.errorbar(x, y, yerr=196 * np.sqrt(c["actual"] * (1 - c["actual"]) / c["pitches"]), fmt="o", ms=5, color=BLUE, elinewidth=1, label="Actual swing rate, 95% interval")
    ax.set_ylabel("Actual swing rate"); ax.yaxis.set_major_formatter("{x:.0f}%"); ax.legend(frameon=False, loc="upper left")
    ax2.bar(x, c["pitches"] / 1000, 0.8, color=GREY)
    ax2.set_ylabel("Pitches, thousands"); ax2.set_xlabel("xSwing, rounded to the nearest 1%"); ax2.xaxis.set_major_formatter("{x:.0f}%")
    for a in (ax, ax2):
        a.grid(color=GRID, lw=0.8); a.set_axisbelow(True); a.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/xswing_calibration.png")
    miss = (y - x).abs()
    print(f"{len(c)} values, {x.min()} to {x.max()}, {c['pitches'].sum() / total:.2%} of pitches, {c['pitches'].min()} to {c['pitches'].max()} each")
    print("average miss weighted by pitches", np.average(miss, weights=c["pitches"]).round(2), "| over 0-90%:", miss[x.between(0, 90)].max().round(2), "at", x[miss[x.between(0, 90)].idxmax()])
    print(pd.DataFrame({"x": x, "actual": y.round(1), "n": c["pitches"]})[x.isin([-5, 0, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100])].to_string(index=False))


if __name__ == "__main__":
    main()
