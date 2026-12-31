"""Evidence that each input of the expected-swing model is related to swinging at out-of-zone pitches.

Uses comparison pitches only (no wrong call so far in the plate appearance), as the model does.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, MARGIN_BINS, ROOT, SEASONS, SIDES, TYPES
from missed_call_chase.distance import expected_swing
from missed_call_chase.same_pa import CELLS, COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED, shrink_variance

REPS = 300
GROUPS = {"count": COUNTS, "location": CELLS, "pitch type": TYPES, "speed": ["speed", "speed2"],
          "handedness": ["same_hand"], "extra fouls": ["fouls1", "fouls2", "fouls3"]}


class Reduced(SamePA):
    """The model without some columns, without batters' own two-strike response, or without batters."""

    def __init__(self, d, drop=(), own=True):
        self.keep_own = own
        super().__init__(d, d["status"])
        self.dropped = np.isin(self.names, list(drop))

    def fit_fold(self, f, w):
        p, k = self.X.shape[1], ~self.dropped
        two = self.two * k
        xtx, xty = (w @ self.xtx[f]).reshape(p, p), w @ self.xty[f]
        beta = np.zeros(p)
        beta[k] = np.linalg.solve(xtx[np.ix_(k, k)] + 1e-6 * np.eye(k.sum()), xty[k])
        wu, n = w[self.unit_batter], self.tn[:, f]
        sigma2 = (w @ self.yy[f] - beta @ xty) / ((wu * n).sum() - (wu * (n > 0)).sum() - k.sum())
        u = np.zeros(self.nb)
        if self.keep_own:
            by = self.xtx[f].reshape(self.nb, p, p) @ self.two
            info = np.maximum(by @ self.two, 0)
            info[info < 1e-9] = 0
            raw = np.divide(self.xty[f] @ self.two - by @ beta, info, out=np.zeros(self.nb), where=info > 0)
            if not two.any():  # count removed: centre the batters' responses on zero
                raw = np.where(info > 0, raw - (w * info * raw).sum() / (w * info).sum(), 0)
            tau = shrink_variance(info * raw**2, info, w, sigma2)
            u = raw * tau * info / (tau * info + sigma2)
        total = self.ty[:, f] - self.tx[:, f] @ beta - (self.tx[:, f] @ self.two) * u[self.unit_batter]
        ns = np.bincount(self.unit_season, wu * n)
        mean = (np.bincount(self.unit_season, wu * total) / ns)[self.unit_season]
        dev = np.divide(total, n, out=mean.copy(), where=n > 0) - mean
        tau = shrink_variance(n * dev**2, n, wu, sigma2)
        return beta, mean + dev * tau * n / (tau * n + sigma2), u


