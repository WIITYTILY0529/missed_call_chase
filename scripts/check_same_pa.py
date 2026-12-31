"""Checks before the same-plate-appearance test (docs/PLAN.md, amendment 2).

Swings after wrong calls are hidden: every rate used here comes from comparison pitches.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT, SEASONS, SIDES
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, controls, expose, load_all
from missed_call_chase.two_stage import FOLDS, SEED

SIMULATIONS, EFFECTS = 10, (0.0, 0.01)
UMPIRE_SD = 0.3  # game-to-game spread of the umpire's called-strike log-odds outside the zone
MAX_PITCHES = 20
CALL_BINS = [-np.inf, -3, -2, -1, 0, 0.5, 1, 1.5, 2, 3, 4, 6, np.inf]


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
    m = SamePA(d, d["status"]).set_swings(d["swing"])
    expected = m.expected()
    count = pd.Series(np.array(COUNTS)[d["balls"] * 3 + d["strikes"]])
    cal = pd.DataFrame({"actual": d["swing"], "expected": expected}).groupby(count).agg(
        pitches=("actual", "size"), actual=("actual", "mean"), expected=("expected", "mean"))
    cal["gap"] = cal["actual"] - cal["expected"]

    rest = d["swing"].to_numpy() - expected
    game_var = group_variance(rest, d["game_pk"].to_numpy() * 10**6 + d["batter"].to_numpy())
    edge_var = max(group_variance(rest, m.unit * 4 + d["side_code"].to_numpy()) - game_var / 50, 0.0)
    fits = [m.fit_fold(f, np.ones(m.nb)) for f in range(FOLDS)]
    beta, level, own = (np.mean([f[i] for f in fits], axis=0) for i in range(3))

    # Pool of real pitches to draw from: same count, season and handedness
    c = everything[everything["status"].eq(COMPARISON) & everything["eligible"] & everything["margin"].notna()
                   & everything["release_speed"].notna()].reset_index(drop=True)
    c["call_cell"] = np.digitize(c["margin"], CALL_BINS[1:-1]) * 4 + c["side_code"]
    out = c["margin"].gt(0)
    X, names = controls(c.assign(pitch_number=c["balls"] + c["strikes"] + 1))
    c["base"] = np.where(out, X @ beta, 0)
    inside = c[~out].groupby(["balls", "strikes"])["swing"].mean()
    c.loc[~out, "base"] = [inside[k] for k in zip(c.loc[~out, "balls"], c.loc[~out, "strikes"])]
    takes = c[c["swing"].eq(0)]
    c["call"] = c["call_cell"].map(takes.groupby("call_cell")["called_strike"].mean()).fillna(0)
    c["key"] = ((c["season"] - 2015) * 4 + c["stand"] * 2 + c["throws"]) * 12 + c["balls"] * 3 + c["strikes"]
    pool = c.sort_values("key", ignore_index=True)
    # What a swing turns into: whiff, foul or in play, by zone and count (from the raw labels)
    raw = pd.concat([pd.read_parquet(ROOT / f"data/interim/swing_results_{s}.parquet") for s in SEASONS])
    result = raw.groupby(["out", "count", "result"])["n"].sum().unstack(fill_value=0)
    result = result.div(result.sum(axis=1), axis=0)[["foul", "in_play"]].to_numpy().reshape(2, 12, 2)
    pas = everything.drop_duplicates("pa")[["pa", "game_pk", "batter", "season", "stand", "throws", "same_hand"]]
    unit_key = pd.Series(np.arange(m.nu), index=np.unique(d["batter"] * 10000 + d["season"]))
    pas = pas.assign(unit=(pas["batter"] * 10000 + pas["season"]).map(unit_key))
    pas = pas[pas["unit"].notna()].astype({"unit": int}).reset_index(drop=True)
    foul = np.array([0.0] + [beta[names.index(f"fouls{i}")] for i in (1, 2, 3)])
    return {"pool": pool, "pas": pas, "level": level, "own": own[m.unit_batter], "foul": foul, "result": result,
            "game_sd": game_var**0.5, "edge_sd": edge_var**0.5}, cal


def simulate(args):
    """Play every plate appearance once and return the estimates."""
    number, effect = args
    s, rng = SETUP, np.random.default_rng([SEED, number, int(effect * 1000)])
    pool, pas = s["pool"], s["pas"]
    start = np.searchsorted(pool["key"], np.arange(11 * 4 * 12 + 1))
    base, margin, call = (pool[c].to_numpy() for c in ("base", "margin", "call"))
    side = pool["side_code"].to_numpy()
    n = len(pas)
    unit, own = pas["unit"].to_numpy(), s["own"][pas["unit"]]
    group = ((pas["season"] - 2015) * 4 + pas["stand"] * 2 + pas["throws"]).to_numpy() * 12
    games, game = np.unique(pas["game_pk"], return_inverse=True)
    umpire = rng.normal(0, UMPIRE_SD, len(games))[game]
    bg = np.unique(game.astype("int64") * 10000 + unit, return_inverse=True)[1]
    day = rng.normal(0, s["game_sd"], bg.max() + 1)[bg]
    edge = rng.normal(0, s["edge_sd"], (len(s["level"]), 4))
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
        fouls = np.clip(number_in_pa - 1 - balls[a] - strikes[a], 0, 3)
        p = base[k] + out * (s["level"][unit[a]] + own[a] * (strikes[a] == 2) + s["foul"][fouls] + day[a]
                             + edge[unit[a], side[k]] + effect * exposed[a])
        p = p.clip(0.002, 0.998)
        swing = rng.random(len(a)) < p
        q = call[k].clip(1e-6, 1 - 1e-6)
        q = np.where(out, 1 / (1 + np.exp(-(np.log(q / (1 - q)) + umpire[a]))), call[k])
        called = ~swing & (rng.random(len(a)) < q)
        rows.append(pd.DataFrame({"row": a, "k": k, "pitch_number": number_in_pa, "balls": balls[a],
                                  "strikes": strikes[a], "called_strike": called, "swing": swing, "p": p}))
        exposed[a] |= called & (margin[k] > 1)
        foul_p, play_p = s["result"][out.astype(int), count].T
        r = rng.random(len(a))
        foul, play = swing & (r < foul_p), swing & (r >= foul_p) & (r < foul_p + play_p)
        strike = called | (swing & ~foul & ~play) | (foul & (strikes[a] < 2))
        strikes[a] += strike
        balls[a] += ~swing & ~called
        alive = a[~play & (strikes[a] < 3) & (balls[a] < 4)]
    d = pd.concat(rows, ignore_index=True).sort_values(["row", "pitch_number"], ignore_index=True)
    for c in ("game_pk", "batter", "season", "pa", "same_hand"):
        d[c] = pas[c].to_numpy()[d["row"]]
    for c in ("margin", "side_code", "type_code", "release_speed"):
        d[c] = pool[c].to_numpy()[d["k"]]
    d = expose(d)
    d = d[d["margin"].gt(0)].reset_index(drop=True)
    results = []
    for sample, label in (("after_call", "status"), ("placebo_before_call", "before_wrong")):
        x = d[d[label].ge(0) & d["status"].ge(0)].reset_index(drop=True)
        m = SamePA(x, x[label])
        for basis, y in (("probabilities", x["p"]), ("swings", None)):
            r = m.set_swings(x["swing"], y).estimate()["all"]
            results += [{"simulation": number, "true_effect": effect, "sample": sample, "basis": basis,
                         "exposed": int((x[label] > 0).sum()), "measure": k, "estimate": r[k]}
                        for k in ("fully_adjusted_diff", "count_adjusted_diff", "same_game_diff", "same_edge_diff")]
    return results


def start_worker(setup):
    global SETUP
    SETUP = setup


def main():
    setup, cal = prepare()
    cal.to_csv(ROOT / "outputs/tables/same_pa_calibration.csv")
    print(cal.round(4)); print("CALIBRATION", "PASS" if cal["gap"].abs().max() < 0.01 else "FAIL")
    print("batter-game sd", round(setup["game_sd"], 4), "batter-edge sd", round(setup["edge_sd"], 4), flush=True)
    jobs = [(i, e) for i in range(SIMULATIONS) for e in EFFECTS]
    with ProcessPoolExecutor(3, initializer=start_worker, initargs=(setup,)) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s.to_csv(ROOT / "outputs/tables/same_pa_simulation.csv", index=False)
    print("exposed per simulation", s[s["sample"].eq("after_call")]["exposed"].mean())
    t = s.groupby(["sample", "measure", "basis", "true_effect"])["estimate"].agg(["mean", "std", "size"])
    t["mc_se"] = t["std"] / np.sqrt(t["size"])
    print((t.drop(columns="size") * 100).round(3).to_string())
    main_rows = t.loc[("after_call", "fully_adjusted_diff", "probabilities")]
    error = (main_rows["mean"] - main_rows.index).abs().max()
    print("SIMULATION", "PASS" if error < 0.001 else "FAIL", f"largest average error {error * 100:.3f} points")


if __name__ == "__main__":
    main()
