"""Wrong strike against correct ball after the same taken pitch (docs/PLAN.md, amendment 4)."""

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, OTHER_EDGE, SAME_EDGE, analysed, load_all
from missed_call_chase.same_take import Contrast, expected_swing, find_events, pair
from missed_call_chase.two_stage import SEED

REPS = 1000
TESTS = {"same_edge": "main", "all_later": "test 2"}


def main():
    tables = ROOT / "outputs/tables"
    d = load_all(ROOT, SEASONS)
    out = analysed(d)
    out["rest"] = out["swing"] - expected_swing(out)
    batters = np.unique(out["batter"])

    # Earlier same-edge result with the added count x edge x distance correction
    mean = out.groupby("status")["rest"].mean()
    recheck = pd.Series({"same_edge": mean[SAME_EDGE] - mean[COMPARISON], "other_edges": mean[OTHER_EDGE] - mean[COMPARISON]})
    recheck.rename("rest").to_csv(tables / "same_pa_edge_recheck.csv", index_label="edge")
    print("earlier edge result rechecked (points)", (recheck * 100).round(2).to_dict())

    p = pair(find_events(d), out, ["batter", "season", "status", "rest"])
    print("pairs", p.groupby(["wrong", "same"]).size().to_dict())
    print("ball group pitches after a later wrong call:", round(p.loc[p["wrong"].eq(0), "status"].gt(0).mean(), 4))
    rows = []
    for season in ("all", *SEASONS):
        q = p if season == "all" else p[p["season"].eq(season)]
        c = Contrast(q, batters).set_values(q["rest"])
        rng = np.random.default_rng(SEED)
        boot = pd.DataFrame([c.estimate(rng.multinomial(c.nb, np.full(c.nb, 1 / c.nb)).astype(float)) for _ in range(REPS)])
        for m, v in c.estimate().items():
            edge = {"same": [1], "othe": [0], "all_": [0, 1]}[m[:4]]
            n = q[q["same"].isin(edge)].groupby("wrong").size()
            rows.append({"season": season, "measure": m, "n_wrong": n[1], "n_ball": n[0], "estimate": v,
                         "low": boot[m].quantile(0.025), "high": boot[m].quantile(0.975), "se": boot[m].std()})
    t = pd.DataFrame(rows)
    bias = pd.read_csv(tables / "same_take_bias.csv").drop(columns="corrected_error_at_plus_1")
    t = t.merge(bias.assign(measure=bias["measure"] + "_diff"), on="measure", how="left")
    t["corrected"], t["corrected_se"] = t["estimate"] - t["bias"], np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = (t["corrected"] + k * 1.96 * t["corrected_se"] for k in (-1, 1))
    for k in ("lower", "higher"):
        t[f"corrected_sd_20_{k}"] = t["estimate"] - t.pop(f"bias_sd_20_{k}")
    t["p_uncorrected"] = 2 * norm.sf(t["estimate"].abs() / t["se"])
    t["p"] = 2 * norm.sf(t["corrected"].abs() / t["corrected_se"])
    t["test"] = [TESTS.get(m.removesuffix("_diff")) if s == "all" and m.endswith("_diff") else None
                 for s, m in zip(t["season"], t["measure"])]

    old = [pd.read_csv(tables / f).query("p_holm.notna()")["p"] for f in (ROOT / "data/reference/removed_tests.csv", "same_pa_results.csv")]
    new = t.index[t["test"].notna()]
    ps = pd.concat([t.loc[new, "p"], pd.concat(old).set_axis([f"old{i}" for i in range(sum(map(len, old)))])]).sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(ps * np.arange(len(ps), 0, -1)), 1).reindex(t.index)
    print("tests in the Holm correction:", len(ps))
    t.to_csv(tables / "same_take_results.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(t[t["season"].eq("all")].drop(columns="season").to_string(index=False, float_format="{:.4g}".format))
    print(t[t["season"].ne("all") & t["measure"].eq("same_edge_diff")][
        ["season", "n_wrong", "estimate", "corrected", "corrected_low", "corrected_high"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
