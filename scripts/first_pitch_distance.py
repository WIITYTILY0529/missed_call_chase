"""Extra swings by how far outside the zone the first pitch was; designed after the main results were seen.

Needs simulation_setup_final.pkl from simulate_bias.py. Run holm.py afterwards: it adds the corrected p-values of the two trends.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

import simulate_bias
from missed_call_chase.comparisons import FIRST_PITCH_GROUPS, SLOPE, FirstPitchContrast, first_pitch_group, pair_with_distance
from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.pitches import analysed, load_all
from missed_call_chase.xswing import SEED, expected_swing

OUT = ROOT / "outputs/tables/first_pitch_distance.csv"
REPS, FIRST_RUN, RUNS, WORKERS = 1000, 500, 6, 2
KEYS = ["later_pitches", "first_pitch_inches_outside"]


def real():
    """Estimates, bootstrap spread over batters, and the plain rates after a wrong strike."""
    d = load_all(ROOT, SEASONS)
    out = analysed(d)
    out["xswing"] = expected_swing(out)
    out["rest"] = out["swing"] - out["xswing"]
    p = pair_with_distance(d, out, ["batter", "swing", "xswing", "rest"])
    del d, out
    batters = np.unique(p["batter"])
    c, rng = FirstPitchContrast(p, batters, "rest"), np.random.default_rng(SEED)
    estimate = pd.Series(c.estimate()).unstack()
    boot = pd.DataFrame([{k[:2]: v for k, v in c.estimate(rng.multinomial(c.nb, np.full(c.nb, 1 / c.nb)).astype(float)).items() if k[2] == "diff"}
                         for _ in range(REPS)])
    t = estimate.rename(columns={"diff": "estimate"}).assign(se=boot.std())
    p = p[p["wrong"].eq(1)]
    p = p.assign(group=np.array(FIRST_PITCH_GROUPS)[first_pitch_group(p["cell"])])
    rates = pd.concat({n: q.groupby("group").agg(mean_inches=("event_margin", "mean"), pitches_after_wrong=("swing", "size"), actual_after_wrong=("swing", "mean"),
                                                 xswing_after_wrong=("xswing", "mean")) for n, q in (("all later", p), ("within 3 in", p[p["band"].eq(0)]))})
    return t.rename_axis(KEYS).join(rates.rename_axis(KEYS))


def simulated(number):
    """The same estimates in one set of simulated seasons where a wrong call changes nothing."""
    d = simulate_bias.play(number, 0.0, 1.0)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    out["rest"] = out["p"] - expected_swing(out)
    p = pair_with_distance(d, out, ["batter", "rest"])
    return {k[:2]: v for k, v in FirstPitchContrast(p, np.unique(p["batter"]), "rest").estimate().items() if k[2] == "diff"}


def main():
    with ProcessPoolExecutor(WORKERS, initializer=simulate_bias.start_worker) as pool:
        data, runs = pool.submit(real), pool.map(simulated, range(FIRST_RUN, FIRST_RUN + RUNS))
        runs, t = pd.DataFrame(list(runs)), data.result()
    t["bias"], t["bias_se"] = runs.mean(), runs.std() / RUNS**0.5
    t["corrected"], se = t["estimate"] - t["bias"], np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = t["corrected"] - 1.96 * se, t["corrected"] + 1.96 * se
    t["p"] = 2 * norm.sf(t["corrected"].abs() / se)
    t["test"] = [f"trend by first pitch, {name}" if group == SLOPE else None for name, group in t.index]
    t.to_csv(OUT)
    print((t.drop(columns=["mean_inches", "pitches_after_wrong", "test", "p"]) * 100).round(2).join(t[["mean_inches", "pitches_after_wrong", "p"]].round(4)).to_string())


if __name__ == "__main__":
    main()
