"""Bias and check of experiments 3 to 5 (docs/PLAN.md, amendments 6 and 7).

Swings after wrong calls are hidden: every rate used here comes from comparison pitches.
One set of simulated seasons serves all three experiments.
"""

from concurrent.futures import ProcessPoolExecutor
import sys
import time

import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.comparisons import DistanceContrast, EdgeContrast, find_events, pair, pair_with_distance
from missed_call_chase.pitches import COMPARISON, OTHER_EDGE, SAME_EDGE, WRONG_MIN_IN, analysed, expose, load_all
from missed_call_chase.xswing import SEED, CountModel, XSwing, expected_swing

OUT, SETUP_FILE = ROOT / "outputs/tables", ROOT / "data/interim/simulation_setup_final.pkl"
SCALES, NULL_RUNS, EFFECT_RUNS, EFFECT, WORKERS = (0.64, 1.0, 1.44), 6, 12, 0.01, 3
UMPIRE_SD = 0.3  # game-to-game spread of the umpire's called-strike log-odds outside the zone
MAX_PITCHES = 20
CALL_BINS = [-np.inf, -3, -2, -1, 0, 0.5, 1, 1.5, 2, 3, 4, 6, np.inf]
TESTS = ["3 own average", "3 same game", "3 same edge", "4 same edge", "4 all later", "5 any 0-3", "5 any 0-3 minus 12+",
         "5 over 1 in, 0-3"]


def group_variance(rest, key):
    """Variance of a shared group effect: mean product of residual pairs within groups."""
    g = pd.DataFrame({"r": rest, "r2": rest**2, "k": key}).groupby("k").agg(s=("r", "sum"), q=("r2", "sum"), n=("r", "size"))
    return max((g["s"]**2 - g["q"]).sum() / (g["n"] * (g["n"] - 1)).sum(), 0.0)


def prepare():
    """Fit on comparison pitches and collect everything the simulation needs."""
    everything = load_all(ROOT, SEASONS)
    everything.loc[everything["status"].ne(COMPARISON), "swing"] = 0  # hidden, never used below
    d = analysed(everything)
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    m = XSwing(d)
    expected, f, unit, unit_batter = m.expected(), m.fit(m.free), m.unit, m.unit_batter
    own, units = m.own(f), m.batters[unit_batter] * 10000 + m.seasons[m.unit_season]
    rest = d["swing"].to_numpy() - expected
    game_var = group_variance(rest, d["game_pk"].to_numpy() * 10**6 + d["batter"].to_numpy())
    edge_var = max(group_variance(rest, unit * 4 + d["side_code"].to_numpy()) - game_var / 50, 0.0)
    g = pd.DataFrame({"r": rest, "r2": rest**2, "g": d["game_pk"], "b": unit_batter[unit]}).groupby(["b", "g"]).agg(
        s=("r", "sum"), q=("r2", "sum"), n=("r", "size"))
    top = (g["s"]**2 - g["q"]).groupby("b").sum().to_numpy()
    bottom = (g["n"] * (g["n"] - 1)).groupby("b").sum().to_numpy()
    w = np.random.default_rng(SEED).multinomial(len(top), np.full(len(top), 1 / len(top)), 1000)

    # Pool of real pitches to draw from: same count, season and handedness
    c = everything[everything["status"].eq(COMPARISON) & everything["eligible"] & everything["margin"].notna()
                   & everything["release_speed"].notna()].reset_index(drop=True)
    c["call_cell"] = np.digitize(c["margin"], CALL_BINS[1:-1]) * 4 + c["side_code"]
    out = c["margin"].gt(0).to_numpy()
    assert out.sum() == len(d)
    c["base"] = 0.0
    c.loc[out, "base"] = m.league(f)
    inside = c[~out].groupby(["balls", "strikes"])["swing"].mean()
    c.loc[~out, "base"] = [inside[k] for k in zip(c.loc[~out, "balls"], c.loc[~out, "strikes"])]
    c["call"] = c["call_cell"].map(c[c["swing"].eq(0)].groupby("call_cell")["called_strike"].mean()).fillna(0)
    c["key"] = ((c["season"] - 2015) * 4 + c["stand"] * 2 + c["throws"]) * 12 + c["balls"] * 3 + c["strikes"]
    pool = c.sort_values("key", ignore_index=True)[["key", "base", "margin", "call", "side_code", "type_code", "x_in", "z_in", "z_rel"]]
    pool = pool.astype({"key": "int16", "side_code": "int8", "type_code": "int8"})
    raw = pd.concat([pd.read_parquet(ROOT / f"data/interim/swing_results_{s}.parquet") for s in SEASONS])
    result = raw.groupby(["out", "count", "result"])["n"].sum().unstack(fill_value=0)
    result = result.div(result.sum(axis=1), axis=0)[["foul", "in_play"]].to_numpy().reshape(2, 12, 2)
    pas = everything.drop_duplicates("pa")[["pa", "game_pk", "batter", "season", "stand", "throws"]]
    pas = pas.assign(unit=(pas["batter"] * 10000 + pas["season"]).map(pd.Series(np.arange(len(units)), index=units)))
    pas = pas[pas["unit"].notna()].astype({"unit": int}).reset_index(drop=True)
    return {"pool": pool, "pas": pas, "own": own, "result": result, "game_sd": game_var**0.5,
            "game_var_se": (w @ top / (w @ bottom)).std(), "edge_sd": edge_var**0.5}


