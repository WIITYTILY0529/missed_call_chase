"""Simulation check for the wrong-strike against correct-ball comparison (docs/PLAN.md, amendment 4).

Needs data/interim/simulation_setup.pkl and the simulation table from check_same_pa.py.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import check_same_pa
from missed_call_chase.design import ROOT
from missed_call_chase.same_take import Contrast, expected_swing, find_events, pair

SIMULATIONS, EFFECT = 6, 0.01
VARIANCE_SCALE = 1.191  # day-to-day variance matched to real data by check_same_pa.py


def simulate(args):
    number, effect = args
    d = check_same_pa.play((100 + number, effect, VARIANCE_SCALE)).assign(eligible=True)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    e = expected_swing(out)
    out = out.assign(rest=out["p"] - e, rest_swings=out["swing"] - e, hit=(out["status"] > 0) * effect)
    p = pair(find_events(d), out, ["batter", "rest", "rest_swings", "hit"])
    c = Contrast(p, np.unique(p["batter"]))
    r = {k: c.set_values(p[k]).estimate() for k in ("rest", "rest_swings", "hit")}
    return [{"simulation": number, "true_effect": effect, "measure": m, "truth": r["hit"][f"{m}_diff"],
             "estimate": r["rest"][f"{m}_diff"], "estimate_swings": r["rest_swings"][f"{m}_diff"]}
            for m in ("same_edge", "other_edges", "all_later")]


def main():
    jobs = [(i, e) for e in (0.0, EFFECT) for i in range(SIMULATIONS)]
    with ProcessPoolExecutor(3, initializer=check_same_pa.start_worker,
                             initargs=(ROOT / "data/interim/simulation_setup.pkl",)) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s["error"] = s["estimate"] - s["truth"]
    s.to_csv(ROOT / "outputs/tables/same_take_simulation.csv", index=False)
    g = s.groupby(["measure", "true_effect"])
    t = g[["truth", "estimate", "estimate_swings", "error"]].mean()
    t["error_se"] = g["error"].std() / SIMULATIONS**0.5
    print((t * 100).round(3).to_string())
    worst = t.loc[["same_edge", "all_later"], "error"].abs().max()
    print("SIMULATION", "PASS" if worst < 0.001 else "FAIL", f"largest average error {worst * 100:.3f} points")


if __name__ == "__main__":
    main()
