"""Experiment 5 with later pitches more than 1 inch outside the zone only (docs/PLAN.md, amendment 7).

Measures the bias first and stops if the check fails. Needs the outputs of simulate.py and run.py.
"""

from concurrent.futures import ProcessPoolExecutor
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.distance import DistanceContrast, pair_with_distance
from missed_call_chase.revised import expected_swing
from missed_call_chase.same_pa import WRONG_MIN_IN, load_all
from missed_call_chase.two_stage import SEED
from scripts.revised_model import simulate

OUT, OLD, REPS = ROOT / "outputs/tables/revised_model", ROOT / "outputs/tables", 1000
BANDS = ["0-3", "3-6", "6-12", "12+", "0-3 minus 12+"]


def pick(estimate):
    return {b: estimate["any", b, "diff"] for b in BANDS}


def one(job):
    d = simulate.play(*job)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    out["rest"], out["hit"] = out["p"] - expected_swing(out), (out["status"] > 0) * job[1]
    p = pair_with_distance(d, out[out["margin"].gt(WRONG_MIN_IN)], ["batter", "rest", "hit"])
    c = DistanceContrast(p, np.unique(p["batter"]))
    got, true = (pick(c.set_values(p[k]).estimate()) for k in ("rest", "hit"))
    return [{"simulation": job[0], "true_effect": job[1], "scale": job[2], "band": b, "error": got[b] - true[b]} for b in BANDS]


def measure_bias():
    jobs = [(i, 0.0, v) for v in simulate.SCALES for i in range(simulate.NULL_RUNS)] + [(i, simulate.EFFECT, 1.0) for i in range(simulate.EFFECT_RUNS)]
    with ProcessPoolExecutor(simulate.WORKERS, initializer=simulate.start_worker) as workers:
        s = pd.DataFrame([r for rows in workers.map(one, jobs) for r in rows])
    setup = pd.read_pickle(simulate.SETUP_FILE)
    day = pd.read_csv(OUT / "simulation.csv").query("true_effect == 0").drop_duplicates(["simulation", "scale"])
    slope, start = np.polyfit(day["scale"], day["measured_day_variance"], 1)
    scale, scale_se = (setup["game_sd"]**2 - start) / slope, setup["game_var_se"] / slope
    rows = []
    for b, g in s[s["true_effect"].eq(0)].groupby("band"):
        X, at = np.column_stack([np.ones(len(g)), g["scale"]]), np.array([1, scale])
        k, rss = np.linalg.lstsq(X, g["error"], rcond=None)[:2]
        cov = np.linalg.inv(X.T @ X) * rss[0] / (len(g) - 2)
        rows.append({"band": b, "bias": at @ k, "bias_se": np.sqrt(at @ cov @ at + (k[1] * scale_se)**2),
                     "corrected_error_at_plus_1": s[s["true_effect"].gt(0) & s["band"].eq(b)]["error"].mean() - k.sum()})
    return pd.DataFrame(rows).set_index("band").loc[BANDS]


def main():
    bias = measure_bias()
    bias.to_csv(OUT / "strict_distance_bias.csv")
    print((bias * 100).round(3).to_string())
    error = bias.loc["0-3", "corrected_error_at_plus_1"]
    print("CHECK, corrected error under 0.2 point:", "PASS" if abs(error) < 0.002 else "FAIL", flush=True)
    if abs(error) >= 0.002:
        sys.exit(1)

    d, out = load_all(ROOT, SEASONS), pd.read_pickle(ROOT / "data/interim/revised_residuals.pkl")
    batters = np.unique(out["batter"])
    p = pair_with_distance(d, out, ["batter", "rest", "margin"])
    far = p["margin"].gt(WRONG_MIN_IN)
    contrasts = {"more than 1 inch": p[far], "all": p, "at most 1 inch": p[~far]}
    contrasts = {k: DistanceContrast(v, batters).set_values(v["rest"]) for k, v in contrasts.items()}
    rng, nb = np.random.default_rng(SEED), len(batters)
    weights = [np.ones(nb)] + [rng.multinomial(nb, np.full(nb, 1 / nb)).astype(float) for _ in range(REPS)]
    r = {k: pd.DataFrame([pick(c.estimate(w)) for w in weights]) for k, c in contrasts.items()}
    r["strict minus all"] = r["more than 1 inch"] - r["all"]
    t = pd.DataFrame([{"later_pitches": k, "band": b, "estimate": v[b][0], "low": v[b][1:].quantile(0.025), "high": v[b][1:].quantile(0.975), "se": v[b][1:].std()}
                      for k, v in r.items() for b in BANDS])
    names = np.array(BANDS[:4])
    n = pd.concat([q.groupby([names[q["band"]], "wrong"]).size().unstack().set_axis(["n_ball", "n_wrong"], axis=1).rename_axis("band").reset_index().assign(later_pitches=k)
                   for k, q in (("more than 1 inch", p[far]), ("all", p), ("at most 1 inch", p[~far]))])
    t = t.merge(n, on=["later_pitches", "band"], how="left").merge(bias[["bias", "bias_se"]].reset_index().assign(later_pitches="more than 1 inch"), on=["later_pitches", "band"], how="left")
    t["corrected"], t["corrected_se"] = t["estimate"] - t["bias"], np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = (t["corrected"] + k * 1.96 * t["corrected_se"] for k in (-1, 1))
    t["p"] = 2 * norm.sf(t["corrected"].abs() / t["corrected_se"])
    earlier = pd.concat([pd.read_csv(f).query("p_holm.notna()")["p"] for f in (ROOT / "data/reference/removed_tests.csv", OLD / "same_pa_results.csv",
                         OLD / "same_take_results.csv", OLD / "distance_results.csv", OUT / "results.csv")])
    test = t.index[t["later_pitches"].eq("more than 1 inch") & t["band"].eq("0-3")]
    ps = pd.concat([t.loc[test, "p"], earlier.set_axis([f"old{i}" for i in range(len(earlier))])]).sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(ps * np.arange(len(ps), 0, -1)), 1).reindex(t.index)
    t.to_csv(OUT / "strict_distance_results.csv", index=False)
    print("tests in the Holm correction:", len(ps))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    points = ["estimate", "low", "high", "bias", "corrected", "corrected_low", "corrected_high"]
    print(t.assign(**{c: t[c] * 100 for c in points})[["later_pitches", "band", "n_wrong", "n_ball", *points, "p", "p_holm"]].to_string(index=False, float_format="{:.4g}".format))


if __name__ == "__main__":
    main()
