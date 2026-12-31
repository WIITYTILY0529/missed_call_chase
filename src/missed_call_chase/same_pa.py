"""Same-plate-appearance test: exposure labels, sparse controls and the three comparisons."""

import numpy as np
import pandas as pd
from scipy import sparse

from missed_call_chase.design import COUNTS, MARGIN_BINS, SIDES, TYPES
from missed_call_chase.two_stage import FOLDS, SEED, TwoStage

WRONG_MIN_IN = 1.0
COMPARISON, OTHER_EDGE, SAME_EDGE = 0, 1, 2
CELLS = [f"{s}{i}" for s in SIDES for i in range(len(MARGIN_BINS) - 1)]
NAMES = [*COUNTS, *CELLS, *TYPES, "fouls0", "fouls1", "fouls2", "fouls3", "speed", "speed2", "same_hand"]
REFERENCES = {"0-0", "inside0", "FF", "fouls0"}


def expose(d):
    """Add exposure to earlier wrong calls. Rows must be every pitch, sorted within plate appearance.

    `status`: COMPARISON, OTHER_EDGE or SAME_EDGE (a wrong call already happened, and whether at this
    pitch's edge), or -1 if the only earlier wrong calls missed by WRONG_MIN_IN or less.
    `before_wrong`: 1 if the first wrong call comes later in the plate appearance, 0 if there is none,
    -1 for the first wrongly called pitch itself and everything after it.
    """
    pa = d["pa"].to_numpy()
    start = np.flatnonzero(np.r_[True, pa[1:] != pa[:-1]])
    row_pa = np.repeat(np.arange(len(start)), np.diff(np.r_[start, len(d)]))

    def before(flag):
        c = np.cumsum(flag) - flag
        return c - c[start][row_pa]

    called, m, side = d["called_strike"].to_numpy(bool), d["margin"].to_numpy(float), d["side_code"].to_numpy()
    wrong = called & (m > WRONG_MIN_IN)
    n = before(wrong.astype(int))
    small = before((called & (m > 0) & (m <= WRONG_MIN_IN)).astype(int))
    same = np.zeros(len(d), bool)
    for s in range(len(SIDES)):
        same |= (side == s) & (before((wrong & (side == s)).astype(int)) > 0)
    status = np.where(n > 0, np.where(same, SAME_EDGE, OTHER_EDGE), np.where(small > 0, -1, COMPARISON))
    any_wrong = np.bincount(row_pa, wrong)[row_pa] > 0
    return d.assign(status=status, before_wrong=np.where((n > 0) | wrong, -1, any_wrong.astype(int)))


def controls(d):
    """Sparse version of design.call_design with fixed columns. Returns the matrix and its names."""
    n = len(d)
    foul = (d["pitch_number"] - 1 - d["balls"] - d["strikes"]).clip(0, 3).to_numpy(int)
    distance = np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    speed = (d["release_speed"].to_numpy(float) - 90) / 10
    codes = [
        (d["balls"] * 3 + d["strikes"]).to_numpy(int),
        len(COUNTS) + d["side_code"].to_numpy(int) * (len(MARGIN_BINS) - 1) + distance,
        len(COUNTS) + len(CELLS) + d["type_code"].to_numpy(int),
        NAMES.index("fouls0") + foul,
        *(np.full(n, NAMES.index(c)) for c in ("speed", "speed2", "same_hand")),
    ]
    values = [np.ones(n)] * 4 + [speed, speed**2, d["same_hand"].to_numpy(float)]
    X = sparse.csr_matrix((np.column_stack(values).ravel(), np.column_stack(codes).ravel(),
                           np.arange(0, 7 * n + 1, 7)), (n, len(NAMES)))
    keep = [i for i, c in enumerate(NAMES) if c not in REFERENCES]
    return X[:, keep], [NAMES[i] for i in keep]


