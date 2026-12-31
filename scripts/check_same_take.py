"""Simulation check and bias for the wrong-strike against correct-ball comparison (docs/PLAN.md, amendment 4).

Needs data/interim/simulation_setup.pkl and the simulation table from check_same_pa.py.
"""

from concurrent.futures import ProcessPoolExecutor

import sys

import numpy as np
import pandas as pd

import check_same_pa
from missed_call_chase.design import ROOT
from missed_call_chase.same_take import Contrast, expected_swing, find_events, pair

SIMULATIONS, EFFECT = 6, 0.01
VARIANCE_SCALE, SCALE_SE = 1.191, 0.041  # day-to-day variance matched to real data by check_same_pa.py


def simulate(args):
    number, effect, relative = args
    d = check_same_pa.play((100 + number, effect, VARIANCE_SCALE * relative)).assign(eligible=True)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    e = expected_swing(out)
    out = out.assign(rest=out["p"] - e, rest_swings=out["swing"] - e, hit=(out["status"] > 0) * effect)
    p = pair(find_events(d), out, ["batter", "rest", "rest_swings", "hit"])
    c = Contrast(p, np.unique(p["batter"]))
    r = {k: c.set_values(p[k]).estimate() for k in ("rest", "rest_swings", "hit")}
    return [{"simulation": number, "true_effect": effect, "variance": relative, "measure": m, "truth": r["hit"][f"{m}_diff"],
             "estimate": r["rest"][f"{m}_diff"], "estimate_swings": r["rest_swings"][f"{m}_diff"]}
            for m in ("same_edge", "other_edges", "all_later")]


def main():
    jobs = [(i, 0.0, v) for v in (0.64, 1.0, 1.44) for i in range(SIMULATIONS)] + [(i, EFFECT, 1.0) for i in range(SIMULATIONS)]
    with ProcessPoolExecutor(3, initializer=check_same_pa.start_worker,
                             initargs=(ROOT / "data/interim/simulation_setup.pkl",)) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s["error"] = s["estimate"] - s["truth"]
    s.to_csv(ROOT / "outputs/tables/same_take_simulation.csv", index=False)
    print((s.groupby(["measure", "true_effect", "variance"])[["truth", "estimate", "estimate_swings", "error"]].mean() * 100).round(3).to_string())

    rows = []
    for measure, g in s[s["true_effect"].eq(0)].groupby("measure"):
        X = np.column_stack([np.ones(len(g)), g["variance"]])
        coef, rss = np.linalg.lstsq(X, g["error"], rcond=None)[:2]
        x, cov = np.array([1, 1]), np.linalg.inv(X.T @ X) * rss[0] / (len(g) - 2)
        shifted = s[s["true_effect"].gt(0) & s["measure"].eq(measure)]["error"].mean()
        rows.append({"measure": measure, "bias": coef.sum(),
                     "bias_se": np.sqrt(x @ cov @ x + (coef[1] * SCALE_SE / VARIANCE_SCALE)**2),
                     "bias_sd_20_lower": coef[0] + 0.64 * coef[1], "bias_sd_20_higher": coef[0] + 1.44 * coef[1],
                     "corrected_error_at_plus_1": shifted - coef.sum()})
    bias = pd.DataFrame(rows).set_index("measure")
    bias.to_csv(ROOT / "outputs/tables/same_take_bias.csv")
    print((bias * 100).round(3).to_string())
    worst = bias.loc[["same_edge", "all_later"], "corrected_error_at_plus_1"].abs().max()
    print("SIMULATION", "PASS" if worst < 0.001 else "FAIL", f"largest corrected error {worst * 100:.3f} points")
    sys.exit(0 if worst < 0.001 else 1)


if __name__ == "__main__":
    main()
