"""Is the count effect on chasing a product of who bats, or does it hold within batters?

1. Count effects with nothing held equal, with batter-season held equal, and with pitches held equal too.
2. Each batter's own two-strike minus 0-0 chase gap: how many batters show it, how much it truly
   varies between batters, and whether it repeats from one season to the next.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT, SEASONS, design, load
from missed_call_chase.model import fit

MIN_CAREER, MIN_SEASON = 200, 50  # out-of-zone pitches needed at 0-0 and with two strikes


def gaps(d, keys, minimum):
    """Two-strike minus 0-0 mean of `rest` (swing net of pitch controls), with its standard error."""
    d = d[d["count"].eq("0-0") | d["strikes"].eq(2)]
    g = d.groupby([*keys, d["strikes"].eq(2).rename("two")])["rest"].agg(["mean", "var", "size"]).unstack("two").dropna()
    g = g[(g["size"] >= minimum).all(axis=1)]
    return pd.DataFrame({
        "gap": g["mean"][True] - g["mean"][False],
        "se": np.sqrt(g["var"][True] / g["size"][True] + g["var"][False] / g["size"][False]),
    })


def year_to_year(s):
    """Correlation of a (batter, season) series with the same batter's next season."""
    nxt = s.rename("next").reset_index()
    nxt["season"] -= 1
    j = s.rename("this").reset_index().merge(nxt, on=["batter", "season"])
    return j["this"].corr(j["next"]), len(j)


def main():
    frames = [load(s) for s in SEASONS]
    X = [design(f) for f in frames]
    effects = []
    for name, cols, by_batter in (("nothing", COUNTS[1:], False), ("batter", COUNTS[1:], True), ("batter and pitch", None, True)):
        beta, v = fit([(x[cols] if cols else x, f["swing"], f["batter"] if by_batter else np.zeros(len(f)), f["batter"])
                       for x, f in zip(X, frames)])
        se = pd.Series(np.sqrt(np.diag(v)), beta.index)
        effects += [{"held_equal": name, "count": c, "diff_vs_0-0": beta[c], "low": beta[c] - 1.96 * se[c],
                     "high": beta[c] + 1.96 * se[c]} for c in COUNTS[1:]]
    effects = pd.DataFrame(effects)

    controls = [c for c in beta.index if c not in COUNTS]
    d = pd.concat([f.assign(rest=f["swing"] - x[controls].to_numpy() @ beta[controls].to_numpy())
                   for f, x in zip(frames, X)], ignore_index=True)
    career = gaps(d, ["batter"], MIN_CAREER)
    season = gaps(d, ["batter", "season"], MIN_SEASON)
    chase = d.groupby(["batter", "season"])["rest"].mean().loc[season.index]
    r_gap, pairs = year_to_year(season["gap"])
    r_chase, _ = year_to_year(chase)
    summary = pd.Series({
        "batters": len(career), "mean_gap": career["gap"].mean(), "share_above_zero": (career["gap"] > 0).mean(),
        "share_ci_above_zero": (career["gap"] - 1.96 * career["se"] > 0).mean(),
        "p5": career["gap"].quantile(0.05), "p95": career["gap"].quantile(0.95), "observed_sd": career["gap"].std(),
        "sd_without_sampling_noise": np.sqrt(max(career["gap"].var() - (career["se"]**2).mean(), 0)),
        "season_pairs": pairs, "next_season_r_gap": r_gap, "next_season_r_overall_chase": r_chase,
    }, name="value")

    effects.to_csv(ROOT / "outputs/tables/count_effect_by_control.csv", index=False)
    career.to_csv(ROOT / "outputs/tables/two_strike_gap_by_batter.csv")
    summary.to_csv(ROOT / "outputs/tables/two_strike_gap_summary.csv", index_label="measure")
    print(effects.pivot(index="count", columns="held_equal", values="diff_vs_0-0").round(3))
    print(summary.round(4).to_string())


if __name__ == "__main__":
    main()
