"""One image that explains the experiments and their results, from results.csv."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

INK, MUTED, GRID, GREY, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#257de0", "#f47230"


def sequence(ax, y, color, call, name):
    """One plate appearance as a row of pitches; the second one is the taken pitch being compared."""
    for i, x in enumerate((0.9, 2.3, 3.7, 5.1, 6.5)):
        ax.add_patch(Circle((x, y), 0.42, fc=color if i == 1 else "white", ec=color if i == 1 else GREY, lw=2, ls="-" if i != 3 else ":"))
        ax.text(x, y, "…" if i == 3 else "n" if i == 4 else str(i + 1), ha="center", va="center", weight="bold", color="white" if i == 1 else INK)
    ax.text(2.3, y - 0.78, call, ha="center", color=color, weight="bold", fontsize=10.5)
    ax.plot([3.3, 6.9], [y - 0.62] * 2, color=INK, lw=1.5); ax.text(5.1, y - 1.05, "counted if outside the zone", ha="center", fontsize=10, color=MUTED)
    ax.text(0.45, y + 0.68, name, weight="bold")


def dots(ax, rows, t, color=BLUE):
    for y, (k, _) in enumerate(rows):
        r = t.loc[k]
        ax.plot([r["corrected_low"], r["corrected_high"]], [y, y], color=color, lw=2.5); ax.plot(r["corrected"], y, "o", ms=11, color=color)
        ax.text(r["corrected"], y - 0.17, f"{r['corrected']:+.1f}", ha="center", va="bottom", weight="bold")
    ax.set_yticks(range(len(rows)), [n for _, n in rows], color=INK); ax.set_ylim(len(rows) - 0.5, -0.6); ax.set_xlim(-0.4, 5.6)
    ax.axvline(0, color=INK, lw=1); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_xlabel("Extra swings, points")


def main():
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False})
    t = pd.read_csv(ROOT / "outputs/tables/results.csv", dtype={"season": str}).query("season == 'all'").set_index("measure")
    t = t[["corrected", "corrected_low", "corrected_high", "estimate"]] * 100
    fig = plt.figure(figsize=(18, 14), dpi=130, facecolor="white")
    near = t.loc["5 any 0-3"]
    fig.text(0.04, 0.962, "After a ball is wrongly called a strike, batters chase more near that spot", fontsize=23, weight="bold")
    fig.text(0.04, 0.938, "Question: does the batter widen his zone to cover the wrong call for the rest of the plate appearance? MLB regular seasons 2015–2025, Statcast.", fontsize=12.5, color=MUTED)
    head = lambda x, y, s: fig.text(x, y, s, fontsize=14, weight="bold")

    head(0.04, 0.893, "1  Find the wrong call")
    ax = fig.add_axes([0.04, 0.615, 0.27, 0.265]); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-31, 20); ax.set_ylim(-5, 30)
    cx, cy = -12.5, 13
    for radius, shade in ((12, "#e9f2fd"), (6, "#c6def9"), (3, "#8fbdf3")):
        ax.add_patch(Circle((cx, cy), radius, fc=shade, ec="none"))
    ax.add_patch(Rectangle((-8.5, 0), 17, 22, fc="white", ec=INK, lw=2, alpha=0.9)); ax.text(0, 11, "strike zone\n(pitches here are\nnot counted)", ha="center", va="center", color=MUTED, fontsize=9.5)
    ax.add_patch(Circle((cx, cy), 1.45, fc=ORANGE, ec="white", lw=1.5))
    ax.annotate("taken pitch, over 1 inch\noutside, called a strike", (cx - 1.2, cy + 1), (-31, 27.5), fontsize=10, color=ORANGE, weight="bold", va="center", arrowprops=dict(arrowstyle="-", color=ORANGE))
    for r, s in ((3, "3 in"), (6, "6"), (12, "12")):
        ax.text(cx - 0.2, cy - r + 0.35, s, ha="center", va="bottom", fontsize=9, color=INK)

    head(0.36, 0.893, "2  Compare with the same pitch called correctly")
    ax = fig.add_axes([0.35, 0.615, 0.30, 0.265]); ax.axis("off"); ax.set_xlim(0, 7.6); ax.set_ylim(-1.5, 4.6); ax.set_aspect("equal")
    sequence(ax, 3.2, ORANGE, "wrong strike", "Plate appearance A"); sequence(ax, 0.2, BLUE, "correct ball", "Plate appearance B")

    head(0.69, 0.893, "3  Measure extra swings")
    ax = fig.add_axes([0.69, 0.615, 0.28, 0.265]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.add_patch(FancyBboxPatch((0.01, 0.73), 0.97, 0.22, boxstyle="round,pad=0,rounding_size=0.03", fc="#f4f4f4", ec="none"))
    ax.text(0.5, 0.84, "extra = swing (1 or 0) − xSwing", ha="center", va="center", fontsize=15, weight="bold")
    ax.text(0.01, 0.37, "xSwing is this batter's expected swing rate at this count,\nlocation and pitch group.\n\nIf xSwing is 55%:   swing → +0.45    take → −0.55\n\nAverage over all later pitches, then subtract the bias that\nsimulated seasons with no real effect show (about −0.5 points).", va="center", fontsize=11, linespacing=1.45)

    head(0.04, 0.565, "Experiment 3: against his own average")
    fig.text(0.04, 0.543, "Later pitches after a wrong strike against the batter's usual rate", color=MUTED)
    ax = fig.add_axes([0.115, 0.315, 0.20, 0.21])
    dots(ax, [("3 own average", "His average at\nthat count"), ("3 same game", "Other pitches in\nthe same game"), ("3 same edge", "Same edge minus\nother edges")], t)
    head(0.36, 0.565, "Experiment 4: wrong strike minus correct ball")
    fig.text(0.36, 0.543, "Taken pitches at the same edge and distance outside", color=MUTED)
    ax = fig.add_axes([0.44, 0.315, 0.20, 0.21])
    dots(ax, [("4 same edge", "Later pitches at\nthe same edge"), ("4 other edges", "Later pitches at\nother edges"), ("4 all later", "All later\npitches")], t)
    head(0.69, 0.565, "Experiment 5: by distance from the call")
    fig.text(0.69, 0.543, "Wrong strike minus correct ball, by distance between the two pitches", color=MUTED)
    ax = fig.add_axes([0.715, 0.315, 0.255, 0.21])
    bands = ["0-3", "3-6", "6-12", "12+"]
    for prefix, color, shift, label in (("5 any ", BLUE, -0.1, "All out-of-zone pitches"), ("5 over 1 in, ", ORANGE, 0.1, "Only pitches over 1 inch outside")):
        r, x = t.loc[[prefix + b for b in bands]], np.arange(4) + shift
        ax.errorbar(x, r["corrected"], yerr=[r["corrected"] - r["corrected_low"], r["corrected_high"] - r["corrected"]], color=color, marker="o", ms=10, lw=2, elinewidth=2, label=label)
        for p, v, hi in zip(x, r["corrected"], r["corrected_high"]):
            ax.text(p + shift * 0.9, (v - 0.35 if v > 2 else -0.15) if shift < 0 else v + 0.35, f"{v:+.1f}", ha="right" if shift < 0 else "left", va="top" if shift < 0 else "bottom", fontsize=10.5, weight="bold", color=color)
    ax.set_xticks(range(4), ["0–3", "3–6", "6–12", "12+"], color=INK); ax.set_xlabel("Inches from the wrongly called pitch"); ax.set_ylabel("Extra swings, points"); ax.set_ylim(-1.3, 14); ax.set_xlim(-0.55, 3.55); ax.axhline(0, color=INK, lw=1)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.legend(frameon=False, loc="upper right")
    for a in fig.axes:
        a.set_axisbelow(True); a.tick_params(length=0)

    own, before = t.loc["3 own average"], t.loc["3 before the call, own average"]
    left = [f"Within 3 inches of the wrong call, batters swing {near['corrected']:.1f} points more often ({near['corrected_low']:.1f} to {near['corrected_high']:.1f}).",
            "The extra chasing fades with distance and is close to zero beyond 12 inches.",
            "It is measured against the same kind of taken pitch that was correctly called a ball.",
            f"Leaving out later pitches within 1 inch of the zone barely changes it: {t.loc['5 over 1 in, 0-3', 'corrected']:+.1f} points."]
    right = [f"The overall effect is small ({own['corrected']:+.1f}) and rests on the bias correction: {own['estimate']:+.1f} before it, with zero inside the interval.",
             f"Before the call, these batters already swing {-before['corrected']:.1f} points less than simulated. The cause is unknown.",
             "The umpire is not in the data. A batter who knows he calls that spot wide may chase there anyway.",
             "The model was refined on the same seasons, so this is not independent confirmation."]
    for x, title, color, lines in ((0.04, "What the results show", BLUE, left), (0.52, "What stays uncertain", ORANGE, right)):
        fig.add_artist(FancyBboxPatch((x, 0.075), 0.45, 0.165, boxstyle="round,pad=0,rounding_size=0.008", fc="#fafafa", ec=color, lw=1.5, transform=fig.transFigure))
        fig.text(x + 0.012, 0.213, title, fontsize=14, weight="bold")
        for i, s in enumerate(lines):
            fig.text(x + 0.012, 0.187 - i * 0.028, "•  " + s, fontsize=10.5, va="center")
    fig.text(0.04, 0.045, "Points are percentage points after bias correction. Bars are 95% intervals from 1,000 resamples of batters. Experiment 1 checked that count changes swing rates; experiment 2 was removed (docs/EXPERIMENTS.md).", fontsize=10, color=MUTED)
    fig.savefig(ROOT / "outputs/figures/experiments.png")


if __name__ == "__main__":
    main()
