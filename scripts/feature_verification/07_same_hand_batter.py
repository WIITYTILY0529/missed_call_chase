"""Feature 07, same-handedness: batters' own gaps (B) and accuracy (C). `--simulate` checks B on known gaps.

Design: docs/FEATURE_VERIFICATION.md.
"""

import argparse
import importlib

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS
from missed_call_chase.distance import PRIOR_PITCHES
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, load_all
from missed_call_chase.two_stage import FOLDS, SEED
from pitch_groups import group_types

count_batter, location, speed, league = (importlib.import_module(n) for n in ("02_count_batter", "04_location_batter", "06_speed", "07_same_hand_league"))
OUT = ROOT / "outputs/tables/feature_verification/07_same_hand"
MIN_PITCHES, SPLITS, REPS = 50, 10, 1000


def gaps(key, size, y, s, same):
    """Gap of each unit: slope of adjusted swings on adjusted same hand, and whether it has enough pitches of both hands."""
    add = lambda v: np.bincount(key, v, size)
    n, own = add(None), add(same)
    my, ms = add(y) / np.maximum(n, 1), add(s) / np.maximum(n, 1)
    top, bottom = add(s * y) - n * ms * my, add(s * s) - n * ms**2
    return np.divide(top, bottom, out=np.zeros(size), where=bottom > 1e-9), (own >= MIN_PITCHES) & (n - own >= MIN_PITCHES), bottom


