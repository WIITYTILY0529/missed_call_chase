"""Do batters chase more after a ball was wrongly called a strike? (docs/PLAN.md, amendment)

Runs the count-adjusted estimate, its two placebos and the baseline Test A regression.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, call_design, call_sample
from missed_call_chase.model import fit
from missed_call_chase.two_stage import TwoStage

REPS = 1000
SAMPLES = {"after_call": ("prior_strike", 0), "placebo_before_call": ("later_strike", 0),
           "placebo_before_call_over_3_in": ("later_strike", 3)}


def run(name):
    group, minimum = SAMPLES[name]
    d = call_sample(group)
    d = d[d["margin"].gt(minimum)].reset_index(drop=True)
    wrong = d[group].eq("wrong").to_numpy()
    X = call_design(d)
    m = TwoStage(d, X, wrong).set_swings(d["swing"])
    point, boot = m.estimate(), m.bootstrap(REPS).set_index("season")
    rows = []
    for season, r in point.items():
        k = np.ones(len(d), bool) if season == "all" else d["season"].eq(season).to_numpy()
        for measure, value in r.items():
            b = boot.loc[[season], measure]
            rows.append({
                "sample": name, "season": season, "measure": measure, "n_wrong": (k & wrong).sum(),
                "n_correct": (k & ~wrong).sum(), "estimate": value, "low": b.quantile(0.025),
                "high": b.quantile(0.975), "se": b.std(),
                "p": 2 * norm.sf(abs(value) / b.std()) if measure.endswith("diff") else np.nan,
            })
    # Regression with the same controls and batter-season effects, both groups together
    unit = d["batter"].astype(str) + "-" + d["season"].astype(str)
    beta, v = fit([(X.assign(wrong=wrong.astype(float)), d["swing"], unit, d["batter"])])
    est, se = beta["wrong"], np.sqrt(v.loc["wrong", "wrong"])
    rows.append({"sample": name, "season": "all", "measure": "regression_diff", "n_wrong": wrong.sum(),
                 "n_correct": (~wrong).sum(), "estimate": est, "low": est - 1.96 * se, "high": est + 1.96 * se,
                 "se": se, "p": 2 * norm.sf(abs(est) / se)})
    return pd.DataFrame(rows)


def main():
    with ProcessPoolExecutor(3) as pool:
        r = pd.concat(pool.map(run, SAMPLES), ignore_index=True)
    main_tests = r["sample"].eq("after_call") & r["season"].eq("all") & r["measure"].isin(["fully_adjusted_diff", "regression_diff"])
    p = r.loc[main_tests, "p"].sort_values()
    r.loc[p.index, "p_holm"] = np.minimum(np.maximum.accumulate(p * [2, 1]), 1)
    r.to_csv(ROOT / "outputs/tables/wrong_call_results.csv", index=False)
    pd.set_option("display.width", 200)
    print(r[r["season"].eq("all")].drop(columns="season").to_string(index=False, float_format="{:.5g}".format))
    print(r[r["season"].ne("all") & r["measure"].eq("fully_adjusted_diff")]
          .pivot(index="season", columns="sample", values=["estimate", "low", "high"]).round(4).to_string())


if __name__ == "__main__":
    main()
