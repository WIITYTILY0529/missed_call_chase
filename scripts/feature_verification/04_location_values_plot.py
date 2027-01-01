"""Draw the league's 36 location values around the strike zone, from outputs/tables/feature_effects.csv."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon, Rectangle

from missed_call_chase.design import ROOT

INK, MUTED = "#191919", "#666666"
CMAP = LinearSegmentedColormap.from_list("blue", ["#f3f8fe", "#a9cdf6", "#257de0", "#0b3a75"])
NORM = Normalize(0, 60)
BANDS = ["0–1", "1–2", "2–3", "3–4.5", "4.5–6", "6–9", "9–12", "12–18", "18+"]


def ring(side, a, b, x0, x1, y0, y1):
    """The part of a band between a and b outside the zone that belongs to one edge (split at 45 degrees)."""
    return {"inside": [(x0 - a, y0 - a), (x0 - b, y0 - b), (x0 - b, y1 + b), (x0 - a, y1 + a)],
            "away": [(x1 + a, y0 - a), (x1 + b, y0 - b), (x1 + b, y1 + b), (x1 + a, y1 + a)],
            "high": [(x0 - a, y1 + a), (x0 - b, y1 + b), (x1 + b, y1 + b), (x1 + a, y1 + a)],
            "low": [(x0 - a, y0 - a), (x0 - b, y0 - b), (x1 + b, y0 - b), (x1 + a, y0 - a)]}[side]


def draw(ax, t, edges, zone, labels):
    for side in ("inside", "away", "high", "low"):
        for i in range(9):
            r = t.loc[f"{side}{i}"]
            rate = r["adjusted_rate"] * 100
            p = ring(side, edges[i], edges[i + 1], *zone)
            ax.add_patch(Polygon(p, facecolor=CMAP(NORM(max(rate, 0))), edgecolor="white", lw=1))
            if labels:
                mid = (edges[i] + edges[i + 1]) / 2
                x0, x1, y0, y1 = zone
                x, y = {"inside": (x0 - mid, (y0 + y1) / 2), "away": (x1 + mid, (y0 + y1) / 2),
                        "high": ((x0 + x1) / 2, y1 + mid), "low": ((x0 + x1) / 2, y0 - mid)}[side]
                v = r["effect_vs_reference"] * 100
                ax.text(x, y, "0" if v == 0 else f"{v:.1f}".replace("-", "−"), ha="center", va="center", fontsize=10,
                        rotation=90 if side in ("inside", "away") else 0,
                        weight="bold", color="white" if rate > 27 else INK)
    x0, x1, y0, y1 = zone
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="white", edgecolor=INK, lw=2))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, "Strike\nzone", ha="center", va="center", fontsize=12, color=MUTED)
    ax.set_aspect("equal"); ax.autoscale_view(); ax.set_axis_off()


def main():
    e = pd.read_csv(ROOT / "outputs/tables/feature_effects.csv")
    t = e[e["input"].eq("location")].set_index("value")
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10.5, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(17, 10.4), dpi=130, gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=0.03, right=0.97, top=0.79, bottom=0.1, wspace=0.08)
    fig.text(0.03, 0.95, "The model's 36 location values: chasing falls with distance and is lowest on the away side", fontsize=19, weight="bold")
    fig.text(0.03, 0.895, "Catcher's view, right-handed batter standing on the left (mirrored for left-handed batters). The same values apply to every batter and season.\n"
             "Out-of-zone pitches with no wrong call so far in the plate appearance, 2015–2025. Colour: swing rate with the other inputs held equal.",
             fontsize=11.5, color=MUTED, linespacing=1.4)
    ax = axes[0]
    draw(ax, t, [i for i in range(10)], (-2.6, 2.6, -3.3, 3.3), True)
    for i, b in enumerate(BANDS):
        ax.text(-2.6 - i - 0.5, -12.75, b, ha="center", va="top", rotation=90, fontsize=9, color=MUTED)
        ax.text(2.6 + i + 0.5, -12.75, b, ha="center", va="top", rotation=90, fontsize=9, color=MUTED)
    ax.text(0, -12.75, "inches\noutside", ha="center", va="top", fontsize=9, color=MUTED)
    for x, y, s, r in ((-12.1, 0, "INSIDE", 90), (12.1, 0, "AWAY", 270), (0, 12.7, "HIGH", 0), (0, -14.5, "LOW", 0)):
        ax.text(x, y, s, ha="center", va="center", rotation=r, weight="bold", fontsize=12)
    ax.set(xlim=(-12.7, 12.7), ylim=(-15, 13.2))
    ax.set_title("Model values, points against 0–1 inch inside\n(bands drawn with equal width)", loc="left", weight="bold", fontsize=12.5)
    ax = axes[1]
    # Zone edges include the ball's radius, as in the labels; height is a typical 2025 zone (19.2 to 41.2 in)
    draw(ax, t, [0, 1, 2, 3, 4.5, 6, 9, 12, 18, 22], (-8.5 - 1.45, 8.5 + 1.45, 19.2 - 1.45, 41.2 + 1.45), False)
    ax.plot([-32, 32], [0, 0], color=MUTED, lw=1.5); ax.text(32, 0.6, "ground", ha="right", fontsize=9, color=MUTED)
    ax.set(xlim=(-33, 33), ylim=(-6, 66))
    ax.set_title("The same 36 groups at true scale\n(outer band cut off at 22 inches)", loc="left", weight="bold", fontsize=12.5)
    bar = fig.colorbar(ScalarMappable(NORM, CMAP), cax=fig.add_axes([0.66, 0.065, 0.25, 0.02]), orientation="horizontal", format="{x:.0f}%")
    bar.outline.set_visible(False); bar.ax.tick_params(length=0, colors=MUTED); bar.set_label("Swing rate, other inputs held equal", color=MUTED)
    out = ROOT / "outputs/figures/feature_verification/04_location"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "league_values.png")
    print((t["effect_vs_reference"] * 100).round(1).to_dict())


if __name__ == "__main__":
    main()