def main():
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    y = d["swing"].to_numpy(float)
    m = Reduced(d).set_swings(y)
    full = m.expected()
    base_error, total_var = (y - full)**2, y.var()
    print(f"{len(d)} pitches, swing rate {y.mean():.4f}, held-out R2 {1 - base_error.mean() / total_var:.4f}")

    # 1. Held-out loss when one input is removed
    batter = m.unit_batter[m.unit]
    rows = []

    def loss(name, expected):
        diff = ((y - expected)**2 - base_error) / total_var
        s = np.bincount(batter, diff - diff.mean())
        rows.append({"input": name, "r2_lost": diff.mean(), "se": np.sqrt((s**2).sum()) / len(y)})

    for name, columns in GROUPS.items():
        m.dropped = np.isin(m.names, columns)
        loss(name, m.expected())
    m.dropped, m.keep_own = np.zeros(len(m.names), bool), False
    loss("batter's two-strike response", m.expected())
    m.keep_own = True
    nobody = Reduced(d.assign(batter=1), own=False)
    loss("batter (level and response)", nobody.set_swings(y).expected())
    loss("count x location correction (added)", expected_swing(d))
    rows[-1]["r2_lost"] *= -1  # it is not in the base model: what adding it gains
    lost = pd.DataFrame(rows).sort_values("r2_lost", ascending=False)
    lost.to_csv(ROOT / "outputs/tables/feature_importance.csv", index=False)
    print((lost.set_index("input") * 100).round(4).to_string())

    # 2. Effects with everything else held equal; batters resampled
    def coefficients(w):
        return np.mean([m.fit_fold(f, w)[0] for f in range(FOLDS)], axis=0)

    beta = pd.Series(coefficients(np.ones(m.nb)), m.names)
    rng = np.random.default_rng(SEED)
    boot = pd.DataFrame([coefficients(rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb)).astype(float)) for _ in range(REPS)], columns=m.names)
    labels = {"count": np.array(COUNTS)[d["balls"] * 3 + d["strikes"]],
              "location": np.array(CELLS)[d["side_code"] * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)],
              "pitch type": np.array(TYPES)[d["type_code"]], "handedness": np.array(["opposite", "same_hand"])[d["same_hand"]],
              "extra fouls": np.array(["fouls0", "fouls1", "fouls2", "fouls3"])[
                  (d["pitch_number"] - 1 - d["balls"] - d["strikes"]).clip(0, 3)]}
    out = []
    for name, label in labels.items():
        use = d["strikes"].eq(2).to_numpy() if name == "extra fouls" else np.ones(len(d), bool)
        g = pd.Series(y[use]).groupby(label[use]).agg(["mean", "size"])
        share = g["size"] / g["size"].sum()
        b, bb = beta.reindex(g.index, fill_value=0), boot.reindex(columns=g.index, fill_value=0)
        centred = bb.sub(bb @ share, axis=0)
        adjusted = y[use].mean() + b - (b * share).sum()
        for k in g.index:
            out.append({"input": name, "value": k, "pitches": g.loc[k, "size"], "raw_rate": g.loc[k, "mean"],
                        "adjusted_rate": adjusted[k], "adjusted_se": centred[k].std(),
                        "effect_vs_reference": b[k], "effect_low": b[k] - 1.96 * bb[k].std(), "effect_high": b[k] + 1.96 * bb[k].std()})
    # Speed: fitted curve plus what it misses, in 3 mph bins
    v = (d["release_speed"].to_numpy() - 90) / 10
    curve = beta["speed"] * v + beta["speed2"] * v**2
    speed = pd.DataFrame({"bin": (d["release_speed"] // 3 * 3 + 1.5).clip(70.5, 100.5), "y": y, "part": curve + y - full, "curve": curve})
    for k, g in speed.groupby("bin"):
        out.append({"input": "speed", "value": k, "pitches": len(g), "raw_rate": g["y"].mean(),
                    "adjusted_rate": y.mean() + g["part"].mean() - curve.mean(), "adjusted_se": g["part"].std() / len(g)**0.5,
                    "effect_vs_reference": np.nan, "effect_low": np.nan, "effect_high": np.nan})
    out = pd.DataFrame(out)
    out.to_csv(ROOT / "outputs/tables/feature_effects.csv", index=False)
    print(out[~out["input"].eq("location")].round(4).to_string(index=False))
    print(out[out["input"].eq("location")][["value", "pitches", "raw_rate", "adjusted_rate"]].round(3).to_string(index=False))
    print("85 to 95 mph:", round(beta["speed"] * 100, 3), "points, se", round(boot["speed"].std() * 100, 3))

    # 3. Batters
    fits = [m.fit_fold(f, np.ones(m.nb)) for f in range(FOLDS)]
    level, own = np.mean([x[1] for x in fits], axis=0), np.mean([x[2] for x in fits], axis=0)
    n = np.bincount(m.unit)
    b = pd.DataFrame({"batter": m.batters[m.unit_batter], "season": m.seasons[m.unit_season], "pitches": n, "level": level,
                      "own_two_strike": own[m.unit_batter]})
    b["level_vs_season"] = b["level"] - b.groupby("season")["level"].transform(lambda s: np.average(s, weights=b.loc[s.index, "pitches"]))
    b.to_csv(ROOT / "outputs/tables/feature_batters.csv", index=False)
    k = b[b["pitches"] >= 300]
    j = k.merge(k.assign(season=k["season"] - 1), on=["batter", "season"], suffixes=("", "_next"))
    print("batter-seasons", len(k), "sd", round(k["level_vs_season"].std(), 4), "p5/p95", k["level_vs_season"].quantile([0.05, 0.95]).round(4).tolist(),
          "next-season r", round(j["level_vs_season"].corr(j["level_vs_season_next"]), 3), len(j))
    q = k.drop_duplicates("batter")["own_two_strike"]
    print("own two-strike: batters", len(q), "sd", round(q.std(), 4), "p5/p95", q.quantile([0.05, 0.95]).round(4).tolist())


if __name__ == "__main__":
    main()
