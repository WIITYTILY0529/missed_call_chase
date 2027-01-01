"""Actual swing rates by batter and pitcher hand, and the figure of feature 07."""

import importlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, SEASONS, SIDES
from missed_call_chase.same_pa import COMPARISON, analysed, load_all
from pitch_groups import NAMES, group_types

pitch_type = importlib.import_module("05_pitch_type_plot")
canvas, INK, MUTED, GRID, GREY, COLOR = (getattr(pitch_type, k) for k in ("canvas", "INK", "MUTED", "GRID", "GREY", "COLOR"))
TABLES, FIGURES = (ROOT / f"outputs/{k}/feature_verification/07_same_hand" for k in ("tables", "figures"))


def rates():
    d = analysed(load_all(ROOT, SEASONS))
    group, d = group_types(d[d["status"].eq(COMPARISON)].reset_index(drop=True))
    d = d.assign(batter_side=np.where(d["stand"] == 1, "R", "L"), pitcher=np.where(d["throws"] == 1, "R", "L"),
                 group=np.array(NAMES)[group], edge=np.array(SIDES)[d["side_code"]])
    d = d[d["group"].ne("other")]
    parts = []
    for keys in ([], ["group"], ["group", "edge"]):
        t = d.groupby(["batter_side", "pitcher", *keys])["swing"].agg(pitches="size", swing_rate="mean").reset_index()
        t = t.assign(**{k: "all" for k in ("group", "edge") if k not in keys})
        parts.append(t.reindex(columns=["group", "edge", "batter_side", "pitcher", "pitches", "swing_rate"]))
    t = pd.concat(parts, ignore_index=True)
    t.to_csv(TABLES / "D_swing_rate_by_matchup.csv", index=False)
    print((t.pivot_table(index=["group", "edge"], columns=["batter_side", "pitcher"], values="swing_rate") * 100).round(1).to_string())
    print(t[t["group"].eq("all")].to_string(index=False))
    return t


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": INK, "ytick.color": MUTED, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False})
    t, a = rates(), pd.read_csv(TABLES / "A_same_batter_gap.csv")
    fig, axes = canvas("The pitcher's hand hardly matters overall, but flips which inside and away pitches are chased",
                       "Out-of-zone pitches. Left: actual swing rates. Right: the same batter against same-handed minus opposite-handed pitchers, with count, location and pitch group\n"
                       "held equal; average of left- and right-handed batting sides. Bars are 95% intervals.", (15, 6), 2, left=0.05, width_ratios=[1, 2.2])
    v = t[t["group"].eq("all")].set_index(["batter_side", "pitcher"])["swing_rate"] * 100
    for i, side in enumerate("LR"):
        for j, hand in enumerate("LR"):
            q = v[side, hand]
            axes[0].bar(i + (j - 0.5) * 0.36, q, 0.34, color=INK if side == hand else GREY)
            axes[0].annotate(f"{q:.1f}%", (i + (j - 0.5) * 0.36, q), xytext=(0, 4), textcoords="offset points", ha="center")
            axes[0].text(i + (j - 0.5) * 0.36, 1, f"vs {hand}HP", ha="center", color="white" if side == hand else INK, fontsize=9)
    axes[0].set_xticks([0, 1], ["Batting left", "Batting right"]); axes[0].set_ylim(0, 36); axes[0].yaxis.set_major_formatter("{x:.0f}%")
    axes[0].set_title("Actual swing rate (dark: same hand)", loc="left", weight="bold")
    a = a[a["batters"].eq("average")].set_index("pitches")
    for i, g in enumerate(COLOR):
        e, x = a.loc[[f"{g}, {s}" for s in SIDES]], np.arange(4) + (i - 1) * 0.27
        axes[1].bar(x, e["points"], 0.25, color=COLOR[g], label=g.capitalize())
        axes[1].errorbar(x, e["points"], yerr=[e["points"] - e["low"], e["high"] - e["points"]], fmt="none", ecolor=INK, elinewidth=1)
        for p, q, lo, hi in zip(x, e["points"], e["low"], e["high"]):
            axes[1].annotate(f"{q:+.0f}", (p, hi if q > 0 else lo), xytext=(0, 3 if q > 0 else -13), textcoords="offset points", ha="center", fontsize=9)
    axes[1].axhline(0, color=INK, lw=1); axes[1].set_ylim(-31, 38); axes[1].set_xticks(range(4), [s.capitalize() for s in SIDES]); axes[1].set_ylabel("Points, same minus opposite hand")
    axes[1].legend(frameon=False, loc="upper right"); axes[1].set_title("Same batter, by edge and pitch group", loc="left", weight="bold")
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.8)
    fig.savefig(FIGURES / "same_hand.png")


if __name__ == "__main__":
    main()
