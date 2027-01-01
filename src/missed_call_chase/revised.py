"""Revised model of expected swings (docs/PLAN.md, amendment 6).

`expected_swing` is the full model. `CountModel` is the batter's own average corrected for count, kept as
sums so that a batter bootstrap can refit it.
"""

import numpy as np
import pandas as pd
from scipy import sparse

from missed_call_chase.design import MARGIN_BINS, TYPES
from missed_call_chase.distance import ALONG, PRIOR_PITCHES, along_edge
from missed_call_chase.same_pa import COMPARISON
from missed_call_chase.two_stage import FOLDS, SEED, shrink_variance

CHANGES = ("count by season", "own 0/1/2 strikes", "own edges", "pitch group by location", "no speed, hand, fouls")
GROUP = {"FF": 0, "SI": 0, "FC": 0, "SL": 1, "ST": 1, "SV": 1, "CU": 1, "KC": 1, "CH": 2, "FS": 2, "KN": 3, "other": 3}
ROUNDS = 6
_strikes, _edges = (v.ravel() for v in np.meshgrid(range(3), range(4), indexing="ij"))
STRIKES, EDGES = np.array([_strikes == k for k in range(3)], float), np.array([_edges == k for k in range(4)], float)


def units_and_folds(d):
    """Batter-seasons (sorted by batter), their batter and season, and the fold of each pitch's game."""
    unit, ids = pd.factorize(d["batter"].astype("int64") * 10000 + d["season"], sort=True)
    batters, unit_batter = np.unique(np.asarray(ids) // 10000, return_inverse=True)
    seasons, unit_season = np.unique(np.asarray(ids) % 10000, return_inverse=True)
    games = np.unique(d["game_pk"])
    fold = (np.random.default_rng(SEED).permutation(len(games)) % FOLDS)[np.searchsorted(games, d["game_pk"])]
    return unit, batters, unit_batter, seasons, unit_season, fold


def batter_effects(n, s, unit_batter, unit_season, sigma2, M, w, rounds=30):
    """Shrunk batter-season levels and batter responses, from pitches n and residual swings s per unit and category.

    Each row of M marks the categories one response applies to; responses add up. w: batter weights.
    """
    first = np.flatnonzero(np.r_[True, np.diff(unit_batter) > 0])
    by = lambda v: np.add.reduceat(v, first, axis=0)
    wu, N, total = w[unit_batter], n.sum(1), s.sum(1)
    nm, sm = n @ M.T, by(s @ M.T)
    size = by(nm)
    cross = np.einsum("bc,gc,hc->bgh", by(n), M, M)
    weight = np.bincount(unit_season, wu * N)
    u = np.zeros((len(size), len(M)))

    def level():
        left = total - (nm * u[unit_batter]).sum(1)
        mean = (np.bincount(unit_season, wu * left) / weight)[unit_season]
        dev = np.divide(left, N, out=mean.copy(), where=N > 0) - mean
        tau = shrink_variance(N * dev**2, N, wu, sigma2)
        return mean + dev * tau * N / (tau * N + sigma2)

    for _ in range(rounds):
        before, rest = u.copy(), sm - by(nm * level()[:, None])
        for g in range(len(M)):
            own = rest[:, g] - (cross[:, g] * u).sum(1) + cross[:, g, g] * u[:, g]
            raw = np.divide(own, size[:, g], out=np.zeros(len(u)), where=size[:, g] > 0)
            tau = shrink_variance(size[:, g] * raw**2, size[:, g], w, sigma2)
            u[:, g] = raw * tau * size[:, g] / (tau * size[:, g] + sigma2)
        if np.abs(u - before).max() < 1e-6:
            break
    return level(), u


def league_columns(d, changes):
    """Sparse league inputs: count (by season), 36 location groups, pitch types or groups, and the removed inputs."""
    count, season = (d["balls"] * 3 + d["strikes"]).to_numpy(int), d["season"].to_numpy(int) - int(d["season"].min())
    loc = d["side_code"].to_numpy(int) * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    group = np.array([GROUP[t] for t in TYPES])[d["type_code"]]
    parts = [(season * 12 + count if CHANGES[0] in changes else count, 12), (loc, 36)]
    parts.append((group, 4) if CHANGES[3] in changes else (d["type_code"].to_numpy(int), len(TYPES)))
    one, blocks = np.ones(len(d)), []
    if CHANGES[4] not in changes:
        parts.append(((d["pitch_number"] - 1 - d["balls"] - d["strikes"]).clip(0, 3).to_numpy(int), 4))
        speed = (d["release_speed"].to_numpy(float) - 90) / 10
        blocks.append(sparse.csr_matrix(np.column_stack([speed, speed**2, d["same_hand"].to_numpy(float)])))
    for code, size in parts:  # the first category of each set (0-0 of each season for count) is the reference
        m = sparse.csr_matrix((one, (np.arange(len(d)), code)), (len(d), code.max() + 1))
        blocks.append(m[:, np.arange(m.shape[1]) % size > 0])
    return sparse.hstack(blocks, format="csr"), count, loc, group


def fit_predict(d, changes=CHANGES, parts=False):
    """Expected swing of every pitch in d, from comparison pitches in other games. `parts` adds full-sample effects."""
    unit, batters, unit_batter, seasons, unit_season, fold = units_and_folds(d)
    X, count, loc, group = league_columns(d, changes)
    region = (count * 36 + loc) * ALONG + along_edge(d)
    by_group = group * 36 + loc
    category = (count % 3) * 4 + d["side_code"].to_numpy(int)
    M = STRIKES if CHANGES[1] in changes else STRIKES[2:]
    if CHANGES[2] in changes:
        M = np.vstack([M, EDGES])
    y, free, nu, p = d["swing"].to_numpy(float), d["status"].eq(COMPARISON).to_numpy(), len(unit_batter), X.shape[1]
    ones, out, full = np.ones(len(batters)), np.empty(len(d)), {}
    regions = 12 * 36 * ALONG

    def mean(cell, v, size):
        return np.bincount(cell, v, size) / (np.bincount(cell, minlength=size) + PRIOR_PITCHES)

    for f in [*range(FOLDS), *([None] if parts else [])]:
        k = np.flatnonzero(free & (fold != f)) if f is not None else np.flatnonzero(free)
        x, t, uk = X[k], y[k], unit[k]
        N = np.maximum(np.bincount(uk, minlength=nu), 1)
        to_unit = sparse.csr_matrix((1 / np.sqrt(N[uk]), (uk, np.arange(len(k)))), (nu, len(k)))
        sx, sy = (to_unit @ x).toarray(), to_unit @ t
        xtx = (x.T @ x).toarray() - sx.T @ sx
        beta = np.linalg.solve(xtx + 1e-6 * np.eye(p), x.T @ t - sx.T @ sy)
        r = t - x @ beta
        sigma2 = ((r**2).sum() - ((to_unit @ r)**2).sum()) / (len(k) - len(np.unique(uk)) - p)
        cell, rk, gk = uk * 12 + category[k], region[k], by_group[k]
        n = np.bincount(cell, minlength=nu * 12).reshape(nu, 12).astype(float)
        c1, c2 = np.zeros(regions), np.zeros(4 * 36)
        for _ in range(ROUNDS):
            left = r - c1[rk] - c2[gk]
            a, u = batter_effects(n, np.bincount(cell, left, nu * 12).reshape(nu, 12), unit_batter, unit_season, sigma2, M, ones)
            left = r - (a[:, None] + (u @ M)[unit_batter]).ravel()[cell]
            c1 = mean(rk, left - c2[gk], regions)
            if CHANGES[3] in changes:
                c2 = mean(gk, left - c1[rk], 4 * 36)
        j = np.flatnonzero(fold == f) if f is not None else np.arange(len(d))
        league = X[j] @ beta + c1[region[j]] + c2[by_group[j]]
        own = a[:, None] + (u @ M)[unit_batter]
        if f is None:
            full = {"league": league, "own": own, "units": batters[unit_batter] * 10000 + seasons[unit_season]}
        else:
            out[j] = league + own.ravel()[unit[j] * 12 + category[j]]
    return (out, full) if parts else out


def expected_swing(d):
    """Expected swing of the revised model for out-of-zone pitches."""
    return fit_predict(d)


class CountModel:
    """Batter-season level + count effect of the season + own responses at 0, 1 and 2 strikes; no pitch inputs."""

    def __init__(self, d, status):
        """`status`: 0 for comparison pitches, above 0 for the group to test."""
        self.unit, self.batters, self.ub, self.seasons, self.us, self.fold = units_and_folds(d)
        self.nu, self.nb, self.ns = len(self.ub), len(self.batters), len(self.seasons)
        count, hit = (d["balls"] * 3 + d["strikes"]).to_numpy(int), np.asarray(status) > 0
        self.key, self.free = (self.fold * self.nu + self.unit) * 12 + count, ~hit
        n = np.bincount(self.key[self.free], minlength=FOLDS * self.nu * 12).reshape(FOLDS, self.nu, 12).astype(float)
        self.train = n.sum(0) - n
        game, games = pd.factorize(d["game_pk"])
        self.ng = len(games)
        self.cell, keys = pd.factorize(((game.astype("int64") * self.nu + self.unit) * 2 + hit) * 12 + count)
        keys = np.asarray(keys)
        self.c_hit, rest = keys // 12 % 2, keys // 24
        self.c_unit, self.c_game = rest % self.nu, rest // self.nu
        first = np.zeros(len(keys), int)
        first[self.cell] = np.arange(len(d))
        self.c_key, self.c_n = self.key[first], np.bincount(self.cell).astype(float)
        self.c_season = self.us[self.c_unit]
        self.game_season = np.zeros(self.ng, int)
        self.game_season[self.c_game] = self.c_season
        self.in_season = [np.flatnonzero(self.us == s) for s in range(self.ns)]

    def set_swings(self, y, evaluate=None):
        """`evaluate` replaces y in the final averages only (simulation: true probabilities)."""
        y = np.asarray(y, float)
        s = np.bincount(self.key[self.free], y[self.free], FOLDS * self.nu * 12).reshape(FOLDS, self.nu, 12)
        self.swings = s.sum(0) - s
        self.c_y = np.bincount(self.cell, y if evaluate is None else np.asarray(evaluate, float))
        return self

    def predictions(self, w):
        """Expected swing by fold, batter-season and count."""
        out, wu = np.empty((FOLDS, self.nu, 12)), w[self.ub]
        for f in range(FOLDS):
            n, s, c, explained = self.train[f], self.swings[f], np.zeros((self.ns, 12)), 0
            N, S = n.sum(1), s.sum(1)
            safe = np.maximum(N, 1)
            for t, k in enumerate(self.in_season):
                wk = wu[k]
                xtx = np.diag(wk @ n[k]) - (n[k] * (wk / safe[k])[:, None]).T @ n[k]
                xty = wk @ s[k] - (wk * S[k] / safe[k]) @ n[k]
                c[t, 1:] = np.linalg.solve(xtx[1:, 1:] + 1e-6 * np.eye(11), xty[1:])
                explained += c[t] @ xty
            sigma2 = (wu @ (S - S**2 / safe) - explained) / (wu @ N - wu @ (N > 0) - 11 * self.ns)
            count = c[self.us]
            strikes = lambda v: v.reshape(self.nu, 4, 3).sum(1)
            a, u = batter_effects(strikes(n), strikes(s - n * count), self.ub, self.us, sigma2, np.eye(3), w)
            out[f] = count + a[:, None] + np.tile(u[self.ub], 4)
        return out

    def estimate(self, w=None):
        """Differences from the batter's own count-corrected average, overall and by season."""
        w = np.ones(self.nb) if w is None else w
        cw = w[self.ub[self.c_unit]]
        n, y = cw * self.c_n, cw * self.c_y
        rest = y - n * self.predictions(w).ravel()[self.c_key]
        key = self.c_season * 2 + self.c_hit
        t = np.stack([np.bincount(key, v, self.ns * 2).reshape(self.ns, 2) for v in (n, y, rest)], axis=2)
        hit = self.c_hit == 1
        g = [np.bincount(self.c_game[m], v[m], self.ng) for m in (~hit, hit) for v in (n, rest)]
        ok = g[0] > 0
        gap = np.where(ok, g[3] - g[2] * g[1] / np.where(ok, g[0], 1), 0)
        gap, size = (np.bincount(self.game_season, v, self.ns) for v in (gap, g[2] * ok))

        def result(t, gap, size):
            m = t[:, 1:] / np.maximum(t[:, :1], 1e-9)
            return {"observed_comparison": m[0, 0], "observed_wrong": m[1, 0], "observed_diff": m[1, 0] - m[0, 0],
                    "own_average_diff": m[1, 1] - m[0, 1], "same_game_diff": gap / size if size > 0 else np.nan}

        return {"all": result(t.sum(0), gap.sum(), size.sum()),
                **{int(s): result(t[i], gap[i], size[i]) for i, s in enumerate(self.seasons)}}

    def expected(self):
        """Expected swing of every pitch."""
        return self.predictions(np.ones(self.nb)).ravel()[self.key]
