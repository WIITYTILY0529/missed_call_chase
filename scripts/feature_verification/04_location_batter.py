"""Feature 04, location: do batters have their own location habits? Check A.

Design: docs/FEATURE_VERIFICATION.md.
"""

import importlib

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS, SIDES
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED, shrink_variance

count_batter = importlib.import_module("02_count_batter")
OUT = ROOT / "outputs/tables/feature_verification/04_location"
MIN_PITCHES, MIN_BATTER, SPLITS, REPS = 50, 300, 10, 1000
NEAR = ["0-3 in", "3-9 in", "over 9 in"]
# Categories: two strikes or not (2) x edge (4) x distance (3)
TWO, EDGE, DIST = (v.ravel() for v in np.meshgrid(range(2), range(4), range(3), indexing="ij"))
C = len(TWO)
BY_EDGE, BY_DIST = [EDGE == e for e in range(4)], [DIST == k for k in range(3)]
BY_BOTH = [(EDGE == e) & (DIST == k) for e in range(4) for k in range(3)]
GROUPS = {**dict(zip(SIDES, BY_EDGE)), **dict(zip(NEAR, BY_DIST)),
          **{f"{SIDES[e]}, {NEAR[k]}": (EDGE == e) & (DIST == k) for e in range(4) for k in range(3)}}


def table(pairs, code, W, groups=GROUPS):
    rows = []
    for name, g in groups.items():
        r, c, size = [], [], []
        for n1, s1, n2, s2 in pairs:
            a, b = n1[:, g].sum(1), n2[:, g].sum(1)
            ok = (a >= MIN_PITCHES) & (b >= MIN_PITCHES)
            x, y = s1[:, g].sum(1) / np.maximum(a, 1), s2[:, g].sum(1) / np.maximum(b, 1)
            q = count_batter.compare(x, y, ok, code, W)
            r.append(q[0]); c.append(q[1]); size.append(ok.sum())
        r, sd = np.mean(r, 0), np.sqrt(np.maximum(np.mean(c, 0), 0))
        lo, hi = np.percentile(np.c_[r, sd][1:], [2.5, 97.5], axis=0)
        rows.append({"group": name, "n": int(np.mean(size)), "correlation": r[0], "low": lo[0], "high": hi[0],
                     "true_sd": sd[0], "true_sd_low": lo[1], "true_sd_high": hi[1]})
    return pd.DataFrame(rows)


