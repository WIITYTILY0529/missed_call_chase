"""Feature 01, the batter's level by season: split-half (A), shuffled labels (B) and level models (D).

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED, shrink_variance

OUT = ROOT / "outputs/tables/feature_verification/01_batter_level"
MIN_PITCHES, SPLITS, REPS = 300, 10, 1000


def raw_levels(d):
    """Each batter-season's level from every row of `d`, before shrinkage, relative to its season average."""
    m = SamePA(d, np.zeros(len(d), int)).set_swings(d["swing"])
    m.xtx, m.xty, m.yy = ([sum(a[f] for f in range(FOLDS)) / (FOLDS - 1)] for a in (m.xtx, m.xty, m.yy))
    m.tn, m.ty, m.tx = (a.sum(axis=1, keepdims=True) / (FOLDS - 1) for a in (m.tn, m.ty, m.tx))
    beta, _, own = m.fit_fold(0, np.ones(m.nb))
    n = m.tn[:, 0]
    total = m.ty[:, 0] - m.tx[:, 0] @ beta - (m.tx[:, 0] @ m.two) * own[m.unit_batter]
    mean = np.bincount(m.unit_season, total) / np.bincount(m.unit_season, n)
    index = pd.MultiIndex.from_arrays([m.batters[m.unit_batter], m.seasons[m.unit_season]], names=["batter", "season"])
    return pd.Series(total / n - mean[m.unit_season], index)


def correlation(x, y, w):
    x, y = x - (w @ x) / w.sum(), y - (w @ y) / w.sum()
    return (w @ (x * y)) / np.sqrt((w @ x**2) * (w @ y**2))


def split_half(d, rng):
    size = d.groupby(["batter", "season"]).size()
    keep = size.index[size >= MIN_PITCHES]
    games, code = np.unique(d["game_pk"], return_inverse=True)
    halves = []
    for s in range(SPLITS):
        side = (rng.permutation(len(games)) % 2)[code]
        a, b = (raw_levels(d[side == k].reset_index(drop=True)).reindex(keep) for k in (0, 1))
        t = pd.DataFrame({"split": s, "half_1": a, "half_2": b}).reset_index()
        assert t.notna().all().all()
        t["random_batter"] = t.groupby("season")["half_2"].transform(lambda v: rng.permutation(v.to_numpy()))
        halves.append(t)
    h = pd.concat(halves, ignore_index=True)
    batters, code = np.unique(h["batter"], return_inverse=True)
    splits = [(h.index[h["split"] == s], code[h["split"] == s]) for s in range(SPLITS)]

    def score(w):
        out = []
        for column in ("half_2", "random_batter"):
            out.append(np.mean([correlation(h["half_1"].to_numpy()[i], h[column].to_numpy()[i], w[c]) for i, c in splits]))
        return [*out, 2 * out[0] / (1 + out[0])]

    est = score(np.ones(len(batters)))
    boot = np.array([score(rng.multinomial(len(batters), np.full(len(batters), 1 / len(batters))).astype(float)) for _ in range(REPS)])
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    r = pd.DataFrame({"measure": ["same batter, other half", "random batter, other half", "full season (Spearman-Brown)"],
                      "estimate": est, "low": lo, "high": hi, "batter_seasons": len(keep), "batters": len(batters)})
    h[h["split"] == 0].drop(columns="split").to_csv(OUT / "A_split_half_levels.csv", index=False)
    r.to_csv(OUT / "A_split_half.csv", index=False)
    print(r.round(4).to_string(index=False))
    by = [correlation(*(h.loc[i, c].to_numpy() for c in ("half_1", "half_2")), np.ones(len(i))) for i, _ in splits]
    print("by split", np.round(by, 3))


