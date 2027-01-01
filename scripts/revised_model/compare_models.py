"""Old against revised model on unseen games (docs/PLAN.md, amendment 6). Comparison pitches only."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from missed_call_chase import distance
from missed_call_chase.design import COUNTS, MARGIN_BINS, ROOT, SEASONS, SIDES
from missed_call_chase.revised import CHANGES, CountModel, fit_predict, units_and_folds
from missed_call_chase.same_pa import COMPARISON, analysed, load_all
from missed_call_chase.two_stage import SEED

OUT = ROOT / "outputs/tables/revised_model"
VERSIONS = {"old model": None, "old model, new code": (), **{f"only {c}": (c,) for c in CHANGES}, "revised model": CHANGES}
WORKERS, REPS = 3, 1000


def load():
    d = analysed(load_all(ROOT, SEASONS))
    return d[d["status"].eq(COMPARISON)].reset_index(drop=True)


def run(worker):
    d = load()
    names = list(VERSIONS)[worker::WORKERS]
    return {k: (distance.expected_swing(d) if VERSIONS[k] is None else fit_predict(d, VERSIONS[k])) for k in names}


def pair_sd(rest, key):
    """Spread of average errors between groups beyond chance: mean product of residual pairs within groups."""
    n, s, q = np.bincount(key), np.bincount(key, rest), np.bincount(key, rest**2)
    return max((s**2 - q).sum() / (n * (n - 1.0)).sum(), 0) ** 0.5


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(WORKERS) as pool:
        e = {k: v for part in pool.map(run, range(WORKERS)) for k, v in part.items()}
    d = load()
    y = d["swing"].to_numpy(float)
    unit, batters, unit_batter, _, _, _ = units_and_folds(d)
    batter, nb = unit_batter[unit], len(batters)
    W = np.vstack([np.ones(nb), np.random.default_rng(SEED).multinomial(nb, np.full(nb, 1 / nb), size=REPS)]).astype(float)
    size, var = W @ np.bincount(batter), y.var()
    sse = {k: np.bincount(batter, (y - v)**2, nb) for k, v in e.items()}
    rows = []
    for k in VERSIONS:
        gain = W @ (sse["old model"] - sse[k]) / size
        lo, hi = np.percentile(gain[1:], [2.5, 97.5])
        rows.append({"version": k, "mse": sse[k].sum() / len(y), "r2": 1 - sse[k].sum() / (len(y) * var), "mse_lower_by": gain[0], "low": lo, "high": hi,
                     "r2_gain_points": gain[0] / var * 100, "r2_gain_low": lo / var * 100, "r2_gain_high": hi / var * 100})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "model_comparison.csv", index=False)
    print(t.to_string(index=False, float_format="{:.5g}".format))

    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    band = np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    own = CountModel(d, d["status"]).set_swings(y).expected()
    errors, worst = [], {}
    for name, v in (("old model", e["old model"]), ("revised model", e["revised model"]), ("own average by count", own)):
        f = pd.DataFrame({"count": np.array(COUNTS)[count], "season": d["season"], "edge": np.array(SIDES)[d["side_code"]], "distance_band": band, "error": y - v})
        for keys in (["count"], ["count", "season"], ["edge", "distance_band"], ["season"]):
            g = f.groupby(keys)["error"].agg(["size", "mean"]).reset_index()
            worst[name, " x ".join(keys)] = g["mean"].abs().max() * 100
            errors.append(g.assign(model=name, by=" x ".join(keys)))
        r = (y - v)
        for label, key in (("batter x edge", batter * 4 + d["side_code"].to_numpy()), ("batter-season x strikes", unit * 3 + count % 3)):
            worst[name, f"spread over {label}"] = pair_sd(r, pd.factorize(key)[0]) * 100
    pd.concat(errors).to_csv(OUT / "average_errors.csv", index=False)
    s = pd.Series(worst).unstack(0)
    s.index.name = "largest average error, points"
    s.to_csv(OUT / "average_error_summary.csv")
    print(s.round(3).to_string())
    better = t.set_index("version").loc["revised model", "low"] > 0
    flat = s.loc[["count", "count x season"], ["revised model", "own average by count"]].to_numpy().max() < 1
    print("CHECK 1, lower error than the old model:", "PASS" if better else "FAIL")
    print("CHECK 2, average error under 1 point by count and season:", "PASS" if flat else "FAIL")


if __name__ == "__main__":
    main()
