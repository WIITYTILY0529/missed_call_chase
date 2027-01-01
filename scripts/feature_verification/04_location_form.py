"""Feature 04, location: are 36 groups fine enough? Check C.

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.distance import ALONG, PRIOR_PITCHES, along_edge
from missed_call_chase.labels import BALL_RADIUS_IN, HALF_PLATE_IN
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED

OUT = ROOT / "outputs/tables/feature_verification/04_location"
REPS = 1000


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    y, side, margin = d["swing"].to_numpy(float), d["side_code"].to_numpy(), d["margin"].to_numpy()
    x, z, rel = (d[c].to_numpy() for c in ("x_in", "z_in", "z_rel"))
    band = np.digitize(margin, MARGIN_BINS[1:-1], right=True)
    loc, count = side * 9 + band, (d["balls"] * 3 + d["strikes"]).to_numpy()
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)

    # Zone height of each batter-season, recovered from height in inches against height as a share of the zone
    g = pd.DataFrame({"u": m.unit, "z": z, "rel": rel}).sort_values("rel").groupby("u")
    first, last = g.first(), g.last()
    height = ((last["z"] - first["z"]) / (last["rel"] - first["rel"])).to_numpy()[m.unit]
    above, below = (rel - 1) * height, rel * height  # inches from the top and the bottom of the zone
    high, low = above - BALL_RADIUS_IN, -below - BALL_RADIUS_IN
    wide = np.abs(x) - HALF_PLATE_IN - BALL_RADIUS_IN
    assert np.allclose(np.select([side == 2, side == 3], [high, low], wide), margin, atol=1e-3)
    other = np.where(side < 2, np.maximum(high, low), wide)  # how far outside on the second side
    positive = np.where(side < 2, high > low, x > 0)
    corner = np.where(other <= 0, 0, np.where(other <= 3, 1, 2) + 2 * positive)
    thirds = np.zeros(len(d), int)
    for c in range(36):
        k = loc == c
        thirds[k] = np.digitize(margin[k], np.quantile(margin[k], [1 / 3, 2 / 3]))
    v = np.where(above > 0, 11 + above, np.where(below < 0, -11 + below, (rel - 0.5) * 22))  # zone drawn 22 inches tall
    grid = lambda a: np.clip(np.floor(a / 2).astype(int) + 20, 0, 39)
    cells = {"exact distance": loc * 3 + thirds, "position along the edge": loc * ALONG + along_edge(d),
             "corners": loc * 5 + corner, "2-inch squares": grid(x) * 40 + grid(v)}
    start = count * 36 + loc
    print("corner shares", (np.bincount(corner) / len(d)).round(3))

    batter = m.unit_batter[m.unit]
    error = {k: np.zeros(m.nb) for k in ["now", *cells, "experiment 5's correction"]}

    def correct(e, cell, use):
        size = cell.max() + 1
        return (np.bincount(cell[use], e[use], size) / (np.bincount(cell[use], minlength=size) + PRIOR_PITCHES))[cell]

    for f in range(FOLDS):
        beta, level, own = m.fit_fold(f, np.ones(m.nb))
        e, out = y - m.X @ beta - level[m.unit] - (m.X @ m.two) * own[batter], m.fold == f
        add = lambda k, r: error.__setitem__(k, error[k] + np.bincount(batter[out], r[out]**2, m.nb))
        add("experiment 5's correction", e - correct(e, start * ALONG + along_edge(d).astype(int), ~out))
        e = e - correct(e, start, ~out)
        add("now", e)
        for k, c in cells.items():
            add(k, e - correct(e, c, ~out))
    size, var = np.bincount(batter, minlength=m.nb), y.var()
    W = np.vstack([np.ones(m.nb), np.random.default_rng(SEED).multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    rows = []
    for k, v in error.items():
        gain = W @ (error["now"] - v) / (W @ size * var)
        rows.append({"form": k, "r2": 1 - v.sum() / (size.sum() * var), "gain": gain[0],
                     "low": np.percentile(gain[1:], 2.5), "high": np.percentile(gain[1:], 97.5)})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "C_form.csv", index=False)
    print((t.set_index("form") * 100).round(3).to_string())


if __name__ == "__main__":
    main()
