"""Checks that must pass before the wrong-call test: calibration and simulation (docs/PLAN.md).

Real swings are used only for the correct-strike group.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, call_design, call_sample
from missed_call_chase.two_stage import SEED, TwoStage

SIMULATIONS, EFFECT = 100, 0.01


def main():
    d = call_sample("prior_strike")
    wrong = d["prior_strike"].eq("wrong").to_numpy()
    swing = d.pop("swing").where(~wrong, 0).to_numpy()  # wrong-call swings stay hidden
    print("pitches", d.groupby("prior_strike").size().to_dict(), "batters", d["batter"].nunique())
    m = TwoStage(d, call_design(d), wrong).set_swings(swing)
    expected = m.expected()

    c = d.assign(actual=swing, expected=expected)[~wrong].groupby("count").agg(
        pitches=("actual", "size"), actual=("actual", "mean"), expected=("expected", "mean"))
    c["gap"] = c["actual"] - c["expected"]
    c.to_csv(ROOT / "outputs/tables/method_calibration.csv")
    print(c.round(4)); print("CALIBRATION", "PASS" if c["gap"].abs().max() < 0.01 else "FAIL")

    rng = np.random.default_rng(SEED)
    base = expected.clip(0.005, 0.995)
    shifted = (base + EFFECT * wrong).clip(0.005, 0.995)
    truth = {"none": 0.0, "plus_1_point": (shifted - base)[wrong].mean()}
    rows = []
    for i in range(SIMULATIONS):
        draw = rng.random(len(d))
        for name, p in (("none", base), ("plus_1_point", shifted)):
            est = m.set_swings(draw < p).estimate()["all"]["fully_adjusted_diff"]
            rows.append({"simulation": i, "scenario": name, "truth": truth[name], "estimate": est})
    s = pd.DataFrame(rows)
    s.to_csv(ROOT / "outputs/tables/method_simulation.csv", index=False)
    s = s.groupby("scenario").agg(truth=("truth", "mean"), mean=("estimate", "mean"), sd=("estimate", "std"))
    s["bias"] = s["mean"] - s["truth"]
    print(s.round(5)); print("SIMULATION", "PASS" if s["bias"].abs().max() < 0.001 else "FAIL")


if __name__ == "__main__":
    main()
