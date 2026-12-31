"""Extra chasing by distance from the wrongly called pitch (docs/PLAN.md, amendment 5)."""

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.distance import DistanceContrast, expected_swing, pair_with_distance
from missed_call_chase.same_pa import analysed, load_all
from missed_call_chase.two_stage import SEED

REPS = 1000
TESTS = {("any", "0-3", "diff"): "main", ("any", "0-3 minus 12+", "diff"): "test 2"}


def main():
    tables = ROOT / "outputs/tables"
    d = load_all(ROOT, SEASONS)
    out = analysed(d)
    out["rest"] = out["swing"] - expected_swing(out)
    p = pair_with_distance(d, out, ["batter", "rest"])
    c = DistanceContrast(p, np.unique(out["batter"])).set_values(p["rest"])
    rng = np.random.default_rng(SEED)
    boot = pd.DataFrame([c.estimate(rng.multinomial(c.nb, np.full(c.nb, 1 / c.nb)).astype(float)) for _ in range(REPS)])
    point = pd.Series(c.estimate())
    t = pd.DataFrame({"estimate": point, "low": boot.quantile(0.025), "high": boot.quantile(0.975), "se": boot.std()})
    t.index.names = ["edge", "band", "measure"]
    t = t.reset_index()
    names = np.array(["0-3", "3-6", "6-12", "12+"])
    n = pd.concat([p.assign(edge="any"), p.assign(edge=np.where(p["same"], "same", "other"))])
    n = n.groupby(["edge", names[n["band"]], "wrong"]).size().unstack().set_axis(["n_ball", "n_wrong"], axis=1)
    n.index.names = ["edge", "band"]
    bias = pd.read_csv(tables / "distance_bias.csv").drop(columns="corrected_error_at_plus_1").assign(measure="diff")
    t = t.merge(n.reset_index(), on=["edge", "band"], how="left").merge(bias, on=["edge", "band", "measure"], how="left")
    t["corrected"], t["corrected_se"] = t["estimate"] - t["bias"], np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = (t["corrected"] + k * 1.96 * t["corrected_se"] for k in (-1, 1))
    t["p_uncorrected"] = 2 * norm.sf(t["estimate"].abs() / t["se"])
    t["p"] = 2 * norm.sf(t["corrected"].abs() / t["corrected_se"])
    t["test"] = [TESTS.get(k) for k in zip(t["edge"], t["band"], t["measure"])]
    old = pd.concat([pd.read_csv(tables / f).query("p_holm.notna()")["p"]
                     for f in (ROOT / "data/reference/removed_tests.csv", "same_pa_results.csv", "same_take_results.csv")])
    ps = pd.concat([t.loc[t["test"].notna(), "p"], old.set_axis([f"old{i}" for i in range(len(old))])]).sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(ps * np.arange(len(ps), 0, -1)), 1).reindex(t.index)
    t.to_csv(tables / "distance_results.csv", index=False)
    print("tests in the Holm correction:", len(ps))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(t.to_string(index=False, float_format="{:.4g}".format))


if __name__ == "__main__":
    main()
