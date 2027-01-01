"""Feature 02, count: is a batter's response to the count his own? Checks A, B and C.

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED, shrink_variance

OUT = ROOT / "outputs/tables/feature_verification/02_count"
MIN_COUNT, MIN_BATTER, SPLITS, REPS = 50, 300, 10, 1000
STRIKES = np.arange(12) % 3
GROUPS = {**{c: np.arange(12) == i for i, c in enumerate(COUNTS)},
          **{f"{s} strike{'s' * (s != 1)}": STRIKES == s for s in range(3)}}


def correction(rest, cell, use):
    """Average of `rest` by count, edge and distance over the rows in `use`."""
    return np.bincount(cell[use], rest[use], 432) / np.maximum(np.bincount(cell[use], minlength=432), 1)


def compare(x, y, ok, code, W):
    """Correlation and covariance of x and y over rows `ok`; the first row of W is the estimate."""
    if not ok.any():
        return np.full(len(W), np.nan), np.full(len(W), np.nan)
    w = W[:, code[ok]]
    x, y, n = x[ok], y[ok], w.sum(1)
    mx, my = w @ x / n, w @ y / n
    cov, vx, vy = w @ (x * y) / n - mx * my, w @ x**2 / n - mx**2, w @ y**2 / n - my**2
    return cov / np.sqrt(vx * vy), cov


def table(pairs, code, W):
    """`pairs`: list of (n1, s1, n2, s2), one row per batter (or batter and season pair) and one column per count."""
    rows = []
    for name, g in GROUPS.items():
        r, c, n = [], [], []
        for n1, s1, n2, s2 in pairs:
            a, b = n1[:, g].sum(1), n2[:, g].sum(1)
            ok = (a >= MIN_COUNT) & (b >= MIN_COUNT)
            x, y = s1[:, g].sum(1) / np.maximum(a, 1), s2[:, g].sum(1) / np.maximum(b, 1)
            q = compare(x, y, ok, code, W)
            r.append(q[0]); c.append(q[1]); n.append(ok.sum())
        r, sd = np.mean(r, 0), np.sqrt(np.maximum(np.mean(c, 0), 0))
        lo, hi = np.percentile(np.c_[r, sd][1:], [2.5, 97.5], axis=0)
        rows.append({"count": name, "n": int(np.mean(n)), "correlation": r[0], "low": lo[0], "high": hi[0],
                     "true_sd": sd[0], "true_sd_low": lo[1], "true_sd_high": hi[1]})
    return pd.DataFrame(rows)


def fit_profiles(n, s, unit_batter, unit_season, sigma2, groups, taus=None):
    """Batter-season levels and batters' own count deviations, each shrunk, by alternating until stable.

    n, s: pitches and summed residuals by batter-season and count. groups: counts sharing one deviation.
    taus: optional list that receives the variance of true deviations for each group.
    """
    nb, N = unit_batter.max() + 1, n.sum(1)
    dev = np.zeros((nb, 12))
    by = lambda v: np.column_stack([np.bincount(unit_batter, v[:, c], nb) for c in range(12)])
    nbc, sbc = by(n), by(s)
    for _ in range(20 if groups else 1):
        level = shrunk_level(n, s, N, dev[unit_batter], unit_season, sigma2)
        rest = sbc - by(n * level[:, None])
        found = []
        for g in groups:
            size = nbc[:, g].sum(1)
            raw = np.divide(rest[:, g].sum(1), size, out=np.zeros(nb), where=size > 0)
            tau = shrink_variance(size * raw**2, size, np.ones(nb), sigma2)
            dev[:, g] = (raw * tau * size / (tau * size + sigma2))[:, None]
            found.append(tau)
    if taus is not None:
        taus.append(found)
    return shrunk_level(n, s, N, dev[unit_batter], unit_season, sigma2), dev


def shrunk_level(n, s, N, dev, unit_season, sigma2):
    total = s.sum(1) - (n * dev).sum(1)
    mean = (np.bincount(unit_season, total) / np.bincount(unit_season, N))[unit_season]
    d = np.divide(total, N, out=mean.copy(), where=N > 0) - mean
    tau = shrink_variance(N * d**2, N, np.ones(len(N)), sigma2)
    return mean + d * tau * N / (tau * N + sigma2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    y = d["swing"].to_numpy(float)
    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    cell = (count * 4 + d["side_code"].to_numpy()) * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    W = np.vstack([np.ones(m.nb), rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    fits = [m.fit_fold(f, np.ones(m.nb)) for f in range(FOLDS)]

    def sums(key, size, value):
        k = key * 12 + count
        return [np.bincount(k, v, size * 12).reshape(size, 12) for v in (None, value)]

    def deviations(unit, rest):
        """Residual minus the batter-season's own average; `unit` may be split into halves."""
        return rest - (np.bincount(unit, rest) / np.maximum(np.bincount(unit), 1))[unit]

    # A and B describe all pitches, so they use the average of the five fits
    beta, level, own = (np.mean([x[i] for x in fits], axis=0) for i in range(3))
    pitch = m.X @ beta
    batter = m.unit_batter[m.unit]
    fix = correction(y - pitch - level[m.unit] - (m.X @ m.two) * own[batter], cell, np.ones(len(d), bool))
    rest = y - pitch - fix[cell]

    games, game = np.unique(d["game_pk"], return_inverse=True)
    pairs = []
    for _ in range(SPLITS):
        half = (rng.permutation(len(games)) % 2)[game]
        n, s = sums(batter * 2 + half, m.nb * 2, deviations(m.unit * 2 + half, rest))
        pairs.append((n[0::2], s[0::2], n[1::2], s[1::2]))
    a = table(pairs, np.arange(m.nb), W)
    a.to_csv(OUT / "A_batter_split_half.csv", index=False)
    print("A\n" + a.round(4).to_string(index=False))

    n, s = sums(m.unit, m.nu, deviations(m.unit, rest))
    pos = {(b, t): i for i, (b, t) in enumerate(zip(m.unit_batter, m.unit_season))}
    i, j = np.array([(k, pos[b, t + 1]) for (b, t), k in pos.items() if (b, t + 1) in pos]).T
    b = table([(n[i], s[i], n[j], s[j])], m.unit_batter[i], W)
    b.to_csv(OUT / "B_batter_year_to_year.csv", index=False)
    print("B\n" + b.round(4).to_string(index=False))

    # C: held-out error of three versions of a batter's own count response
    models = {"none": [], "two_strikes": [STRIKES == 2], "all_12": [np.arange(12) == c for c in range(12)]}
    error = {k: np.zeros(m.nb) for k in [*models, "code"]}
    size = np.bincount(batter, minlength=m.nb)
    big = np.flatnonzero(size >= MIN_BATTER)
    shuffled = np.zeros((REPS, m.nb))
    orders = [rng.permutation(big) for _ in range(REPS)]
    for f, (beta, level, own) in enumerate(fits):
        out = m.fold == f
        pitch = m.X @ beta
        e = y - pitch - level[m.unit] - (m.X @ m.two) * own[batter]
        fix = correction(e, cell, ~out)
        r = y - pitch - fix[cell]
        sigma2 = (e - fix[cell])[~out].var()
        kt, kh = (m.unit * 12 + count)[~out], (m.unit * 12 + count)[out]
        shape = (m.nu, 12)
        nt, st = (np.bincount(kt, v, m.nu * 12).reshape(shape) for v in (None, r[~out]))
        nh, sh, qh = (np.bincount(kh, v, m.nu * 12).reshape(shape) for v in (None, r[out], r[out]**2))
        sse = lambda p: np.bincount(m.unit_batter, (qh - 2 * p * sh + nh * p**2).sum(1), m.nb)
        error["code"] += np.bincount(batter[out], ((e - fix[cell])[out])**2, m.nb)
        for k, groups in models.items():
            level_k, dev = fit_profiles(nt, st, m.unit_batter, m.unit_season, sigma2, groups)
            error[k] += sse(level_k[:, None] + dev[m.unit_batter])
        N = nt.sum(1)
        for q, order in enumerate(orders):
            new = dev.copy()
            new[big] = dev[order]
            new = new[m.unit_batter]
            shuffled[q] += sse(shrunk_level(nt, st, N, new, m.unit_season, sigma2)[:, None] + new)
    var = y.var()
    rows = [{"measure": f"r2_{k}", "estimate": 1 - v.sum() / (size.sum() * var)} for k, v in error.items()]
    for name, p, q in (("two_strikes_minus_none", "none", "two_strikes"), ("all_12_minus_two_strikes", "two_strikes", "all_12"),
                       ("all_12_minus_none", "none", "all_12")):
        gain = W @ (error[p] - error[q]) / (W @ size * var)
        rows.append({"measure": name, "estimate": gain[0], "low": np.percentile(gain[1:], 2.5), "high": np.percentile(gain[1:], 97.5)})
    total = size[big].sum() * y[np.isin(batter, big)].var()
    own_gain = (error["none"] - error["all_12"])[big].sum() / total
    gains = (error["none"][big].sum() - shuffled[:, big].sum(1)) / total
    rows += [{"measure": "own_profile_gain_300plus", "estimate": own_gain},
             {"measure": "shuffled_profile_gain_300plus", "estimate": gains.mean(), "low": gains.min(), "high": gains.max()},
             {"measure": "shuffle_p", "estimate": (1 + (gains >= own_gain).sum()) / (REPS + 1)}]
    c = pd.DataFrame(rows)
    c.to_csv(OUT / "C_batter_models.csv", index=False)
    print("C\n" + c.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