def own_gaps(d, y, rng):
    a = {c: d[c].to_numpy() for c in d}
    own, rest = league.controls(a, d)
    r = speed.Absorb([own, *rest])(np.column_stack([y, a["same_hand"].astype(float)]))
    same, batter = a["same_hand"].astype(float), speed.codes(a["batter"])
    nb = batter.max() + 1
    W = np.vstack([np.ones(nb), rng.multinomial(nb, np.full(nb, 1 / nb), size=REPS)]).astype(float)
    game = speed.codes(a["game_pk"])
    rows = []

    def add(check, parts):
        q, size = [], []
        for x, v, ok, code in parts:
            q.append(count_batter.compare(x, v, ok, code, W)); size.append(ok.sum())
        c, sd = np.mean([p[0] for p in q], 0), np.sqrt(np.maximum(np.mean([p[1] for p in q], 0), 0))
        rows.append({"check": check, "n": int(np.mean(size)), "correlation": c[0], "low": np.percentile(c[1:], 2.5), "high": np.percentile(c[1:], 97.5),
                     "true_sd": sd[0], "true_sd_low": np.percentile(sd[1:], 2.5), "true_sd_high": np.percentile(sd[1:], 97.5)})

    parts = []
    for _ in range(SPLITS):
        half = (rng.permutation(game.max() + 1) % 2)[game]
        g, ok, _ = gaps(batter * 2 + half, nb * 2, r[:, 0], r[:, 1], same)
        parts.append((g[0::2], g[1::2], ok[0::2] & ok[1::2], np.arange(nb)))
    add("career halves", parts)
    S = len(SEASONS)
    g, ok, _ = gaps(batter * S + a["season"] - 2015, nb * S, r[:, 0], r[:, 1], same)
    i = np.array([b * S + t for b in range(nb) for t in range(S - 1)])
    add("seasons", [(g[i], g[i + 1], ok[i] & ok[i + 1], i // S)])
    g, ok, info = gaps(batter, nb, r[:, 0], r[:, 1], same)
    t = pd.DataFrame({"batter": pd.factorize(a["batter"])[1], "gap": g, "se": np.sqrt(r[:, 0].var() / np.maximum(info, 1e-9))})[ok]
    return pd.DataFrame(rows), t


def accuracy(rng):
    d = analysed(load_all(ROOT, SEASONS))
    group, d = group_types(d[d["status"].eq(COMPARISON)].reset_index(drop=True))
    y, side, hand = d["swing"].to_numpy(float), d["side_code"].to_numpy(), d["same_hand"].to_numpy()
    count = (d["balls"] * 3 + d["strikes"]).to_numpy()
    loc = side * 9 + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    m = SamePA(d, np.zeros(len(d), int)).set_swings(y)
    batter, var = m.unit_batter[m.unit], y.var()
    two, edge, same = (v.ravel() for v in np.meshgrid(range(2), range(4), range(2), indexing="ij"))
    cat = ((count % 3 == 2) * 4 + side) * 2 + hand
    base = [two == 1] + [edge == e for e in range(4)]
    models = {"own edges": base, "own edges and own hand gap": base + [same == 1]}
    cells = {"hand by pitch group and edge": (hand * 4 + group) * 4 + side, "hand by pitch group and location (36)": (hand * 4 + group) * 36 + loc}
    error = {}

    def correct(e, cell, use):
        size = cell.max() + 1
        return (np.bincount(cell[use], e[use], size) / (np.bincount(cell[use], minlength=size) + PRIOR_PITCHES))[cell]

    for f in range(FOLDS):
        beta, level, own = m.fit_fold(f, np.ones(m.nb))
        out, pitch = m.fold == f, m.X @ beta
        e = y - pitch - level[m.unit] - (m.X @ m.two) * own[batter]
        fix = correct(e, count * 36 + loc, ~out)
        fix = fix + correct(e - fix, group * 36 + loc, ~out)
        for k, c in {"pitch group by location": None, **cells}.items():
            r = e - fix - (0 if c is None else correct(e - fix, c, ~out))
            error[k] = error.get(k, 0) + np.bincount(batter[out], r[out]**2, m.nb)
        r, sigma2 = y - pitch - fix, (e - fix)[~out].var()
        sums = lambda v, use: np.bincount((m.unit * 16 + cat)[use], None if v is None else v[use], m.nu * 16).reshape(m.nu, 16)
        nt, st, nh, sh, qh = sums(None, ~out), sums(r, ~out), sums(None, out), sums(r, out), sums(r**2, out)
        for k, g in models.items():
            a, u, M = location.fit(nt, st, m.unit_batter, m.unit_season, sigma2, g)
            p = a[:, None] + (u @ M)[m.unit_batter]
            error[k] = error.get(k, 0) + np.bincount(m.unit_batter, (qh - 2 * p * sh + nh * p**2).sum(1), m.nb)
    size = np.bincount(batter, minlength=m.nb)
    W = np.vstack([np.ones(m.nb), rng.multinomial(m.nb, np.full(m.nb, 1 / m.nb), size=REPS)]).astype(float)
    rows = []
    for k, over in (("own edges and own hand gap", "own edges"), *((c, "pitch group by location") for c in cells)):
        g = W @ (error[over] - error[k]) / (W @ size * var) * 100
        rows.append({"added": k, "over": over, "r2_before": (1 - error[over].sum() / (size.sum() * var)) * 100, "gain_points": g[0],
                     "low": np.percentile(g[1:], 2.5), "high": np.percentile(g[1:], 97.5)})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pitches", required=True, help="Statcast archive root")
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    d = speed.with_pitcher(args.pitches)
    y = d["swing"].to_numpy(float)
    if args.simulate:
        batter = speed.codes(d["batter"].to_numpy())
        gap = rng.normal(0.012, 0.03, batter.max() + 1)[batter]
        y = (rng.random(len(d)) < 0.3 + 0.05 * (d["strikes"].to_numpy() - 1) + gap * d["same_hand"].to_numpy()).astype(float)
    t, each = own_gaps(d, y, rng)
    print(t.round(4).to_string(index=False))
    print("batters", len(each), "mean gap", round(each["gap"].mean() * 100, 2), "points")
    if args.simulate:
        return
    sd2 = t.loc[0, "true_sd"]**2
    w = 1 / (sd2 + each["se"]**2)
    mean = (w * each["gap"]).sum() / w.sum()
    each["shrunk_gap"] = mean + (each["gap"] - mean) * sd2 / (sd2 + each["se"]**2)
    t.to_csv(OUT / "B_batter_repeatability.csv", index=False)
    each.to_csv(OUT / "B_batter_gaps.csv", index=False)
    print("weighted mean", round(mean * 100, 2), "| shrunk gaps, 5th 50th 95th percentile", (each["shrunk_gap"].quantile([.05, .5, .95]) * 100).round(1).tolist(), "| share above 0", round((each["shrunk_gap"] > 0).mean(), 3))
    c = accuracy(rng)
    c.to_csv(OUT / "C_accuracy.csv", index=False)
    print(c.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
