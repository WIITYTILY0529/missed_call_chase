"""Checks and bias for the same-plate-appearance test (docs/PLAN.md, amendments 2 and 3).

Swings after wrong calls are hidden: every rate used here comes from comparison pitches.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT, SEASONS, SIDES
from missed_call_chase.same_pa import COMPARISON, SamePA, analysed, controls, expose, load_all
from missed_call_chase.two_stage import FOLDS, SEED

SIMULATIONS, EFFECT = 6, 0.01
VARIANCE_SCALES = (0.64, 1.0, 1.44)  # of the first estimate of day-to-day variance
MODELS = {"count_and_pitch": True, "count": False}  # the pitch model also measures day-to-day variance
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
    # Sampling error of the day-to-day variance: resample batters
    g = pd.DataFrame({"r": rest, "r2": rest**2, "g": d["game_pk"], "b": m.unit_batter[m.unit]}).groupby(["b", "g"]).agg(
        s=("r", "sum"), q=("r2", "sum"), n=("r", "size"))
    top = (g["s"]**2 - g["q"]).groupby("b").sum().to_numpy()
    bottom = (g["n"] * (g["n"] - 1)).groupby("b").sum().to_numpy()
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(top), np.full(len(top), 1 / len(top)), 1000)
    game_var_se = (w @ top / (w @ bottom)).std()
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
    pool = c.sort_values("key", ignore_index=True)[
        ["key", "base", "margin", "call", "side_code", "type_code", "release_speed",
         "x_in", "z_in", "z_rel"]]
    pool = pool.astype({"key": "int16", "side_code": "int8", "type_code": "int8"})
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
            "game_sd": game_var**0.5, "game_var_se": game_var_se, "edge_sd": edge_var**0.5}, cal


def play(args):
    """Play every plate appearance once and return every simulated pitch."""
    number, effect, scale = args
    s, rng = SETUP, np.random.default_rng([SEED, number, int(effect * 1000), int(scale * 100)])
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
    day = rng.normal(0, s["game_sd"] * scale**0.5, bg.max() + 1)[bg]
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
    for c in ("margin", "side_code", "type_code", "release_speed", "x_in", "z_in", "z_rel"):
        d[c] = pool[c].to_numpy()[d["k"]]
    return expose(d)


def simulate(args):
    """Play every plate appearance once and return the estimates."""
    number, effect, scale = args
    d = play(args)
    d = d[d["margin"].gt(0)].reset_index(drop=True)
    results = []
    for sample, label in (("after_call", "status"), ("placebo_before_call", "before_wrong")):
        x = d[d[label].ge(0) & d["status"].ge(0)].reset_index(drop=True)
        for model, pitch in MODELS.items():
            m = SamePA(x, x[label], pitch)
            if model == "count_and_pitch" and label == "status":
                free = x[label].eq(COMPARISON).to_numpy()
                rest = (x["swing"] - m.set_swings(x["swing"]).expected())[free]
                measured = group_variance(rest.to_numpy(), (x["game_pk"] * 10**6 + x["batter"]).to_numpy()[free])
            for basis, y in (("probabilities", x["p"]), ("swings", None)):
                r = m.set_swings(x["swing"], y).estimate()["all"]
                results += [{"simulation": number, "true_effect": effect, "variance_scale": scale, "sample": sample,
                             "model": model, "basis": basis, "exposed": int((x[label] > 0).sum()),
                             "measured_day_variance": measured, "measure": k, "estimate": r[k]}
                            for k in ("fully_adjusted_diff", "same_game_diff", "same_edge_diff")]
    return results


def start_worker(path):
    global SETUP
    SETUP = pd.read_pickle(path)


def main():
    setup, cal = prepare()
    path = ROOT / "data/interim/simulation_setup.pkl"
    pd.to_pickle(setup, path)
    setup = {k: setup[k] for k in ("game_sd", "game_var_se", "edge_sd")}  # free the pitch pool
    cal.to_csv(ROOT / "outputs/tables/same_pa_calibration.csv")
    print(cal.round(4)); print("CALIBRATION", "PASS" if cal["gap"].abs().max() < 0.01 else "FAIL")
    print("batter-game sd", round(setup["game_sd"], 4), "batter-edge sd", round(setup["edge_sd"], 4), flush=True)
    jobs = [(i, 0.0, v) for v in VARIANCE_SCALES for i in range(SIMULATIONS)] + [(i, EFFECT, 1.0) for i in range(SIMULATIONS)]
    with ProcessPoolExecutor(3, initializer=start_worker, initargs=(path,)) as workers:
        s = pd.DataFrame([r for rows in workers.map(simulate, jobs) for r in rows])
    s.to_csv(ROOT / "outputs/tables/same_pa_simulation.csv", index=False)

    # Variance at which simulated data show the same day-to-day variance as real data
    null = s[s["true_effect"].eq(0)]
    one = null.drop_duplicates(["simulation", "variance_scale"])
    slope, start = np.polyfit(one["variance_scale"], one["measured_day_variance"], 1)
    real = setup["game_sd"]**2
    scale, scale_se = (real - start) / slope, setup["game_var_se"] / slope
    print(f"day-to-day sd: first estimate {real**0.5:.4f}, matched input {(real * scale)**0.5:.4f}, variance scale {scale:.3f} (se {scale_se:.3f})")

    rows = []
    for (sample, model, basis, measure), g in null.groupby(["sample", "model", "basis", "measure"]):
        X = np.column_stack([np.ones(len(g)), g["variance_scale"]])
        coef, rss = np.linalg.lstsq(X, g["estimate"], rcond=None)[:2]
        cov = np.linalg.inv(X.T @ X) * rss[0] / (len(g) - 2)
        at = lambda v: np.array([1, v]) @ coef
        x = np.array([1, scale])
        rows.append({"sample": sample, "model": model, "basis": basis, "measure": measure, "bias": at(scale),
                     "bias_se": np.sqrt(x @ cov @ x + (coef[1] * scale_se)**2),
                     "bias_sd_20_lower": at(scale * 0.64), "bias_sd_20_higher": at(scale * 1.44),
                     "bias_at_scale_1": at(1.0)})
    bias = pd.DataFrame(rows)
    bias.to_csv(ROOT / "outputs/tables/same_pa_bias.csv", index=False)
    print((bias.set_index(["sample", "model", "basis", "measure"]) * 100).round(3).to_string())
    pick = lambda f: f[f["sample"].eq("after_call") & f["model"].eq("count") & f["basis"].eq("probabilities")
                       & f["measure"].eq("fully_adjusted_diff")]
    corrected = pick(s[s["true_effect"].eq(EFFECT)])["estimate"].mean() - pick(bias)["bias_at_scale_1"].iloc[0]
    error = corrected - EFFECT
    print(f"corrected estimate at a true effect of +1 point: {corrected * 100:.3f}")
    print("SIMULATION", "PASS" if abs(error) < 0.001 else "FAIL", f"error {error * 100:.3f} points")


if __name__ == "__main__":
    main()
