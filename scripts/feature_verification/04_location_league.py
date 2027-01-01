"""Feature 04, location: are the league's 36 values steady from season to season? Check B.

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.same_pa import CELLS, COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED

OUT = ROOT / "outputs/tables/feature_verification/04_location"
REPS = 300


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    loc = (d["side_code"] * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)).to_numpy()
    share, rate, var = np.bincount(loc, minlength=36) / len(d), d["swing"].mean(), d["swing"].var()
    ref = CELLS.index("inside0")
    effect, se, n = (np.zeros((len(SEASONS), 36)) for _ in range(3))
    for i, s in enumerate(SEASONS):
        k = d["season"].eq(s).to_numpy()
        m = SamePA(d[k].reset_index(drop=True), np.zeros(k.sum(), int)).set_swings(d.loc[k, "swing"])
        xtx, xty = (sum(a[f] for f in range(FOLDS)) / (FOLDS - 1) for a in (m.xtx, m.xty))
        p, at = len(m.names), [m.names.index(c) for c in CELLS if c != "inside0"]

        def values(w):
            b = np.linalg.solve((w @ xtx).reshape(p, p) + 1e-6 * np.eye(p), w @ xty)
            b = np.insert(b[at], ref, 0)
            return b - share @ b  # against the average pitch, with the same mix of locations in every season

        effect[i] = values(np.ones(m.nb))
        se[i] = np.std([values(rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb)).astype(float)) for _ in range(REPS)], axis=0, ddof=1)
        n[i] = np.bincount(loc[k], minlength=36)
    pd.DataFrame([{"season": s, "location": c, "pitches": n[i, j], "adjusted_rate": rate + effect[i, j], "se": se[i, j]}
                  for i, s in enumerate(SEASONS) for j, c in enumerate(CELLS)]).to_csv(OUT / "B_league_by_season.csv", index=False)
    w, df, step = 1 / se**2, len(SEASONS) - 1, np.diff(effect, axis=0)
    mean = (w * effect).sum(0) / w.sum(0)
    q = (w * (effect - mean)**2).sum(0)
    t = pd.DataFrame({"location": CELLS, "pitches": n.sum(0), "adjusted_rate": rate + mean, "first": rate + effect[0], "last": rate + effect[-1],
                      "lowest": rate + effect.min(0), "highest": rate + effect.max(0), "mean_abs_change": np.abs(step).mean(0),
                      "largest_change": np.abs(step).max(0), "typical_se": np.sqrt((se**2).mean(0)),
                      "true_sd_between_seasons": np.sqrt(np.maximum((q - df) / (w.sum(0) - (w**2).sum(0) / w.sum(0)), 0)), "q": q, "p": chi2.sf(q, df)})
    o = t["p"].sort_values()
    t["p_holm"] = np.minimum(np.maximum.accumulate(o * np.arange(36, 0, -1)), 1).reindex(t.index)
    t.to_csv(OUT / "B_league_by_location.csv", index=False)
    print(t.to_string(index=False, float_format="{:.3g}".format))

    def lost(a, b, weight):
        v, gap = weight / weight.sum(), b - a
        return (v @ gap**2 - (v @ gap)**2) / var

    r = pd.DataFrame([{"season": SEASONS[i], "correlation_with_last": np.corrcoef(effect[i], effect[i - 1])[0, 1],
                       "mean_abs_change": np.abs(step[i - 1]).mean(), "r2_lost_last_season": lost(effect[i], effect[i - 1], n[i]),
                       "r2_lost_other_seasons": lost(effect[i], np.delete(effect, i, axis=0).mean(0), n[i]),
                       "r2_lost_no_location": lost(effect[i], np.zeros(36), n[i])} for i in range(1, len(SEASONS))])
    r.to_csv(OUT / "B_league_year_to_year.csv", index=False)
    print(r.to_string(index=False, float_format="{:.5g}".format))
    print("means", r.drop(columns="season").mean().round(6).to_dict())


if __name__ == "__main__":
    main()