def play(number, effect, scale):
    """Play every plate appearance once and return every simulated pitch."""
    s, rng = SETUP, np.random.default_rng([SEED, 300 + number, int(effect * 1000), int(scale * 100)])
    pool, pas = s["pool"], s["pas"]
    start = np.searchsorted(pool["key"], np.arange(11 * 4 * 12 + 1))
    base, margin, call, side = (pool[c].to_numpy() for c in ("base", "margin", "call", "side_code"))
    n, unit = len(pas), pas["unit"].to_numpy()
    group = ((pas["season"] - 2015) * 4 + pas["stand"] * 2 + pas["throws"]).to_numpy() * 12
    games, game = np.unique(pas["game_pk"], return_inverse=True)
    umpire = rng.normal(0, UMPIRE_SD, len(games))[game]
    bg = np.unique(game.astype("int64") * 10000 + unit, return_inverse=True)[1]
    day = rng.normal(0, s["game_sd"] * scale**0.5, bg.max() + 1)[bg]
    own = s["own"] + np.tile(rng.normal(0, s["edge_sd"], (len(s["own"]), 4)), 3)
    balls, strikes, exposed = np.zeros(n, int), np.zeros(n, int), np.zeros(n, bool)
    alive, rows = np.arange(n), []
    for number_in_pa in range(1, MAX_PITCHES + 1):
        a = alive
        count = balls[a] * 3 + strikes[a]
        lo, hi = start[group[a] + count], start[group[a] + count + 1]
        ok = hi > lo
        a, count, lo, hi = a[ok], count[ok], lo[ok], hi[ok]
        k = lo + (rng.random(len(a)) * (hi - lo)).astype(int)
        out = margin[k] > 0
        p = base[k] + out * (own[unit[a], strikes[a] * 4 + side[k]] + day[a] + effect * exposed[a])
        p = p.clip(0.002, 0.998)
        swing = rng.random(len(a)) < p
        q = call[k].clip(1e-6, 1 - 1e-6)
        q = np.where(out, 1 / (1 + np.exp(-(np.log(q / (1 - q)) + umpire[a]))), call[k])
        called = ~swing & (rng.random(len(a)) < q)
        rows.append(pd.DataFrame({"row": a, "k": k, "pitch_number": number_in_pa, "balls": balls[a],
                                  "strikes": strikes[a], "called_strike": called, "swing": swing.astype(int), "p": p}))
        exposed[a] |= called & (margin[k] > 1)
        foul_p, play_p = s["result"][out.astype(int), count].T
        r = rng.random(len(a))
        foul, in_play = swing & (r < foul_p), swing & (r >= foul_p) & (r < foul_p + play_p)
        strike = called | (swing & ~foul & ~in_play) | (foul & (strikes[a] < 2))
        strikes[a] += strike
        balls[a] += ~swing & ~called
        alive = a[~in_play & (strikes[a] < 3) & (balls[a] < 4)]
    d = pd.concat(rows, ignore_index=True).sort_values(["row", "pitch_number"], ignore_index=True)
    for c in ("game_pk", "batter", "season", "pa"):
        d[c] = pas[c].to_numpy()[d["row"]]
    for c in ("margin", "side_code", "type_code", "x_in", "z_in", "z_rel"):
        d[c] = pool[c].to_numpy()[d["k"]]
    return expose(d.assign(side_code=d["side_code"].astype(int), type_code=d["type_code"].astype(int), eligible=True))


