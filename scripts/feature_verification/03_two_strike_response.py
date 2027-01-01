"""Feature 03: is the batter's own response stronger with two strikes than at other counts? Checks A to C.

Design: docs/FEATURE_VERIFICATION.md.
"""

import importlib

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED

count_batter = importlib.import_module("02_count_batter")
OUT = ROOT / "outputs/tables/feature_verification/03_two_strike_response"
REPS = 1000
I = np.arange(12)
GROUPS = {**{f"{s} strike{'s' * (s != 1)}": [I % 3 == s] for s in range(3)},
          **{f"{b} ball{'s' * (b != 1)}": [I // 3 == b] for b in range(4)},
          **{c: [I == i] for i, c in enumerate(COUNTS)},
          "0, 1 and 2 strikes": [I % 3 == s for s in range(3)], "all 12 counts": [I == i for i in range(12)]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    y = d["swing"].to_numpy(float)
    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    cell = (count * 4 + d["side_code"].to_numpy()) * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    batter, key = m.unit_batter[m.unit], m.unit * 12 + count
    error, sd = {k: np.zeros(m.nb) for k in ["none", *GROUPS]}, {k: [] for k in GROUPS}
    for f in range(FOLDS):
        out = m.fold == f
        beta, level, own = m.fit_fold(f, np.ones(m.nb))
        pitch = m.X @ beta
        e = y - pitch - level[m.unit] - (m.X @ m.two) * own[batter]
        fix = count_batter.correction(e, cell, ~out)
        r, sigma2 = y - pitch - fix[cell], (e - fix[cell])[~out].var()
        total = lambda k, v: np.bincount(key[k], v, m.nu * 12).reshape(m.nu, 12)
        n, s = total(~out, None), total(~out, r[~out])
        nh, sh, qh = total(out, None), total(out, r[out]), total(out, r[out]**2)
        for k, groups in {"none": [], **GROUPS}.items():
            taus = []
            a, dev = count_batter.fit_profiles(n, s, m.unit_batter, m.unit_season, sigma2, groups, taus)
            p = a[:, None] + dev[m.unit_batter]
            error[k] += np.bincount(m.unit_batter, (qh - 2 * p * sh + nh * p**2).sum(1), m.nb)
            if groups:
                sd[k].append(taus[0])

    size, var = np.bincount(batter, minlength=m.nb), y.var()
    W = np.vstack([np.ones(m.nb), np.random.default_rng(SEED).multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    gain = {k: W @ (error["none"] - error[k]) / (W @ size * var) for k in GROUPS}
    share = np.bincount(count, minlength=12) / len(d)
    rows = []
    for k, g in GROUPS.items():
        gap = gain["2 strikes"] - gain[k]
        (lo, hi), (glo, ghi) = (np.percentile(v[1:], [2.5, 97.5]) for v in (gain[k], gap))
        rows.append({"group": k, "share_of_pitches": share[np.any(g, axis=0)].sum(), "gain": gain[k][0], "low": lo, "high": hi,
                     "two_strikes_minus_group": gap[0], "gap_low": glo, "gap_high": ghi,
                     "true_sd": np.sqrt(np.mean(sd[k])) if len(g) == 1 else np.nan})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "A_gain_by_count_group.csv", index=False)
    print("R2 none", 1 - error["none"].sum() / (size.sum() * var))
    print((t.set_index("group") * 100).round(3).to_string())


if __name__ == "__main__":
    main()