class SamePA(TwoStage):
    """TwoStage plus the same-game and same-edge comparisons. `status` as in `expose`."""

    def __init__(self, d, status, pitch=True):
        """`pitch=False` keeps count only, dropping location, type, speed, handedness and fouls."""
        status = np.asarray(status)
        X, names = controls(d)
        if not pitch:
            X, names = X[:, :len(COUNTS) - 1], names[:len(COUNTS) - 1]
        super().__init__(d, X, status > 0, names)
        game, games = pd.factorize(d["game_pk"])
        key, keys = pd.factorize((game.astype("int64") * self.nu + self.unit) * 3 + status)
        keys = np.asarray(keys)
        self.c_status, rest = keys % 3, keys // 3
        self.c_unit, self.c_game = rest % self.nu, rest // self.nu
        self.ng = len(games)
        first = np.zeros(len(keys), int)
        first[key] = np.arange(len(d))
        self.c_fold = self.fold[first]
        self.c = sparse.csr_matrix((np.ones(len(d)), (key, np.arange(len(d)))), (len(keys), len(d)))
        self.c_n = np.asarray(self.c.sum(axis=1)).ravel()
        self.c_x = (self.c @ self.X).tocsr()
        self.c_two = self.c_x @ self.two
        self.game_season = np.zeros(self.ng, int)
        self.game_season[self.c_game] = self.unit_season[self.c_unit]

    def set_swings(self, y, evaluate=None):
        """`evaluate` replaces y in the final averages only (simulation: true probabilities)."""
        super().set_swings(y)
        self.c_y = self.c @ np.asarray(y if evaluate is None else evaluate, float)
        return self

    def estimate(self, w=None):
        w = np.ones(self.nb) if w is None else w
        fits = [self.fit_fold(f, w) for f in range(FOLDS)]
        beta = np.column_stack([b for b, _, _ in fits])
        level, own = np.column_stack([a for _, a, _ in fits]), np.column_stack([u for _, _, u in fits])
        rows = np.arange(len(self.c_n))
        own = self.c_two * own[self.unit_batter[self.c_unit], self.c_fold]
        expected = (self.c_x @ beta)[rows, self.c_fold] + self.c_n * level[self.c_unit, self.c_fold] + own
        count = (self.c_x @ (beta * self.is_count[:, None]))[rows, self.c_fold] + own
        cw = w[self.unit_batter[self.c_unit]]
        n, rest = cw * self.c_n, cw * (self.c_y - expected)

        season, ns = self.unit_season[self.c_unit], len(self.seasons)
        t = np.zeros((ns, 3, 4))
        for j, v in enumerate((n, cw * self.c_y, cw * expected, cw * count)):
            t[:, :, j] = np.bincount(season * 3 + self.c_status, v, ns * 3).reshape(ns, 3)
        free = self.c_status == COMPARISON
        g = [np.bincount(self.c_game[m], v[m], self.ng) for m in (free, ~free) for v in (n, rest)]
        ok = g[0] > 0
        gap = np.where(ok, g[3] - g[2] * g[1] / np.where(ok, g[0], 1), 0)
        gap, weight = (np.bincount(self.game_season, v, ns) for v in (gap, g[2] * ok))

        def result(t, gap, weight):
            two = np.stack([t[COMPARISON], t[OTHER_EDGE] + t[SAME_EDGE]])
            r = self.summary(two)
            mean_rest = (t[:, 1] - t[:, 2]) / np.maximum(t[:, 0], 1)
            return r | {"same_game_diff": gap / weight, "same_edge_rest": mean_rest[SAME_EDGE],
                        "other_edge_rest": mean_rest[OTHER_EDGE],
                        "same_edge_diff": mean_rest[SAME_EDGE] - mean_rest[OTHER_EDGE]}

        return {"all": result(t.sum(0), gap.sum(), weight.sum()),
                **{int(s): result(t[i], gap[i], weight[i]) for i, s in enumerate(self.seasons)}}

    def bootstrap(self, reps, seed=SEED):
        rng = np.random.default_rng(seed)
        rows = []
        for i in range(reps):
            w = rng.multinomial(self.nb, np.full(self.nb, 1 / self.nb)).astype(float)
            rows += [{"rep": i, "season": s, **r} for s, r in self.estimate(w).items()]
        return pd.DataFrame(rows)


def load_all(root, seasons):
    """Every regular-season pitch with numeric codes and exposure labels."""
    parts = []
    for s in seasons:
        d = pd.read_parquet(root / f"data/interim/pitches_{s}.parquet", columns=[
            "game_pk", "at_bat_number", "pitch_number", "batter", "stand", "p_throws", "balls", "strikes",
            "pitch_type", "release_speed", "margin", "side", "x_in", "z_in", "z_rel", "called_strike", "swing",
            "eligible"])
        kind = d["pitch_type"].where(d["pitch_type"].isin(TYPES), "other")
        parts.append(pd.DataFrame({
            "game_pk": d["game_pk"].astype("int64"), "batter": d["batter"].astype("int64"), "season": s,
            "pa": d["game_pk"].astype("int64") * 1000 + d["at_bat_number"].astype("int64"),
            "pitch_number": d["pitch_number"].astype(int), "balls": d["balls"].astype(int),
            "strikes": d["strikes"].astype(int), "type_code": pd.Categorical(kind, TYPES).codes.astype(int),
            "side_code": pd.Categorical(d["side"], SIDES).codes.astype(int),
            "release_speed": d["release_speed"].astype(float), "margin": d["margin"].astype(float),
            "x_in": d["x_in"].astype(float), "z_in": d["z_in"].astype(float), "z_rel": d["z_rel"].astype(float),
            "stand": d["stand"].eq("R").astype(int), "throws": d["p_throws"].eq("R").astype(int),
            "same_hand": d["stand"].eq(d["p_throws"]).astype(int), "called_strike": d["called_strike"].astype(bool),
            "swing": d["swing"].astype(int), "eligible": d["eligible"].astype(bool),
        }))
    d = pd.concat(parts, ignore_index=True).sort_values(["pa", "pitch_number"], ignore_index=True)
    return expose(d)


def analysed(d):
    """Rows that can enter the test: out-of-zone, eligible, with a speed."""
    return d[d["margin"].gt(0) & d["eligible"] & d["release_speed"].notna()].reset_index(drop=True)
