"""Same-plate-appearance test (docs/PLAN.md, amendment 3). Needs the bias table from check_same_pa.py."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.same_pa import SamePA, analysed, load_all
from missed_call_chase.two_stage import SEED

REPS, WORKERS = 1000, 4
MODELS = {"count": False, "count_and_pitch": True}
SAMPLES = {"after_call": "status", "placebo_before_call": "before_wrong"}
MEASURES = {("count", "fully_adjusted_diff"): "main", ("count", "same_game_diff"): "secondary: same game",
            ("count_and_pitch", "same_edge_diff"): "secondary: same edge"}


def run(worker):
    """One share of the bootstrap for every sample and model; worker 0 also returns point estimates."""
    everything = analysed(load_all(ROOT, SEASONS))
    out = []
    for sample, label in SAMPLES.items():
        d = everything[everything[label].ge(0) & everything["status"].ge(0)].reset_index(drop=True)
        for model, pitch in MODELS.items():
            m = SamePA(d, d[label], pitch).set_swings(d["swing"])
            boot = m.bootstrap(REPS // WORKERS, [SEED, worker])
            if worker == 0:
                point = pd.DataFrame([{"rep": -1, "season": s, **r} for s, r in m.estimate().items()])
                hit = d[label].gt(0)
                n = pd.concat([d[hit].groupby("season").size(), pd.Series({"all": hit.sum()})])
                boot = pd.concat([point.assign(exposed=point["season"].map(n)), boot])
            out.append(boot.assign(sample=sample, model=model))
    return pd.concat(out)


def main():
    with ProcessPoolExecutor(WORKERS) as pool:
        r = pd.concat(pool.map(run, range(WORKERS)), ignore_index=True)
    r["season"] = r["season"].astype(str)
    keys = ["sample", "model", "season"]
    measures = [c for c in r.columns if c not in (*keys, "rep", "exposed")]
    point, boot = r[r["rep"].eq(-1)].set_index(keys), r[r["rep"].ge(0)].groupby(keys)[measures]
    low, high, se = boot.quantile(0.025), boot.quantile(0.975), boot.std()
    t = pd.concat({"estimate": point[measures].stack(), "low": low.stack(), "high": high.stack(), "se": se.stack()}, axis=1)
    t = t.rename_axis([*keys, "measure"]).reset_index()
    t["exposed"] = [point.loc[k, "exposed"] for k in zip(t["sample"], t["model"], t["season"])]

    bias = pd.read_csv(ROOT / "outputs/tables/same_pa_bias.csv")
    # Simulated swings where the comparison average depends on them, true probabilities elsewhere (PLAN)
    swings = bias["sample"].eq("placebo_before_call") | bias["measure"].eq("same_game_diff")
    bias = bias[bias["basis"].eq(np.where(swings, "swings", "probabilities"))].drop(columns=["basis", "bias_at_scale_1"])
    t = t.merge(bias, on=["sample", "model", "measure"], how="left")
    t["corrected"] = t["estimate"] - t["bias"]
    t["corrected_se"] = np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = (t["corrected"] + k * 1.96 * t["corrected_se"] for k in (-1, 1))
    for k in ("lower", "higher"):
        t[f"corrected_sd_20_{k}"] = t["estimate"] - t.pop(f"bias_sd_20_{k}")
    t["test"] = [MEASURES.get((m, x)) if s == "after_call" and y == "all" else None
                 for s, m, y, x in zip(t["sample"], t["model"], t["season"], t["measure"])]
    test = t["test"].notna()
    t["p_uncorrected"] = (2 * norm.sf(t["estimate"].abs() / t["se"])).astype(float)
    t["p"] = 2 * norm.sf(t["corrected"].abs() / t["corrected_se"])
    old = pd.read_csv(ROOT / "outputs/tables/wrong_call_results.csv")
    old = old[old["p_holm"].notna()]["p"].tolist()
    p = pd.Series([*t.loc[test, "p"], *old], [*t.index[test], *(f"old{i}" for i in range(len(old)))]).sort_values()
    holm = np.minimum(np.maximum.accumulate(p * np.arange(len(p), 0, -1)), 1)
    t.loc[test, "p_holm"] = holm.reindex(t.index[test])
    t.to_csv(ROOT / "outputs/tables/same_pa_results.csv", index=False)

    pd.set_option("display.width", 250, "display.max_columns", 30)
    a = t[t["season"].eq("all")].set_index(["sample", "model", "measure"]).drop(columns=["season", "test"])
    print(a.to_string(float_format="{:.4g}".format))
    s = t[t["season"].ne("all") & t["measure"].eq("fully_adjusted_diff") & t["sample"].eq("after_call")]
    print(s[["model", "season", "exposed", "estimate", "corrected", "corrected_low", "corrected_high"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
