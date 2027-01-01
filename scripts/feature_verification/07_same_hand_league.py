"""Feature 07, same-handedness: the same batter against each pitcher hand, league average. Check A.

Design: docs/FEATURE_VERIFICATION.md.
"""

import argparse
import importlib

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SIDES
from missed_call_chase.distance import along_edge
from pitch_groups import NAMES

speed = importlib.import_module("06_speed")
codes, Absorb, slopes = speed.codes, speed.Absorb, speed.slopes
OUT = ROOT / "outputs/tables/feature_verification/07_same_hand"


def controls(a, d):
    """Batter-season and side; then everything else held equal."""
    batter, count, season = codes(a["batter"]), a["balls"] * 3 + a["strikes"], a["season"] - 2015
    loc = a["side_code"] * 9 + np.digitize(a["margin"], MARGIN_BINS[1:-1], right=True)
    own = codes(batter, season, a["stand"])
    return own, [codes(batter, a["side_code"]), codes(batter, a["strikes"]), codes(count, season), codes(count, loc, along_edge(d)),
                 codes(a["group"], loc), codes(a["fouls"])]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pitches", required=True, help="Statcast archive root")
    OUT.mkdir(parents=True, exist_ok=True)
    d = speed.with_pitcher(parser.parse_args().pitches)
    a = {c: d[c].to_numpy() for c in d}
    own, rest = controls(a, d)
    pitcher, batter = codes(a["pitcher"]), codes(a["batter"])
    clusters = [(pitcher, 1), (batter, 1), (codes(pitcher, batter), -1)]
    cell = (a["stand"] * 3 + a["group"]) * 4 + a["side_code"]  # batting side (L, R) x pitch group x edge
    X = np.column_stack([a["same_hand"] * (cell == c) for c in range(24)]).astype(float)
    y = a["swing"].astype(float)
    rows = []

    def add(step, r, label, columns):
        """Gap for left- and right-handed sides over the chosen cells, and their plain average."""
        other = [c for c in range(24) if c not in columns]
        Z = np.column_stack([r[:, 1 + np.array([c for c in columns if c < 12])].sum(1), r[:, 1 + np.array([c for c in columns if c >= 12])].sum(1)]
                            + ([r[:, 1 + np.array(other)]] if other else []))
        y_, inv = r[:, 0], np.linalg.inv(Z.T @ Z)
        b = inv @ (Z.T @ y_)
        e, V = y_ - Z @ b, 0
        for c, sign in clusters:
            s = np.column_stack([np.bincount(c, Z[:, j] * e) for j in range(Z.shape[1])])
            V = V + sign * len(s) / (len(s) - 1) * s.T @ s
        V = inv @ V @ inv
        for who, w in (("left-handed side", [1, 0]), ("right-handed side", [0, 1]), ("average", [0.5, 0.5])):
            w = np.r_[w, np.zeros(len(other))]
            v, se = w @ b, np.sqrt(w @ V @ w)
            rows.append({"step": step, "pitches": label, "batters": who, "points": v * 100, "low": (v - 1.96 * se) * 100, "high": (v + 1.96 * se) * 100})

    Y, everything = np.column_stack([y, X]), list(range(24))
    for step, c in (("raw", [a["stand"]]), ("same batter", [own]), ("same batter, all else equal", [own, *rest])):
        r = Absorb(c)(Y)
        add(step, r, "all", everything)
    for g in range(3):
        add(step, r, NAMES[g], [c for c in everything if c // 4 % 3 == g])
        for e in range(4):
            add(step, r, f"{NAMES[g]}, {SIDES[e]}", [c for c in everything if c // 4 % 3 == g and c % 4 == e])
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "A_same_batter_gap.csv", index=False)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
