"""Draw the evidence for each input of the expected-swing model from the saved tables."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT

INK, MUTED, GRID, RAW, ADJ = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0"
EDGES = {"inside": "#257de0", "away": "#f47230", "high": "#00b894", "low": "#6a4ce2"}
NAMES = {"FF": "Four-seam", "SI": "Sinker", "FC": "Cutter", "SL": "Slider", "ST": "Sweeper", "SV": "Slurve", "CU": "Curve",
         "KC": "Knuckle curve", "CH": "Changeup", "FS": "Splitter", "KN": "Knuckleball"}


def main():
    t = ROOT / "outputs/tables"
    e, lost, b = (pd.read_csv(t / f"feature_{f}.csv") for f in ("effects", "importance", "batters"))
    get = lambda name: e[e["input"].eq(name)].set_index("value")
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9.5, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": INK, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(3, 3, figsize=(16, 14), dpi=140)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.05, hspace=0.42, wspace=0.24)
    fig.text(0.03, 0.965, "Every input of the expected-swing model is related to chasing; location, count and batter matter most",
             fontsize=18, weight="bold")
    fig.text(0.03, 0.943, "3,473,195 out-of-zone pitches with no wrong call so far in the plate appearance, 2015–2025. Bars are 95% intervals "
             "(often smaller than the dot)", fontsize=11, color=MUTED)
    handles = [plt.Line2D([], [], marker="o", ls="", ms=8, color=c) for c in (RAW, ADJ)]
    fig.legend(handles, ["Observed swing rate", "Swing rate with the other inputs held equal"], loc="upper left",
               bbox_to_anchor=(0.022, 0.935), ncol=2, frameon=False, fontsize=10.5)

    def dots(ax, d, x, labels):
        ax.plot(x, d["raw_rate"] * 100, "o", ms=7, color=RAW)
        ax.errorbar(x, d["adjusted_rate"] * 100, yerr=d["adjusted_se"] * 196, fmt="o", ms=7, lw=2, color=ADJ)
        ax.set_xticks(x, labels); ax.yaxis.set_major_formatter("{x:.0f}%")

    ax = axes[0, 0]
    k = lost[~lost["input"].str.startswith("count x")].iloc[::-1]
    ax.barh(range(len(k)), k["r2_lost"] * 100, height=0.6, color=INK)
    for i, v in enumerate(k["r2_lost"] * 100):
        ax.annotate(f"{v:.2f}", (v, i), xytext=(5, 0), textcoords="offset points", va="center")
    ax.set_yticks(range(len(k)), [n.replace("batter (level and response)", "batter (both parts)").replace("batter's two-strike response", "own two-strike\nresponse")
                                  .replace("handedness", "same hand") for n in k["input"]])
    ax.tick_params(axis="y", colors=INK); ax.set_xlim(0, 15)
    ax.set_title("1. Accuracy lost on unseen games without it\n(R², percentage points; the full model has 20.95)", loc="left", weight="bold")

    dots(axes[0, 1], get("count").loc[COUNTS], range(12), COUNTS)
    axes[0, 1].set_title("2. Count", loc="left", weight="bold")

    ax, d = axes[0, 2], get("location")
    for edge, color in EDGES.items():
        v = d.loc[[f"{edge}{i}" for i in range(9)], "adjusted_rate"] * 100
        ax.plot(range(9), v, "-o", lw=2, ms=5, color=color, label=edge.capitalize())
    ax.legend(frameon=False); ax.yaxis.set_major_formatter("{x:.0f}%")
    ax.set_xticks(range(9), ["0–1", "1–2", "2–3", "3–4.5", "4.5–6", "6–9", "9–12", "12–18", "18+"]); ax.set_xlabel("Inches outside the zone")
    ax.set_title("3. Location, other inputs held equal", loc="left", weight="bold")

    d = get("pitch type").drop("other").sort_values("adjusted_rate")
    dots(axes[1, 0], d, range(len(d)), [NAMES[c] for c in d.index])
    plt.setp(axes[1, 0].get_xticklabels(), rotation=40, ha="right", rotation_mode="anchor")
    axes[1, 0].set_yticks(range(20, 41, 5)); axes[1, 0].set_ylim(19, 39); axes[1, 0].set_title("4. Pitch type", loc="left", weight="bold")

    d = get("speed"); x = d.index.astype(float)
    dots(axes[1, 1], d, x, [f"{v:.1f}" for v in x]); axes[1, 1].set_ylim(20, 36)
    axes[1, 1].set_xlabel("Pitch speed, mph (middle of 3 mph bins)"); axes[1, 1].set_title("5. Speed", loc="left", weight="bold")

    dots(axes[1, 2], get("handedness").loc[["opposite", "same_hand"]], [0, 1], ["Opposite hands", "Same hand"])
    axes[1, 2].set_xlim(-0.7, 1.7); axes[1, 2].set_ylim(25, 31); axes[1, 2].set_title("6. Batter and pitcher handedness", loc="left", weight="bold")

    dots(axes[2, 0], get("extra fouls"), range(4), ["0", "1", "2", "3+"])
    axes[2, 0].set_ylim(36, 51); axes[2, 0].set_xlabel("Fouls after reaching two strikes")
    axes[2, 0].set_title("7. Extra fouls (two-strike pitches only)", loc="left", weight="bold")

    b = b[b["pitches"] >= 300]
    own = b.drop_duplicates("batter")["own_two_strike"] * 100
    for ax, v, title, unit in ((axes[2, 1], b["level_vs_season"] * 100, "8. Batter's level against the season average", "Batter-seasons"),
                               (axes[2, 2], own, "9. Batter's own two-strike response against the average", "Batters")):
        ax.hist(v, bins=np.arange(-26, 28, 2), color=ADJ, edgecolor="white", lw=1)
        ax.axvline(0, color=INK, lw=1); ax.set_xlabel("Percentage points"); ax.set_ylabel(unit); ax.xaxis.set_major_formatter("{x:+.0f}")
        ax.set_title(title, loc="left", weight="bold")
        ax.text(0.98, 0.95, f"middle 90%:\n{v.quantile(0.05):+.1f} to {v.quantile(0.95):+.1f}", transform=ax.transAxes, ha="right", va="top")
    for i, ax in enumerate(axes.flat):
        ax.grid(axis="x" if i == 0 else "y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    fig.savefig(ROOT / "outputs/figures/feature_evidence.png")


if __name__ == "__main__":
    main()
