"""Feature 05, pitch type: three groups or 12 types, and does the effect differ by location or count? Check C.

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.distance import PRIOR_PITCHES
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED
from pitch_groups import NAMES, group_types

OUT = ROOT / "outputs/tables/feature_verification/05_pitch_type"
REPS = 1000


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d12 = analysed(load_all(ROOT, SEASONS))
    d12 = d12[d12["status"].eq(COMPARISON)].reset_index(drop=True)
    group, d = group_types(d12)
    y, side, count = d["swing"].to_numpy(float), d["side_code"].to_numpy(), (d["balls"] * 3 + d["strikes"]).to_numpy()
    loc = side * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    start = count * 36 + loc
    cells = {"group by edge": group * 4 + side, "group by location (36)": group * 36 + loc, "group by strikes": group * 3 + count % 3,
             "group by count": group * 12 + count, "group by count and edge": (group * 12 + count) * 4 + side}

    def correct(e, cell, use):
        size = cell.max() + 1
        return (np.bincount(cell[use], e[use], size) / (np.bincount(cell[use], minlength=size) + PRIOR_PITCHES))[cell]

    error, kept = {}, np.zeros(len(d))
    for name, data in (("three groups", d), ("12 types", d12)):
        m = SamePA(data, np.zeros(len(d), int)).set_swings(y)
        batter = m.unit_batter[m.unit]
        for f in range(FOLDS):
            beta, level, own = m.fit_fold(f, np.ones(m.nb))
            e, out = y - m.X @ beta - level[m.unit] - (m.X @ m.two) * own[batter], m.fold == f
            e = e - correct(e, start, ~out)
            versions = {name: e}
            if name == "three groups":
                kept[out] = e[out]
                versions |= {k: e - correct(e, c, ~out) for k, c in cells.items()}
            for k, v in versions.items():
                error[k] = error.get(k, 0) + np.bincount(batter[out], v[out]**2, m.nb)
    size, var = np.bincount(batter, minlength=m.nb), y.var()
    W = np.vstack([np.ones(m.nb), np.random.default_rng(SEED).multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    rows = []
    for k, v in error.items():
        gain = W @ (error["three groups"] - v) / (W @ size * var)
        rows.append({"form": k, "r2": 1 - v.sum() / (size.sum() * var), "gain": gain[0], "low": np.percentile(gain[1:], 2.5), "high": np.percentile(gain[1:], 97.5)})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "C_form.csv", index=False)
    print((t.set_index("form") * 100).round(3).to_string())
    miss = pd.DataFrame({"group": np.array(NAMES)[group], "edge": np.array(["inside", "away", "high", "low"])[side], "strikes": count % 3, "miss": kept})
    for k in ("edge", "strikes"):
        v = miss.pivot_table(index="group", columns=k, values="miss") * 100
        v.to_csv(OUT / f"C_miss_by_{k}.csv"); print(v.round(1).to_string())


if __name__ == "__main__":
    main()
