"""Feature 05, pitch type: league values by season (B) and how count, type and location are separated (D).

Design: docs/FEATURE_VERIFICATION.md.
"""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from missed_call_chase.design import COUNTS, ROOT, SEASONS, TYPES
from missed_call_chase.same_pa import CELLS, COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED
from pitch_groups import NAMES, group_types

OUT = ROOT / "outputs/tables/feature_verification/05_pitch_type"
REPS = 300


def sums(m):
    """Cross products over every row (the stored ones leave one fold out)."""
    return [sum(a[f] for f in range(FOLDS)) / (FOLDS - 1) for a in (m.xtx, m.xty)]


def solve(m, xtx, xty, w):
    p = len(m.names)
    return np.linalg.solve((w @ xtx).reshape(p, p) + 1e-6 * np.eye(p), w @ xty)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    labels = pd.crosstab(d["season"], np.array(TYPES)[d["type_code"]], normalize="index")
    labels.to_csv(OUT / "B_label_shares.csv")
    print((labels * 100).round(1).to_string())
    group, d = group_types(d)
    y, var = d["swing"].to_numpy(float), d["swing"].var()

    effect, se, n = np.zeros((len(SEASONS), 2)), np.zeros((len(SEASONS), 2)), np.zeros((len(SEASONS), 4))
    for i, s in enumerate(SEASONS):
        k = d["season"].eq(s).to_numpy()
        m = SamePA(d[k].reset_index(drop=True), np.zeros(k.sum(), int)).set_swings(y[k])
        at, (xtx, xty) = [m.names.index("SL"), m.names.index("CH")], sums(m)
        effect[i] = solve(m, xtx, xty, np.ones(m.nb))[at]
        se[i] = np.std([solve(m, xtx, xty, rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb)).astype(float))[at] for _ in range(REPS)], axis=0, ddof=1)
        n[i] = np.bincount(group[k], minlength=4)
    w, df, step = 1 / se**2, len(SEASONS) - 1, np.abs(np.diff(effect, axis=0))
    mean = (w * effect).sum(0) / w.sum(0)
    q = (w * (effect - mean)**2).sum(0)
    p = chi2.sf(q, df)
    t = pd.DataFrame({"group": NAMES[1:3], "effect_vs_fastball": mean, "first": effect[0], "last": effect[-1], "lowest": effect.min(0),
                      "highest": effect.max(0), "mean_abs_change": step.mean(0), "largest_change": step.max(0), "typical_se": np.sqrt((se**2).mean(0)),
                      "true_sd_between_seasons": np.sqrt(np.maximum((q - df) / (w.sum(0) - (w**2).sum(0) / w.sum(0)), 0)), "q": q, "p": p,
                      "p_holm": np.maximum(np.minimum(p * np.where(p == p.min(), 2, 1), 1), p.min() * 2)})

    def lost(a, b, size):
        v, gap = size[:3] / size[:3].sum(), np.r_[0, b - a]
        return (v @ gap**2 - (v @ gap)**2) / var

    t["r2_lost_last_season"] = np.mean([lost(effect[i], effect[i - 1], n[i]) for i in range(1, len(SEASONS))])
    t["r2_lost_no_type"] = np.mean([lost(effect[i], np.zeros(2), n[i]) for i in range(1, len(SEASONS))])
    t.to_csv(OUT / "B_league_summary.csv", index=False)
    pd.DataFrame([{"season": s, "group": NAMES[j + 1], "effect_vs_fastball": effect[i, j], "se": se[i, j]}
                  for i, s in enumerate(SEASONS) for j in range(2)]).to_csv(OUT / "B_league_by_season.csv", index=False)
    print(t.T.to_string()); print((effect * 100).round(1).T.tolist())

    # D. Mix by count, then raw gaps split by input
    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    mix = pd.DataFrame({"count": np.array(COUNTS)[count], "margin": d["margin"], "swing": y, **{g: group == i for i, g in enumerate(NAMES)}}).groupby("count").mean()
    by = pd.DataFrame({"group": np.array(NAMES)[group], "margin": d["margin"], "swing": y, "low": d["side_code"].eq(3), "away": d["side_code"].eq(1),
                       "pitchers_count": np.isin(count, [1, 2, 5])}).groupby("group").mean()
    mix.to_csv(OUT / "D_mix_by_count.csv"); by.to_csv(OUT / "D_mix_by_group.csv")
    print(mix.round(3).to_string()); print(by.round(3).to_string())
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    beta = solve(m, *sums(m), np.ones(m.nb))
    names = np.array(m.names)
    parts = {"count": np.isin(names, COUNTS), "pitch type": np.isin(names, TYPES), "location": np.isin(names, CELLS)}
    parts["speed, hand, fouls"] = ~np.any(list(parts.values()), axis=0)
    x = {k: m.X[:, v] @ beta[v] for k, v in parts.items()}
    sets = {"0-0": count == 0, "0-1": count == 1, "0-2": count == 2, "1-2": count == 5, "pitcher's counts": np.isin(count, [1, 2, 5]),
            **{g: group == i for i, g in enumerate(NAMES[:3])}}
    rows = []
    for a, b in (("pitcher's counts", "0-0"), ("0-2", "0-0"), ("1-2", "0-0"), ("breaking", "fastball"), ("offspeed", "fastball")):
        gap = lambda v: v[sets[a]].mean() - v[sets[b]].mean()
        row = {"comparison": f"{a} against {b}", "rate": y[sets[a]].mean(), "reference_rate": y[sets[b]].mean(), "raw_gap": gap(y), **{k: gap(v) for k, v in x.items()}}
        row["batters and rest"] = row["raw_gap"] - sum(row[k] for k in x)
        rows.append(row)
    s = pd.DataFrame(rows)
    s.to_csv(OUT / "D_separation.csv", index=False)
    print((s.set_index("comparison") * 100).round(2).to_string())


if __name__ == "__main__":
    main()