def simulate(job):
    """Every estimate of experiments 3 to 5 in one set of simulated seasons, next to its true value."""
    number, effect, scale = job
    d = play(*job)
    out = d[d["margin"].gt(0)].reset_index(drop=True)
    e, status = expected_swing(out), out["status"].to_numpy()
    out["rest"], out["hit"] = out["p"] - e, (status > 0) * effect
    free = status == COMPARISON
    day = group_variance((out["swing"] - e).to_numpy()[free], (out["game_pk"] * 10**6 + out["batter"]).to_numpy()[free])
    rest = out["rest"].to_numpy()
    r = {"3 same edge": (rest[status == SAME_EDGE].mean() - rest[status == OTHER_EDGE].mean(), 0.0)}
    x = out[status >= 0]
    m = CountModel(x, x["status"])
    r["3 own average"] = (m.set_swings(x["swing"], x["p"]).estimate()["all"]["own_average_diff"], effect)
    # The wrongly called pitch is never a swing and sits in its game's comparison average, so this one uses swings
    r["3 same game"] = (m.set_swings(x["swing"]).estimate()["all"]["same_game_diff"], effect)
    x = x[x["before_wrong"].ge(0)]
    before = CountModel(x, x["before_wrong"]).set_swings(x["swing"]).estimate()["all"]
    r |= {"3 before the call, own average": (before["own_average_diff"], 0.0), "3 before the call, same game": (before["same_game_diff"], 0.0)}
    p = pair(find_events(d), out, ["batter", "rest", "hit"])
    c = EdgeContrast(p, np.unique(p["batter"]))
    got, true = (c.set_values(p[k]).estimate() for k in ("rest", "hit"))
    r |= {f"4 {k}": (got[f"{v}_diff"], true[f"{v}_diff"]) for k, v in (("same edge", "same_edge"), ("other edges", "other_edges"), ("all later", "all_later"))}
    p = pair_with_distance(d, out, ["batter", "rest", "hit", "margin"])
    for strict in (False, True):
        q = p[p["margin"].gt(WRONG_MIN_IN)] if strict else p
        c = DistanceContrast(q, np.unique(q["batter"]))
        got, true = (c.set_values(q[k]).estimate() for k in ("rest", "hit"))
        r |= {f"5 over 1 in, {k[1]}" if strict else f"5 {k[0]} {k[1]}": (v, true[k]) for k, v in got.items()
              if k[2] == "diff" and (k[0] == "any" or not strict)}
    return [{"simulation": number, "true_effect": effect, "scale": scale, "measured_day_variance": day, "measure": k, "estimate": v, "truth": t}
            for k, (v, t) in r.items()]


def start_worker():
    global SETUP
    SETUP = pd.read_pickle(SETUP_FILE)


def main():
    global SETUP
    OUT.mkdir(parents=True, exist_ok=True)
    began = time.time()
    SETUP = prepare()
    pd.to_pickle(SETUP, SETUP_FILE)
    game_sd, game_var_se = SETUP["game_sd"], SETUP["game_var_se"]
    print(f"batter-game sd {game_sd:.4f}, leftover batter-season-edge sd {SETUP['edge_sd']:.4f}, prepared in {time.time() - began:.0f} s", flush=True)
    jobs = [(i, 0.0, v) for v in SCALES for i in range(NULL_RUNS)] + [(i, EFFECT, 1.0) for i in range(EFFECT_RUNS)]
    if "--one" in sys.argv:
        began = time.time()
        r = pd.DataFrame(simulate((99, 0.0, 1.0)))
        print(f"one run {time.time() - began:.0f} s; day variance measured {r['measured_day_variance'][0]:.5f}, put in {game_sd**2:.5f}")
        return
    SETUP = None
    with ProcessPoolExecutor(WORKERS, initializer=start_worker) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s["error"] = s["estimate"] - s["truth"]
    s.to_csv(OUT / "bias_simulation.csv", index=False)

    null = s[s["true_effect"].eq(0)]
    one = null.drop_duplicates(["simulation", "scale"])
    slope, start = np.polyfit(one["scale"], one["measured_day_variance"], 1)
    scale, scale_se = (game_sd**2 - start) / slope, game_var_se / slope
    print(f"day-to-day sd: first estimate {game_sd:.4f}, matched input {game_sd * scale**0.5:.4f}, variance scale {scale:.3f} (se {scale_se:.3f})")
    rows = []
    for k, g in null.groupby("measure"):
        X = np.column_stack([np.ones(len(g)), g["scale"]])
        b, rss = np.linalg.lstsq(X, g["error"], rcond=None)[:2]
        cov, at = np.linalg.inv(X.T @ X) * rss[0] / (len(g) - 2), np.array([1, scale])
        e = s[s["true_effect"].gt(0) & s["measure"].eq(k)]["error"]
        rows.append({"measure": k, "bias": at @ b, "bias_se": np.sqrt(at @ cov @ at + (b[1] * scale_se)**2), "bias_sd_20_lower": b[0] + 0.64 * scale * b[1],
                     "bias_sd_20_higher": b[0] + 1.44 * scale * b[1], "corrected_error_at_plus_1": e.mean() - b.sum(), "error_se": np.hypot(e.std() / len(e)**0.5, np.sqrt(np.ones(2) @ cov @ np.ones(2)))})
    t = pd.DataFrame(rows).assign(test=lambda t: t["measure"].isin(TESTS))
    t.to_csv(OUT / "bias.csv", index=False)
    print((t.set_index("measure").drop(columns="test") * 100).round(3).to_string())
    worst = t[t["test"]]["corrected_error_at_plus_1"].abs().max()
    print("CHECK 3, corrected error under 0.2 point in all 8 tests:", "PASS" if worst < 0.002 and t["test"].sum() == 8 else "FAIL", f"largest {worst * 100:.3f}")


if __name__ == "__main__":
    main()
