"""Experiments 3 to 5 with the revised model (docs/PLAN.md, amendment 6). Needs bias.csv from simulate.py."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.distance import DistanceContrast, pair_with_distance
from missed_call_chase.revised import CountModel, expected_swing
from missed_call_chase.same_pa import COMPARISON, OTHER_EDGE, SAME_EDGE, analysed, load_all
from missed_call_chase.same_take import Contrast, find_events, pair
from missed_call_chase.two_stage import SEED

OUT, OLD = ROOT / "outputs/tables/revised_model", ROOT / "outputs/tables"
REPS, WORKERS = 1000, 4
TESTS = {"3 own average": "3 main", "3 same game": "3 same game", "3 same edge": "3 same edge", "4 same edge": "4 main",
         "4 all later": "4 test 2", "5 any 0-3": "5 main", "5 any 0-3 minus 12+": "5 test 2"}
# Where the old model's result for the same measure is
OLD_ROWS = {"3 own average": ("same_pa_results.csv", "sample == 'after_call' and model == 'count' and measure == 'fully_adjusted_diff'"),
            "3 same game": ("same_pa_results.csv", "sample == 'after_call' and model == 'count' and measure == 'same_game_diff'"),
            "3 same edge": ("same_pa_results.csv", "sample == 'after_call' and model == 'count_and_pitch' and measure == 'same_edge_diff'"),
            "3 before the call, own average": ("same_pa_results.csv", "sample == 'placebo_before_call' and model == 'count' and measure == 'fully_adjusted_diff'"),
            "3 before the call, same game": ("same_pa_results.csv", "sample == 'placebo_before_call' and model == 'count' and measure == 'same_game_diff'"),
            "4 same edge": ("same_take_results.csv", "measure == 'same_edge_diff'"), "4 other edges": ("same_take_results.csv", "measure == 'other_edges_diff'"),
            "4 all later": ("same_take_results.csv", "measure == 'all_later_diff'")}


def refit(worker):
    """One share of the bootstrap of the count model; worker 0 also returns the point estimates."""
    everything = analysed(load_all(ROOT, SEASONS))
    rng, rows = np.random.default_rng([SEED, worker]), []
    for label, names in (("status", ("3 own average", "3 same game")), ("before_wrong", ("3 before the call, own average", "3 before the call, same game"))):
        d = everything[everything[label].ge(0) & everything["status"].ge(0)].reset_index(drop=True)
        m = CountModel(d, d[label]).set_swings(d["swing"])
        weights = [None] if worker == 0 else []
        weights += [rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb)).astype(float) for _ in range(REPS // WORKERS)]
        for w in weights:
            for season, r in m.estimate(w).items():
                rows += [{"rep": -1 if w is None else 0, "season": str(season), "measure": n, "value": r[k]}
                         for n, k in zip(names, ("own_average_diff", "same_game_diff"))]
                if label == "status":
                    rows.append({"rep": -1 if w is None else 0, "season": str(season), "measure": "3 observed", "value": r["observed_diff"]})
    return pd.DataFrame(rows)


def fixed(part):
    """Measures whose expected swings stay fixed in the bootstrap: same edge of experiment 3, experiments 4 and 5."""
    d = load_all(ROOT, SEASONS)
    out = analysed(d)
    out["rest"] = out["swing"] - expected_swing(out)
    batters = np.unique(out["batter"])
    nb, rows = len(batters), []

    def add(season, estimate):
        rng = np.random.default_rng(SEED)
        rows.extend({"rep": -1, "season": season, "measure": k, "value": v} for k, v in estimate(np.ones(nb)).items())
        for _ in range(REPS):
            w = rng.multinomial(nb, np.full(nb, 1 / nb)).astype(float)
            rows.extend({"rep": 0, "season": season, "measure": k, "value": v} for k, v in estimate(w).items())

    if part == "same take":
        out.to_pickle(ROOT / "data/interim/revised_residuals.pkl")
        key = np.searchsorted(batters, out["batter"]) * 3 + out["status"]
        ok = out["status"].ge(0)
        n, s = (np.bincount(key[ok], v, nb * 3).reshape(nb, 3) for v in (None, out["rest"][ok]))

        def edges(w):
            m = (w @ s) / (w @ n)
            return {"3 same edge": m[SAME_EDGE] - m[OTHER_EDGE], "3 same edge against comparison": m[SAME_EDGE] - m[COMPARISON],
                    "3 other edges against comparison": m[OTHER_EDGE] - m[COMPARISON]}

        add("all", edges)
        p = pair(find_events(d), out, ["batter", "season", "rest"])
        for season in ("all", *SEASONS):
            q = p if season == "all" else p[p["season"].eq(season)]
            c = Contrast(q, batters).set_values(q["rest"])
            add(str(season), lambda w: {f"4 {n}": v for k, v in c.estimate(w).items() for n in [k.replace("_diff", "").replace("_", " ")] if k.endswith("_diff")})
    else:
        p = pair_with_distance(d, out, ["batter", "rest"])
        c = DistanceContrast(p, batters).set_values(p["rest"])
        add("all", lambda w: {f"5 {k[0]} {k[1]}": v for k, v in c.estimate(w).items() if k[2] == "diff"})
    return pd.DataFrame(rows)


def call(job):
    return job[0](job[1])


def old_results():
    rows = []
    for k, (f, q) in OLD_ROWS.items():
        rows.append(pd.read_csv(OLD / f, dtype={"season": str}).query(q).assign(measure=k))
    t = pd.read_csv(OLD / "distance_results.csv").query("measure == 'diff'")
    rows.append(t.assign(season="all", measure="5 " + t["edge"] + " " + t["band"]))
    keep = ["estimate", "low", "high", "corrected", "corrected_low", "corrected_high", "p", "p_holm"]
    return pd.concat(rows).set_index(["measure", "season"])[keep].add_prefix("old_")


def main():
    jobs = [(fixed, "same take"), (fixed, "distance")] + [(refit, i) for i in range(WORKERS)]
    with ProcessPoolExecutor(WORKERS) as pool:
        r = pd.concat(pool.map(call, jobs), ignore_index=True)
    keys = ["measure", "season"]
    boot = r[r["rep"].eq(0)].groupby(keys)["value"]
    t = pd.DataFrame({"estimate": r[r["rep"].eq(-1)].set_index(keys)["value"], "low": boot.quantile(0.025), "high": boot.quantile(0.975),
                      "se": boot.std(), "resamples": boot.size()}).reset_index()
    bias = pd.read_csv(OUT / "bias.csv")[["measure", "bias", "bias_se", "bias_sd_20_lower", "bias_sd_20_higher"]]
    t = t.merge(bias, on="measure", how="left")
    t["corrected"], t["corrected_se"] = t["estimate"] - t["bias"], np.hypot(t["se"], t["bias_se"])
    t["corrected_low"], t["corrected_high"] = (t["corrected"] + k * 1.96 * t["corrected_se"] for k in (-1, 1))
    for k in ("lower", "higher"):
        t[f"corrected_sd_20_{k}"] = t["estimate"] - t.pop(f"bias_sd_20_{k}")
    t["p"] = 2 * norm.sf(t["corrected"].abs() / t["corrected_se"])
    t["test"] = [TESTS.get(m) if s == "all" else None for m, s in zip(t["measure"], t["season"])]
    earlier = pd.concat([pd.read_csv(f).query("p_holm.notna()")["p"] for f in (ROOT / "data/reference/removed_tests.csv", OLD / "same_pa_results.csv",
                                                                              OLD / "same_take_results.csv", OLD / "distance_results.csv")])
    ps = pd.concat([t.loc[t["test"].notna(), "p"], earlier.set_axis([f"old{i}" for i in range(len(earlier))])]).sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(ps * np.arange(len(ps), 0, -1)), 1).reindex(t.index)
    t = t.merge(old_results().reset_index(), on=keys, how="left")
    t.to_csv(OUT / "results.csv", index=False)
    print("tests in the Holm correction:", len(ps))
    pd.set_option("display.width", 250, "display.max_columns", 30)
    points = [c for c in t.columns if c in ("estimate", "low", "high", "bias", "corrected", "corrected_low", "corrected_high", "old_estimate", "old_corrected", "old_corrected_low", "old_corrected_high")]
    show = t.assign(**{c: t[c] * 100 for c in points})
    print(show[show["season"].eq("all")][["measure", *points, "p", "p_holm", "resamples"]].to_string(index=False, float_format="{:.3g}".format))
    print(show[show["season"].ne("all") & show["measure"].isin(["3 own average", "4 same edge"])][
        ["measure", "season", "corrected", "corrected_low", "corrected_high", "old_corrected"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
