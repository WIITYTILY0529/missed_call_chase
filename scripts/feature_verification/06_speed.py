"""Feature 06, speed: the effect of 1 mph with more and more held equal, down to the same pitcher's same pitch.

Design: docs/FEATURE_VERIFICATION.md. `--simulate` checks the method on swings with a known effect.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS, SIDES, TYPES
from missed_call_chase.distance import ALONG, along_edge
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import SEED
from pitch_groups import GROUP, NAMES

OUT = ROOT / "outputs/tables/feature_verification/06_speed"
MIN_PITCHES, MAX_GAP = 30, 6
BINS = [-2.5, -1.5, -0.5, 0.5, 1.5, 2.5]
STEPS = ["raw", "pitch type", "model", "same pitcher"]


def codes(*columns):
    """One code per combination that occurs."""
    k = columns[0].astype("int64")
    for c in columns[1:]:
        k = k * (int(c.max()) + 1) + c
    return pd.factorize(k)[0]


class Absorb:
    """Remove any number of categorical controls from columns (least squares, conjugate gradient)."""

    def __init__(self, controls):
        n, size = len(controls[0]), [c.max() + 1 for c in controls]
        columns = np.column_stack([c + o for c, o in zip(controls, np.r_[0, np.cumsum(size)[:-1]])]).ravel()
        self.D = sp.csr_matrix((np.ones(len(columns)), columns, np.arange(n + 1) * len(controls)), shape=(n, sum(size)))
        self.Dt = self.D.T.tocsr()
        self.A = (self.Dt @ self.D).tocsr()
        self.scale = 1 / self.A.diagonal()[:, None]

    def __call__(self, Y, tol=1e-7, most=3000):
        b = self.Dt @ Y
        x, r = np.zeros_like(b), b.copy()
        z = self.scale * r
        p, rz, goal = z.copy(), (r * z).sum(0), tol * np.sqrt((b * self.scale * b).sum(0)) + 1e-12
        for i in range(most):
            Ap = self.A @ p
            a = rz / np.maximum((p * Ap).sum(0), 1e-300)
            x += a * p; r -= a * Ap
            z = self.scale * r
            new = (r * z).sum(0)
            if (np.sqrt(new) <= goal).all():
                break
            p, rz = z + new / np.maximum(rz, 1e-300) * p, new
        else:
            raise RuntimeError("no convergence")
        return Y - self.D @ x


def slopes(y, X, clusters):
    """Least squares of residuals, with standard errors clustered two ways."""
    inv = np.linalg.inv(X.T @ X)
    b = inv @ (X.T @ y)
    e, V = y - X @ b, 0
    for c, sign in clusters:
        s = np.column_stack([np.bincount(c, X[:, j] * e) for j in range(X.shape[1])])
        V = V + sign * len(s) / (len(s) - 1) * s.T @ s
    return b, np.sqrt(np.diag(inv @ V @ inv))


def with_pitcher(pitches):
    """Comparison pitches of the three groups, with pitcher and two-strike fouls."""
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    m = SamePA(d, np.zeros(len(d), int))
    d["fouls"] = (m.X[:, [m.names.index(f"fouls{i}") for i in range(4) if f"fouls{i}" in m.names]] @
                  np.array([i + 1 for i in range(4) if f"fouls{i}" in m.names])).astype(int)
    who = pd.concat([pd.read_parquet(f, columns=["game_pk", "at_bat_number", "pitch_number", "pitcher"])
                     for s in SEASONS for f in sorted(Path(pitches).glob(f"{s}/*/*.parquet"))]).drop_duplicates()
    who = pd.DataFrame({"pa": who["game_pk"].astype("int64") * 1000 + who["at_bat_number"].astype("int64"),
                        "pitch_number": who["pitch_number"].astype(int), "pitcher": who["pitcher"].astype("int64")})
    n = len(d)
    d = d.merge(who, on=["pa", "pitch_number"], validate="one_to_one")
    assert len(d) == n
    d["group"] = np.array([GROUP[t] for t in TYPES])[d["type_code"]]
    return d[d["group"].lt(3)].reset_index(drop=True)


def load(pitches):
    d = with_pitcher(pitches)
    n = len(d)
    for _ in range(2):  # averages again after far-off speeds are gone
        g = d.groupby(["pitcher", "season", "type_code"])["release_speed"]
        d = d[g.transform("size").ge(MIN_PITCHES) & (d["release_speed"] - g.transform("mean")).abs().le(MAX_GAP)]
    print(f"pitches in the three groups {n:,}, used {len(d):,}")
    return d.reset_index(drop=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser()
    parser.add_argument("--pitches", required=True, help="Statcast archive root")
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    simulate = args.simulate
    d = load(args.pitches)
    a = {c: d[c].to_numpy() for c in d}
    group, side, speed = a["group"], a["side_code"], a["release_speed"] - 90
    own = codes(a["pitcher"], a["season"] - 2015, a["type_code"])
    average = (np.bincount(own, speed) / np.bincount(own))[own]
    gap = speed - average
    y = a["swing"].astype(float)
    if simulate:
        p = 0.3 + 0.003 * speed + 0.01 * (average - average.mean()) + 0.05 * (a["strikes"] - 1)
        y = (np.random.default_rng(SEED).random(len(d)) < np.clip(p, 0, 1)).astype(float)
    count, batter = a["balls"] * 3 + a["strikes"], codes(a["batter"])
    loc = side * 9 + np.digitize(a["margin"], MARGIN_BINS[1:-1], right=True)
    model = [codes(batter, a["season"] - 2015), codes(batter, side), codes(batter, a["strikes"]), codes(count, a["season"] - 2015),
             codes(count, loc, along_edge(d)), codes(group, loc), a["same_hand"], codes(a["fouls"])]
    controls = {"raw": None, "pitch type": [codes(a["type_code"])], "model": [codes(a["type_code"]), *model], "same pitcher": [own, *model]}
    pitcher = codes(a["pitcher"])
    clusters = [(pitcher, 1), (batter, 1), (codes(pitcher, batter), -1)]
    by_group = np.column_stack([speed * (group == g) for g in range(3)])
    rows, last = [], "same pitcher"

    def add(step, names, b, se):
        rows.extend({"step": step, "pitches": n, "set": k, "points_per_mph": v * 100, "low": (v - 1.96 * s) * 100, "high": (v + 1.96 * s) * 100}
                    for (k, n), v, s in zip(names, b, se))

    size = np.bincount(group, minlength=3)
    names = [(NAMES[g], size[g]) for g in range(3)]
    for step in STEPS:
        extra = []
        if step == last and not simulate:
            k, which = np.digitize(gap, BINS), group * 4 + side
            extra = [speed * (which == c) for c in range(12)] + [((group == g) & (k == q)).astype(float) for g in range(3) for q in range(7) if q != 3]
        Y = np.column_stack([y, by_group, *extra])
        if step == "raw":
            r0 = Y - Y.mean(0)
            r = Absorb([group])(Y)
        else:
            r0 = r = Absorb(controls[step])(Y)
        add(step, [("all", len(d))], *slopes(r0[:, 0], r0[:, 1:4].sum(1, keepdims=True), clusters))
        add(step, names, *slopes(r[:, 0], r[:, 1:4], clusters))
    t = pd.DataFrame(rows)
    print(t.pivot(index="set", columns="step", values="points_per_mph")[STEPS].round(3).to_string())
    if simulate:
        return
    t.to_csv(OUT / "speed_effect_by_step.csv", index=False)
    print(t.round(3).to_string(index=False))
    rows = []
    edges = np.bincount(which, minlength=12)
    add(last, [(f"{NAMES[c // 4]}, {SIDES[c % 4]}", edges[c]) for c in range(12)], *slopes(r[:, 0], r[:, 4:16], clusters))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "speed_effect_by_edge.csv", index=False)
    print(t.round(3).to_string(index=False))
    b, se = slopes(r[:, 0], r[:, 16:], clusters)
    t = pd.DataFrame([{"group": NAMES[g], "bin": q, "mean_gap_mph": gap[(group == g) & (k == q)].mean(), "pitches": ((group == g) & (k == q)).sum(),
                       "points": 0.0 if q == 3 else b[g * 6 + q - (q > 3)] * 100, "se": 0.0 if q == 3 else se[g * 6 + q - (q > 3)] * 100}
                      for g in range(3) for q in range(7)])
    t.to_csv(OUT / "speed_effect_by_bin.csv", index=False)
    print(t.round(2).to_string(index=False))
    s = pd.DataFrame({"group": np.array(NAMES)[group], "total": speed, "within": gap}).groupby("group").std()
    s.to_csv(OUT / "speed_spread.csv")
    print(s.round(2).to_string())


if __name__ == "__main__":
    main()