def levels_by_model(m, f):
    """Level of every batter-season without fold f: season average, one per career, one per season."""
    w = np.ones(m.nb)
    beta, season_level, own = m.fit_fold(f, w)
    n = m.tn[:, f]
    sigma2 = (w @ m.yy[f] - beta @ (w @ m.xty[f])) / (n.sum() - (n > 0).sum() - len(beta))
    total = m.ty[:, f] - m.tx[:, f] @ beta - (m.tx[:, f] @ m.two) * own[m.unit_batter]
    average = (np.bincount(m.unit_season, total) / np.bincount(m.unit_season, n))[m.unit_season]
    rest, size = np.bincount(m.unit_batter, total - n * average), np.bincount(m.unit_batter, n)
    dev = np.divide(rest, size, out=np.zeros(m.nb), where=size > 0)
    tau = shrink_variance(size * dev**2, size, w, sigma2)
    career = dev * tau * size / (tau * size + sigma2)
    return beta, own, np.column_stack([average, average + career[m.unit_batter], season_level])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    print("A. Split half")
    split_half(d, rng)

    # Sums per batter-season and fold are enough: error = sum(r^2) - 2 L sum(r) + n L^2, with r = swing minus the rest
    y = d["swing"].to_numpy(float)
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    L = np.zeros((m.nu, FOLDS, 3))
    r = np.empty(len(d))
    for f in range(FOLDS):
        beta, own, L[:, f] = levels_by_model(m, f)
        k = m.fold == f
        r[k] = y[k] - m.X[k] @ beta - (m.X[k] @ m.two) * own[m.unit_batter[m.unit[k]]]
    key, shape = m.unit * FOLDS + m.fold, (m.nu, FOLDS)
    n, s1, s2 = (np.bincount(key, v, m.nu * FOLDS).reshape(shape) for v in (np.ones(len(d)), r, r**2))
    error = lambda level: (s2 - 2 * level * s1 + n * level**2).sum(axis=1)
    e = np.column_stack([error(L[:, :, j]) for j in range(3)])
    size, var = n.sum(axis=1), y.var()
    check = ((y - m.expected())**2).sum()
    assert np.isclose(check, e[:, 2].sum()), (check, e[:, 2].sum())

    print("B. Shuffled labels")
    big = np.flatnonzero(size >= MIN_PITCHES)
    yy = y[np.isin(m.unit, big)].var() * size[big].sum()
    groups = [big[m.unit_season[big] == s] for s in range(len(m.seasons))]
    base = e[big, 0].sum()
    shuffled = []
    for _ in range(REPS):
        new = L[:, :, 2].copy()
        for g in groups:
            new[g] = L[rng.permutation(g), :, 2]
        shuffled.append((base - error(new)[big].sum()) / yy)
    shuffled, own = np.array(shuffled), (base - e[big, 2].sum()) / yy
    pd.DataFrame({"r2_gain": shuffled}).to_csv(OUT / "B_shuffled_labels_draws.csv", index=False)
    b = pd.DataFrame([{"batter_seasons": len(big), "pitches": size[big].sum(), "r2_season_average": 1 - base / yy,
                       "gain_own": own, "gain_shuffled_mean": shuffled.mean(), "gain_shuffled_min": shuffled.min(),
                       "gain_shuffled_max": shuffled.max(), "p": (1 + (shuffled >= own).sum()) / (REPS + 1)}])
    b.to_csv(OUT / "B_shuffled_labels.csv", index=False)
    print(b.T.round(5).to_string(header=False))

    print("D. Level models")
    rows = []
    W = rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS).astype(float)
    sums = lambda v, k: np.bincount(m.unit_batter[k], v[k], m.nb)
    seasons_played = np.bincount(m.unit_batter)[m.unit_batter]
    for name, k in (("all", size > 0), ("under 300 pitches", size < MIN_PITCHES), ("300 to 799", (size >= 300) & (size < 800)),
                    ("800 or more", size >= 800), ("batters with 2+ seasons", seasons_played > 1)):
        total = size[k].sum() * var
        row = {"sample": name, "batter_seasons": k.sum(), "pitches": size[k].sum()}
        for j, c in enumerate(("none", "career", "season")):
            row[f"r2_{c}"] = 1 - e[k, j].sum() / total
        for c, (i, j) in {"career_minus_none": (0, 1), "season_minus_career": (1, 2), "season_minus_none": (0, 2)}.items():
            part, count = sums(e[:, i] - e[:, j], k), sums(size, k)
            row[c] = part.sum() / total
            row[f"{c}_low"], row[f"{c}_high"] = np.percentile(W @ part / (W @ count * var), [2.5, 97.5])
        rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "D_level_models.csv", index=False)
    print((t.set_index("sample").iloc[:, 2:] * 100).T.round(3).to_string())
    print(t[["sample", "batter_seasons", "pitches"]].to_string(index=False))


if __name__ == "__main__":
    main()