def fit(n, s, unit_batter, unit_season, sigma2, groups):
    """Batter-season levels plus one shrunk response per batter and group; groups may overlap and add up."""
    nb, N, C = unit_batter.max() + 1, n.sum(1), n.shape[1]
    by = lambda v: np.column_stack([np.bincount(unit_batter, v[:, c], nb) for c in range(C)])
    nbc, sbc, u = by(n), by(s), np.zeros((nb, len(groups)))
    M = np.array(groups, float).reshape(len(groups), C)
    for _ in range(30):
        level = count_batter.shrunk_level(n, s, N, (u @ M)[unit_batter], unit_season, sigma2)
        rest = sbc - by(n * level[:, None])
        for g, mask in enumerate(groups):
            other = u @ M - u[:, [g]] * M[g]
            size = nbc[:, mask].sum(1)
            raw = np.divide((rest - nbc * other)[:, mask].sum(1), size, out=np.zeros(nb), where=size > 0)
            tau = shrink_variance(size * raw**2, size, np.ones(nb), sigma2)
            u[:, g] = raw * tau * size / (tau * size + sigma2)
    return count_batter.shrunk_level(n, s, N, (u @ M)[unit_batter], unit_season, sigma2), u, M


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    y = d["swing"].to_numpy(float)
    count, side = (d["balls"] * 3 + d["strikes"]).to_numpy(), d["side_code"].to_numpy()
    cell = (count * 4 + side) * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    cat = ((count % 3 == 2) * 4 + side) * 3 + np.digitize(d["margin"], [3, 9], right=True)
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    batter, two = m.unit_batter[m.unit], m.X @ m.two
    W = np.vstack([np.ones(m.nb), rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    fits = [m.fit_fold(f, np.ones(m.nb)) for f in range(FOLDS)]

    def sums(key, size, value, use=slice(None)):
        k = (key * C + cat)[use]
        return [np.bincount(k, v, size * C).reshape(size, C) for v in (None, value[use])]

    centred = lambda unit, v: v - (np.bincount(unit, v) / np.maximum(np.bincount(unit), 1))[unit]

    beta, level, own = (np.mean([x[i] for x in fits], axis=0) for i in range(3))
    rest = y - m.X @ beta - two * own[batter]
    rest -= count_batter.correction(rest - level[m.unit], cell, np.ones(len(d), bool))[cell]
    games, game = np.unique(d["game_pk"], return_inverse=True)
    pairs = []
    for _ in range(SPLITS):
        half = (rng.permutation(len(games)) % 2)[game]
        n, s = sums(batter * 2 + half, m.nb * 2, centred(m.unit * 2 + half, rest))
        pairs.append((n[0::2], s[0::2], n[1::2], s[1::2]))
    a = table(pairs, np.arange(m.nb), W)
    a.to_csv(OUT / "A_batter_split_half.csv", index=False)
    print("Split half\n" + a.round(4).to_string(index=False))
    n, s = sums(m.unit, m.nu, centred(m.unit, rest))
    pos = {k: i for i, k in enumerate(zip(m.unit_batter, m.unit_season))}
    i, j = np.array([(k, pos[b, t + 1]) for (b, t), k in pos.items() if (b, t + 1) in pos]).T
    b = table([(n[i], s[i], n[j], s[j])], m.unit_batter[i], W)
    b.to_csv(OUT / "A_batter_year_to_year.csv", index=False)
    print("Year to year\n" + b.round(4).to_string(index=False))

    base = [TWO == 1]
    models = {"now": base, "edge": base + BY_EDGE, "distance": base + BY_DIST, "edge_and_distance": base + BY_BOTH}
    error = {k: np.zeros(m.nb) for k in models}
    size = np.bincount(batter, minlength=m.nb)
    big = np.flatnonzero(size >= MIN_BATTER)
    orders, shuffled = [rng.permutation(big) for _ in range(REPS)], np.zeros((REPS, m.nb))
    for f, (beta, level, own) in enumerate(fits):
        out = m.fold == f
        pitch = m.X @ beta
        e = y - pitch - level[m.unit] - two * own[batter]
        fix = count_batter.correction(e, cell, ~out)
        r, sigma2 = y - pitch - fix[cell], (e - fix[cell])[~out].var()
        (nt, st), (nh, sh) = sums(m.unit, m.nu, r, ~out), sums(m.unit, m.nu, r, out)
        qh = sums(m.unit, m.nu, r**2, out)[1]
        sse = lambda p: np.bincount(m.unit_batter, (qh - 2 * p * sh + nh * p**2).sum(1), m.nb)
        for k, groups in models.items():
            a_k, u, M = fit(nt, st, m.unit_batter, m.unit_season, sigma2, groups)
            error[k] += sse(a_k[:, None] + (u @ M)[m.unit_batter])
            if k == "edge":
                keep = u.copy(), M
        u, M = keep
        for q, order in enumerate(orders):
            new = u.copy()
            new[big, 1:] = u[order, 1:]  # own two-strike response kept, edge profile from another batter
            p = (new @ M)[m.unit_batter]
            shuffled[q] += sse(count_batter.shrunk_level(nt, st, nt.sum(1), p, m.unit_season, sigma2)[:, None] + p)
    var = y.var()
    rows = [{"measure": f"r2_{k}", "estimate": 1 - v.sum() / (size.sum() * var)} for k, v in error.items()]
    for k in ("edge", "distance", "edge_and_distance"):
        g = W @ (error["now"] - error[k]) / (W @ size * var)
        rows.append({"measure": f"gain_{k}", "estimate": g[0], "low": np.percentile(g[1:], 2.5), "high": np.percentile(g[1:], 97.5)})
    total = size[big].sum() * y[np.isin(batter, big)].var()
    own_gain = (error["now"] - error["edge"])[big].sum() / total
    g = (error["now"][big].sum() - shuffled[:, big].sum(1)) / total
    rows += [{"measure": "own_edge_gain_300plus", "estimate": own_gain},
             {"measure": "shuffled_edge_gain_300plus", "estimate": g.mean(), "low": g.min(), "high": g.max()},
             {"measure": "shuffle_p", "estimate": (1 + (g >= own_gain).sum()) / (REPS + 1)}]
    c = pd.DataFrame(rows)
    c.to_csv(OUT / "A_batter_models.csv", index=False)
    print("Models\n" + c.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
