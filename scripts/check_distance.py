"""Simulation check and bias for the distance comparison (docs/PLAN.md, amendment 5)."""

from concurrent.futures import ProcessPoolExecutor
import sys

import numpy as np
import pandas as pd

import check_same_pa
from missed_call_chase.design import ROOT
from missed_call_chase.distance import DistanceContrast, expected_swing, pair_with_distance

SIMULATIONS, EFFECT, VARIANCE_SCALE = 8, 0.01, 1.191
TESTS = ["0-3", "0-3 minus 12+"]


def simulate(args):
    number, effect = args
    d = check_same_pa.play((200 + number, effect, VARIANCE_SCALE)).assign(eligible=True)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    out["rest"], out["hit"] = out["p"] - expected_swing(out), (out["status"] > 0) * effect
    p = pair_with_distance(d, out, ["batter", "rest", "hit"])
    c = DistanceContrast(p, np.unique(p["batter"]))
    estimate, truth = (c.set_values(p[k]).estimate() for k in ("rest", "hit"))
    return [{"simulation": number, "true_effect": effect, "edge": k[0], "band": k[1], "truth": truth[k], "estimate": v}
            for k, v in estimate.items() if k[2] == "diff"]


def main():
    path = ROOT / "data/interim/simulation_setup.pkl"
    pd.to_pickle(check_same_pa.prepare()[0], path)
    jobs = [(i, e) for e in (0.0, EFFECT) for i in range(SIMULATIONS)]
    with ProcessPoolExecutor(3, initializer=check_same_pa.start_worker, initargs=(path,)) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s["error"] = s["estimate"] - s["truth"]
    s.to_csv(ROOT / "outputs/tables/distance_simulation.csv", index=False)
    null = s[s["true_effect"].eq(0)].groupby(["edge", "band"])["error"]
    t = pd.DataFrame({"bias": null.mean(), "bias_se": null.std() / SIMULATIONS**0.5})
    t["corrected_error_at_plus_1"] = s[s["true_effect"].gt(0)].groupby(["edge", "band"])["error"].mean() - t["bias"]
    t.to_csv(ROOT / "outputs/tables/distance_bias.csv")
    print((t * 100).round(3).to_string())
    worst = t.loc[[("any", b) for b in TESTS], "corrected_error_at_plus_1"].abs().max()
    print("SIMULATION", "PASS" if worst < 0.002 else "FAIL", f"largest corrected error {worst * 100:.3f} points")
    sys.exit(0 if worst < 0.002 else 1)


if __name__ == "__main__":
    main()
