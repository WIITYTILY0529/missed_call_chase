"""Expected swing probability learned from correct-strike pitches, and the gap after wrong ones.

Everything is kept as sums per batter-season, fold and group, so a batter bootstrap that
refits the whole model only reweights those sums.
"""

import numpy as np
import pandas as pd
from scipy import sparse

FOLDS, SEED = 5, 20261231


def shrink_variance(q, info, w, sigma2):
    """Moment estimate of the variance of true effects; q = info * estimate**2."""
    return max(((w * q).sum() - sigma2 * w[info > 0].sum()) / (w * info).sum(), 0.0)


class TwoStage:
    def __init__(self, d, X, wrong, names=None):
        """X is a DataFrame, or a sparse matrix with column `names`. `wrong` marks the group to test."""
        self.wrong = np.asarray(wrong, bool)
        self.names = list(X.columns if names is None else names)
        self.X = sparse.csr_matrix(X if names is not None else X.to_numpy(float))
        p = self.X.shape[1]
        self.is_count = np.array(["-" in n and n[0].isdigit() for n in self.names])
        self.two = np.array([c and n.endswith("-2") for n, c in zip(self.names, self.is_count)], float)

        unit = d["batter"].astype("int64") * 10000 + d["season"]
        self.unit, ids = pd.factorize(unit, sort=True)
        self.batters, self.unit_batter = np.unique(np.asarray(ids) // 10000, return_inverse=True)
        self.seasons, self.unit_season = np.unique(np.asarray(ids) % 10000, return_inverse=True)
        games = np.unique(d["game_pk"])
        fold_of = np.random.default_rng(SEED).permutation(len(games)) % FOLDS
        self.fold = fold_of[np.searchsorted(games, d["game_pk"])]
        self.nu, self.nb = len(ids), len(self.batters)

        cell = (self.unit * FOLDS + self.fold) * 2 + self.wrong
        self.cells = sparse.csr_matrix((np.ones(len(d)), (cell, np.arange(len(d)))), (self.nu * FOLDS * 2, len(d)))
        shape = (self.nu, FOLDS, 2)
        self.n = np.asarray(self.cells.sum(axis=1)).reshape(shape)
        self.sx = (self.cells @ self.X).toarray().reshape(*shape, p)

        # Within-unit X'X per batter for each training set (correct pitches outside the fold)
        raw = np.zeros((self.nb, FOLDS, p, p))
        key = self.unit_batter[self.unit] * FOLDS + self.fold
        rows = np.flatnonzero(~self.wrong)
        rows = rows[np.argsort(key[rows], kind="stable")]
        ks, starts = np.unique(key[rows], return_index=True)
        ordered = self.X[rows]
        for k, i, j in zip(ks, starts, np.r_[starts[1:], len(rows)]):
            part = ordered[i:j]
            raw[k // FOLDS, k % FOLDS] = (part.T @ part).toarray()
        self.tn = self.n[:, :, 0].sum(1)[:, None] - self.n[:, :, 0]
        self.tx = self.sx[:, :, 0].sum(1)[:, None] - self.sx[:, :, 0]
        self.xtx = raw.sum(1)[:, None] - raw
        first = np.flatnonzero(np.r_[True, np.diff(self.unit_batter) > 0])
        for b, units in enumerate(np.split(np.arange(self.nu), first[1:])):
            m = self.tx[units] / np.sqrt(np.maximum(self.tn[units], 1))[:, :, None]
            self.xtx[b] -= np.einsum("ufi,ufj->fij", m, m)
        self.xtx = self.xtx.transpose(1, 0, 2, 3).reshape(FOLDS, self.nb, p * p)

    def set_swings(self, y):
        y = np.asarray(y, float)
        shape = (self.nu, FOLDS, 2)
        self.sy = (self.cells @ y).reshape(shape)
        xy = (self.cells @ (sparse.diags(y) @ self.X)).toarray().reshape(*shape, -1)[:, :, 0]
        txy, self.ty = xy.sum(1)[:, None] - xy, self.sy[:, :, 0].sum(1)[:, None] - self.sy[:, :, 0]
        n = np.maximum(self.tn, 1)
        to_batter = sparse.csr_matrix((np.ones(self.nu), (self.unit_batter, np.arange(self.nu))), (self.nb, self.nu))
        within = txy - self.tx * (self.ty / n)[:, :, None]
        self.xty = np.stack([to_batter @ within[:, f] for f in range(FOLDS)])
        self.yy = np.stack([to_batter @ (self.ty - self.ty**2 / n)[:, f] for f in range(FOLDS)])
        return self

    def fit_fold(self, f, w):
        """Coefficients, batter-season levels and batter two-strike effects without fold f."""
        p = self.X.shape[1]
        xtx = (w @ self.xtx[f]).reshape(p, p)
        beta = np.linalg.solve(xtx + 1e-6 * np.eye(p), w @ self.xty[f])
        wu, n = w[self.unit_batter], self.tn[:, f]
        rss = w @ self.yy[f] - beta @ (w @ self.xty[f])
        sigma2 = rss / ((wu * n).sum() - (wu * (n > 0)).sum() - p)

        by_batter = self.xtx[f].reshape(self.nb, p, p) @ self.two
        info = np.maximum(by_batter @ self.two, 0)
        info[info < 1e-9] = 0
        score = self.xty[f] @ self.two - by_batter @ beta
        raw = np.divide(score, info, out=np.zeros(self.nb), where=info > 0)
        tau_u = shrink_variance(info * raw**2, info, w, sigma2)
        u = raw * tau_u * info / (tau_u * info + sigma2)

        total = self.ty[:, f] - self.tx[:, f] @ beta - (self.tx[:, f] @ self.two) * u[self.unit_batter]
        ns = np.bincount(self.unit_season, wu * n)
        mean = (np.bincount(self.unit_season, wu * total) / ns)[self.unit_season]
        dev = np.divide(total, n, out=mean.copy(), where=n > 0) - mean
        tau_a = shrink_variance(n * dev**2, n, wu, sigma2)
        a = mean + dev * tau_a * n / (tau_a * n + sigma2)
        return beta, a, u

    def estimate(self, w=None):
        """Overall and by-season results for batter weights w (all 1 by default)."""
        w = np.ones(self.nb) if w is None else w
        wu = w[self.unit_batter]
        out = np.zeros((len(self.seasons), 2, 4))  # pitches, swings, expected, count effect
        for f in range(FOLDS):
            beta, a, u = self.fit_fold(f, w)
            for g in range(2):
                x, n = self.sx[:, f, g], self.n[:, f, g]
                own = (x @ self.two) * u[self.unit_batter]
                parts = (n, self.sy[:, f, g], x @ beta + n * a + own, x[:, self.is_count] @ beta[self.is_count] + own)
                for j, v in enumerate(parts):
                    out[:, g, j] += np.bincount(self.unit_season, wu * v)
        return {"all": self.summary(out.sum(0)), **{int(s): self.summary(o) for s, o in zip(self.seasons, out)}}

    @staticmethod
    def summary(t):
        n, y, e, c = t.T
        full = (y - e) / n + e.sum() / n.sum()
        count = (y - c) / n + c.sum() / n.sum()
        r = {}
        for name, v in (("observed", y / n), ("count_adjusted", count), ("fully_adjusted", full)):
            r |= {f"{name}_correct": v[0], f"{name}_wrong": v[1], f"{name}_diff": v[1] - v[0]}
        return r

    def expected(self):
        """Held-out expected swing probability for every pitch."""
        e = np.empty(self.X.shape[0])
        for f in range(FOLDS):
            beta, a, u = self.fit_fold(f, np.ones(self.nb))
            m = self.fold == f
            e[m] = self.X[m] @ beta + a[self.unit[m]] + (self.X[m] @ self.two) * u[self.unit_batter[self.unit[m]]]
        return e

    def bootstrap(self, reps):
        rng = np.random.default_rng(SEED)
        rows = []
        for i in range(reps):
            w = rng.multinomial(self.nb, np.full(self.nb, 1 / self.nb)).astype(float)
            rows += [{"rep": i, "season": s, **r} for s, r in self.estimate(w).items()]
        return pd.DataFrame(rows)
