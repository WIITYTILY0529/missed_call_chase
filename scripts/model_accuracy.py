"""How well xSwing predicts swings in unseen games, and a worked example. Comparison pitches only."""

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, MARGIN_BINS, ROOT, SEASONS, SIDES
from missed_call_chase.labels import BALL_RADIUS_IN, HALF_PLATE_IN
from missed_call_chase.pitches import COMPARISON, analysed, load_all
from missed_call_chase.xswing import EDGES, GROUPS, SEED, STRIKES, XSwing

OUT, REPS = ROOT / "outputs/tables", 1000
PLAYERS, SEASON = {592450: "Aaron Judge", 514888: "Jose Altuve", 665742: "Juan Soto"}, 2024
EXAMPLE = {"count": "1-2", "edge": "away", "band": 3, "along": 2, "group": "breaking ball"}  # 3 to 4.5 inches away, mid-height


def main():
    d = analysed(load_all(ROOT, SEASONS))
    d = d[d["status"].eq(COMPARISON)].reset_index(drop=True)
    m = XSwing(d)
    y, e, batter = m.y, m.expected(), m.unit_batter[m.unit]
    nb = len(m.batters)
    w = np.vstack([np.ones(nb), np.random.default_rng(SEED).multinomial(nb, np.full(nb, 1 / nb), size=REPS)])
    n, s, sse = np.bincount(batter), np.bincount(batter, y), np.bincount(batter, (y - e)**2)
    rate = w @ s / (w @ n)
    r2 = 1 - (w @ sse) / (w @ n) / (rate * (1 - rate))
    error = pd.DataFrame({"count": np.array(COUNTS)[m.count], "season": d["season"], "edge": np.array(SIDES)[d["side_code"]],
                          "band": m.loc % 9, "actual": y, "expected": e, "unit": m.unit})
    worst = {k: error.groupby(k.split(" x "))[["actual", "expected"]].mean().diff(axis=1)["expected"].abs().max() for k in ("count", "count x season", "edge x band")}
    t = error.groupby("unit").agg(pitches=("actual", "size"), actual=("actual", "mean"), expected=("expected", "mean"))
    t = t[t["pitches"].ge(300)]
    g = pd.DataFrame({"group": np.floor(e * 100 + 0.5), "e": e, "y": y}).groupby("group").agg(n=("y", "size"), e=("e", "mean"), y=("y", "mean"))
    r2_groups = 1 - (g["n"] * (g["y"] - g["e"])**2).sum() / (g["n"] * (g["y"] - y.mean())**2).sum()
    rows = [("pitches", len(y)), ("mse", sse.sum() / len(y)), ("r2", r2[0]), ("r2_low", np.percentile(r2[1:], 2.5)), ("r2_high", np.percentile(r2[1:], 97.5)), ("r2 of 1% group averages", r2_groups),
            *((f"largest average error by {k}", v) for k, v in worst.items()), ("batter-seasons with 300+ pitches", len(t)),
            ("correlation of batter-season rates", t["actual"].corr(t["expected"])), ("average miss of batter-season rates", (t["actual"] - t["expected"]).abs().mean())]
    rows = pd.DataFrame(rows, columns=["measure", "value"])
    rows.to_csv(OUT / "xswing_accuracy.csv", index=False)
    print(rows.to_string(index=False))
    pd.DataFrame({"xswing": e, "swing": y.astype("int8")}).to_parquet(ROOT / "data/interim/xswing_predictions.parquet", index=False)
    bins = pd.cut(e, np.r_[-np.inf, np.arange(0.05, 0.85, 0.05), np.inf], labels=False)
    c = error.groupby(bins)[["expected", "actual"]].agg(["mean", "size"])
    c = pd.DataFrame({"pitches": c["actual", "size"], "expected": c["expected", "mean"], "actual": c["actual", "mean"]})
    c.to_csv(OUT / "xswing_calibration.csv", index=False)
    print(c.round(3).to_string())
    c = error.groupby(pd.Series(np.floor(e * 100 + 0.5).astype(int), name="rounded_xswing"))["actual"].agg(pitches="size", actual="mean")
    c.reset_index().to_csv(OUT / "xswing_calibration_1pt.csv", index=False)

    # Average xSwing by plate location, zone drawn 22 inches tall
    rel, margin, side = d["z_rel"].to_numpy(), d["margin"].to_numpy(), d["side_code"].to_numpy()
    z = pd.Series(np.select([side == 2, side == 3], [22 + margin + BALL_RADIUS_IN, -margin - BALL_RADIUS_IN], rel * 22))
    g = pd.DataFrame({"x": np.floor(d["x_in"] / 2) * 2 + 1, "z": np.floor(z / 2) * 2 + 1, "xswing": e}).groupby(["x", "z"])["xswing"].agg(["size", "mean"]).reset_index()
    g[g["size"].ge(200)].to_csv(OUT / "xswing_by_location.csv", index=False)

    # Worked example: every part measured against the average out-of-zone pitch of that season
    f = m.fit(m.free)
    here = d["season"].eq(SEASON).to_numpy()
    k = (EXAMPLE["count"] == error["count"]) & here & (d["side_code"] == SIDES.index(EXAMPLE["edge"])) & (error["band"] == EXAMPLE["band"]) \
        & (m.group == GROUPS.index(EXAMPLE["group"])) & (m.region % 5 == EXAMPLE["along"])
    k = np.flatnonzero(k)
    by = lambda name: m.X[:, m.part == name] @ f["beta"][m.part == name]
    league = {"count": by("count"), "location": by("location") + f["region"][m.region], "pitch group": by("pitch group") + f["group"][m.by_group]}
    average = y[here].mean()
    rows = []
    for player, name in PLAYERS.items():
        b, u = np.searchsorted(m.batters, player), m.unit_batter * 10000 + m.seasons[m.unit_season]
        unit, own, j = np.flatnonzero(u == b * 10000 + SEASON)[0], f["own"][b], k[0]
        parts = {k_: v[j] - v[here].mean() for k_, v in league.items()}
        strikes, edge = own[:3] @ STRIKES, own[3:] @ EDGES
        parts |= {"own strikes": strikes[m.category[j]] - strikes[m.category[here]].mean(), "own edge": edge[m.category[j]] - edge[m.category[here]].mean()}
        total = m.league(f, [j])[0] + m.own(f)[unit, m.category[j]]
        rows.append({"batter": name, "season": SEASON, "league average": average, "batter's level": total - sum(parts.values()) - average, **parts, "xswing": total,
                     "pitches he saw": int((m.unit[k] == unit).sum())})
    rows = pd.DataFrame(rows)
    rows.to_csv(OUT / "xswing_example.csv", index=False)
    print("league pitches like the example:", len(k), "swing rate", y[k].mean().round(3))
    print((rows.set_index("batter").drop(columns=["season", "pitches he saw"]) * 100).round(1).T.to_string()); print(rows["pitches he saw"].tolist())
    assert np.ptp([m.league(f, k)]) < 1e-9


if __name__ == "__main__":
    main()
