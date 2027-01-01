"""Feature 05, pitch type: do batters have their own pitch-type habits? Check A.

Design: docs/FEATURE_VERIFICATION.md.
"""

import importlib

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED
from pitch_groups import NAMES, group_types

count_batter, location = (importlib.import_module(n) for n in ("02_count_batter", "04_location_batter"))
OUT = ROOT / "outputs/tables/feature_verification/05_pitch_type"
MIN_BATTER, SPLITS, REPS = 300, 10, 1000
# Categories: two strikes or not (2) x edge (4) x pitch group (4)
TWO, EDGE, TYPE = (v.ravel() for v in np.meshgrid(range(2), range(4), range(4), indexing="ij"))
C = len(TWO)
BY_TYPE, BY_EDGE = [TYPE == t for t in range(3)], [EDGE == e for e in range(4)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    group, d = group_types(d[d["status"].eq(COMPARISON)].reset_index(drop=True))
    y = d["swing"].to_numpy(float)
    count, side = (d["balls"] * 3 + d["strikes"]).to_numpy(), d["side_code"].to_numpy()
    cell = (count * 4 + side) * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    cat = ((count % 3 == 2) * 4 + side) * 4 + group
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    batter, two = m.unit_batter[m.unit], m.X @ m.two
    W = np.vstack([np.ones(m.nb), rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    fits = [m.fit_fold(f, np.ones(m.nb)) for f in range(FOLDS)]

    def sums(key, size, value, use=slice(None)):
        k = (key * C + cat)[use]
        return [np.bincount(k, v, size * C).reshape(size, C) for v in (None, value[use])]

    centred = lambda unit, v: v - (np.bincount(unit, v) / np.maximum(np.bincount(unit), 1))[unit]
    groups = dict(zip(NAMES, BY_TYPE))
    beta, level, own = (np.mean([x[i] for x in fits], axis=0) for i in range(3))
    rest = y - m.X @ beta - two * own[batter]
    rest -= count_batter.correction(rest - level[m.unit], cell, np.ones(len(d), bool))[cell]
    games, game = np.unique(d["game_pk"], return_inverse=True)
    pairs = []
    for _ in range(SPLITS):
        half = (rng.permutation(len(games)) % 2)[game]
        n, s = sums(batter * 2 + half, m.nb * 2, centred(m.unit * 2 + half, rest))
        pairs.append((n[0::2], s[0::2], n[1::2], s[1::2]))
    a = location.table(pairs, np.arange(m.nb), W, groups)
    n, s = sums(m.unit, m.nu, centred(m.unit, rest))
    pos = {k: i for i, k in enumerate(zip(m.unit_batter, m.unit_season))}
    i, j = np.array([(k, pos[b, t + 1]) for (b, t), k in pos.items() if (b, t + 1) in pos]).T
    b = location.table([(n[i], s[i], n[j], s[j])], m.unit_batter[i], W, groups)
    a = pd.concat([a.assign(check="career halves"), b.assign(check="seasons")], ignore_index=True)
    a.to_csv(OUT / "A_batter_correlations.csv", index=False)
    print(a.round(4).to_string(index=False))

    base = [TWO == 1]
    models = {"now": base, "type": base + BY_TYPE, "edge": base + BY_EDGE, "edge_and_type": base + BY_EDGE + BY_TYPE}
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
        for k, g in models.items():
            a_k, u, M = location.fit(nt, st, m.unit_batter, m.unit_season, sigma2, g)
            error[k] += sse(a_k[:, None] + (u @ M)[m.unit_batter])
            if k == "type":
                keep = u.copy(), M
        u, M = keep
        for q, order in enumerate(orders):
            new = u.copy()
            new[big, 1:] = u[order, 1:]
            p = (new @ M)[m.unit_batter]
            shuffled[q] += sse(count_batter.shrunk_level(nt, st, nt.sum(1), p, m.unit_season, sigma2)[:, None] + p)
    var, rows = y.var(), []
    for k, v in error.items():
        rows.append({"measure": f"r2_{k}", "estimate": 1 - v.sum() / (size.sum() * var)})
    for name, p, q in (("gain_type", "now", "type"), ("gain_edge", "now", "edge"), ("gain_type_after_edge", "edge", "edge_and_type"),
                       ("gain_edge_and_type", "now", "edge_and_type")):
        g = W @ (error[p] - error[q]) / (W @ size * var)
        rows.append({"measure": name, "estimate": g[0], "low": np.percentile(g[1:], 2.5), "high": np.percentile(g[1:], 97.5)})
    total = size[big].sum() * y[np.isin(batter, big)].var()
    own_gain = (error["now"] - error["type"])[big].sum() / total
    g = (error["now"][big].sum() - shuffled[:, big].sum(1)) / total
    rows += [{"measure": "own_type_gain_300plus", "estimate": own_gain},
             {"measure": "shuffled_type_gain_300plus", "estimate": g.mean(), "low": g.min(), "high": g.max()},
             {"measure": "shuffle_p", "estimate": (1 + (g >= own_gain).sum()) / (REPS + 1)}]
    c = pd.DataFrame(rows)
    c.to_csv(OUT / "A_batter_models.csv", index=False)
    print(c.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
