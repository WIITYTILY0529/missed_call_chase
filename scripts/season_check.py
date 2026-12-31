"""Compare batters' season chase rates computed by the expected-swing model with the actual rates.

same_season: each game is predicted without itself, but the batter's other games of that season are used.
next_season: trained only on earlier seasons, with the batter's level taken from the season before.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.distance import ALONG, PRIOR_PITCHES, along_edge, expected_swing
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, controls, load_all
from missed_call_chase.two_stage import FOLDS

MIN_PITCHES = 300


def cells(d):
    outside = np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    return (((d["balls"] * 3 + d["strikes"]) * 4 + d["side_code"]) * 9 + outside).to_numpy() * ALONG + along_edge(d)


def fit_all(d):
    """Fit on every row. The stored sums leave one fold out, so adding them up counts each row FOLDS - 1 times."""
    m = SamePA(d, np.zeros(len(d), int)).set_swings(d["swing"])
    m.xtx, m.xty, m.yy = ([sum(a[f] for f in range(FOLDS)) / (FOLDS - 1)] for a in (m.xtx, m.xty, m.yy))
    m.tn, m.ty, m.tx = (a.sum(axis=1, keepdims=True) / (FOLDS - 1) for a in (m.tn, m.ty, m.tx))
    beta, level, own = m.fit_fold(0, np.ones(m.nb))
    assert np.allclose(m.tn[:, 0], np.bincount(m.unit))
    return m, beta, level, own


def forecast(train, test, year):
    """Expected swing for `test`; NaN for batters who did not play in the season before."""
    m, beta, level, own = fit_all(train)
    b = m.unit_batter[m.unit]
    rest = train["swing"].to_numpy() - (m.X @ beta + level[m.unit] + (m.X @ m.two) * own[b])
    size = 12 * 36 * ALONG
    k = cells(train)
    fix = np.bincount(k, rest, size) / (np.bincount(k, minlength=size) + PRIOR_PITCHES)
    last = m.seasons[m.unit_season] == year - 1
    ids = m.batters[m.unit_batter[last]]
    X, _ = controls(test)
    pitch = X @ beta + fix[cells(test)]
    n = np.bincount(m.unit)[last]
    average = np.average(level[last], weights=n)
    return (pitch + test["batter"].map(pd.Series(level[last], ids)).to_numpy()
            + (X @ m.two) * test["batter"].map(pd.Series(own, m.batters)).to_numpy(), pitch + average)


def score(actual, predicted):
    e = predicted - actual
    return {"correlation": np.corrcoef(actual, predicted)[0, 1], "mean_error": e.mean(),
            "mean_abs_error": e.abs().mean(), "rmse": (e**2).mean()**0.5, "within_3_points": (e.abs() <= 0.03).mean()}


def main():
    d = analysed(load_all(ROOT, SEASONS))
    d["same_season"] = expected_swing(d)
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    d["next_season"], d["average_batter"] = np.nan, np.nan
    for year in SEASONS[1:]:
        t = d["season"].eq(year)
        a, b = forecast(d[d["season"] < year].reset_index(drop=True), d[t], year)
        d.loc[t, "next_season"], d.loc[t, "average_batter"] = a, b

    p = d["same_season"].clip(0, 1)
    g = d.assign(noise=p * (1 - p)).groupby(["batter", "season"]).agg(
        pitches=("swing", "size"), actual=("swing", "mean"), same_season=("same_season", "mean"),
        next_season=("next_season", "mean"), average_batter=("average_batter", "mean"), noise=("noise", "sum")).reset_index()
    g["chance_sd"] = g.pop("noise")**0.5 / g["pitches"]
    last = g[["batter", "season", "pitches", "actual"]].assign(season=g["season"] + 1)
    g = g.merge(last, on=["batter", "season"], how="left", suffixes=("", "_last"))
    g.to_csv(ROOT / "outputs/tables/season_check.csv", index=False)

    a = g[g["pitches"] >= MIN_PITCHES]
    b = a[a["pitches_last"] >= MIN_PITCHES]
    rows = [{"sample": "all", "prediction": "same_season", "n": len(a), **score(a["actual"], a["same_season"])}]
    rows += [{"sample": "played both seasons", "prediction": c, "n": len(b), **score(b["actual"], b[c])}
             for c in ("same_season", "next_season", "actual_last", "average_batter")]
    rows += [{"sample": s, "prediction": "next_season", "n": len(x), **score(x["actual"], x["next_season"])} for s, x in b.groupby("season")]
    s = pd.DataFrame(rows)
    s.to_csv(ROOT / "outputs/tables/season_check_summary.csv", index=False)
    print(s.round(4).to_string(index=False))
    print("actual sd", round(b["actual"].std(), 4), "chance alone, rmse", round((b["chance_sd"]**2).mean()**0.5, 4))


if __name__ == "__main__":
    main()
