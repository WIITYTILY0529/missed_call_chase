"""Feature 02, count: is the league's swing rate by count reliable from season to season? Check D.

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from missed_call_chase.design import COUNTS, ROOT, SEASONS
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED

OUT = ROOT / "outputs/tables/feature_verification/02_count"
REPS = 300


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    share, rate, var = np.bincount(count) / len(d), d["swing"].mean(), d["swing"].var()

    effect, se, n = np.zeros((len(SEASONS), 12)), np.zeros((len(SEASONS), 12)), np.zeros((len(SEASONS), 12))
    for i, s in enumerate(SEASONS):
        k = d["season"].eq(s).to_numpy()
        m = SamePA(d[k].reset_index(drop=True), np.zeros(k.sum(), int)).set_swings(d.loc[k, "swing"])
        xtx, xty = (sum(a[f] for f in range(FOLDS)) / (FOLDS - 1) for a in (m.xtx, m.xty))
        p = len(m.names)

        def counts(w):
            b = np.linalg.solve((w @ xtx).reshape(p, p) + 1e-6 * np.eye(p), w @ xty)
            b = np.r_[0, b[:11]]  # 0-0 is the reference
            return b - share @ b  # against the average pitch, with the same mix of counts in every season

        assert m.names[:11] == COUNTS[1:]
        effect[i] = counts(np.ones(m.nb))
        se[i] = np.std([counts(rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb)).astype(float)) for _ in range(REPS)], axis=0, ddof=1)
        n[i] = np.bincount(count[k], minlength=12)

    long = pd.DataFrame([{"season": s, "count": c, "pitches": n[i, j], "adjusted_rate": rate + effect[i, j], "se": se[i, j]}
                         for i, s in enumerate(SEASONS) for j, c in enumerate(COUNTS)])
    long.to_csv(OUT / "D_league_by_season.csv", index=False)

    w = 1 / se**2
    mean = (w * effect).sum(0) / w.sum(0)
    q = (w * (effect - mean)**2).sum(0)
    df = len(SEASONS) - 1
    between = np.sqrt(np.maximum((q - df) / (w.sum(0) - (w**2).sum(0) / w.sum(0)), 0))
    step = np.diff(effect, axis=0)
    t = pd.DataFrame({"count": COUNTS, "adjusted_rate": rate + mean, "lowest": rate + effect.min(0), "highest": rate + effect.max(0),
                      "mean_abs_change": np.abs(step).mean(0), "largest_change": np.abs(step).max(0), "typical_se": np.sqrt((se**2).mean(0)),
                      "true_sd_between_seasons": between, "q": q, "p": chi2.sf(q, df)})
    o = t["p"].sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(o * np.arange(12, 0, -1)), 1).reindex(t.index)
    t.to_csv(OUT / "D_league_by_count.csv", index=False)
    print(t.to_string(index=False, float_format="{:.4g}".format))

    def lost(a, b, weight):
        """R2 lost in a season by using effects b instead of its own effects a; an overall shift does not count."""
        v, gap = weight / weight.sum(), b - a
        return (v @ gap**2 - (v @ gap)**2) / var

    rows = []
    for i in range(1, len(SEASONS)):
        others = np.delete(effect, i, axis=0).mean(0)
        rows.append({"season": SEASONS[i], "correlation_with_last": np.corrcoef(effect[i], effect[i - 1])[0, 1],
                     "mean_abs_change": np.abs(step[i - 1]).mean(), "r2_lost_last_season": lost(effect[i], effect[i - 1], n[i]),
                     "r2_lost_other_seasons": lost(effect[i], others, n[i]), "r2_lost_no_count": lost(effect[i], np.zeros(12), n[i])})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "D_league_year_to_year.csv", index=False)
    print(r.to_string(index=False, float_format="{:.5g}".format))
    print("means", r.drop(columns="season").mean().round(6).to_dict())


if __name__ == "__main__":
    main()
