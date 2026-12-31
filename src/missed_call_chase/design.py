"""Out-of-zone pitches by season and the control variables shared by the count checks."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SEASONS = range(2015, 2026)
COUNTS = [f"{b}-{s}" for b in range(4) for s in range(3)]
TYPES = ["FF", "SI", "FC", "SL", "ST", "SV", "CU", "KC", "CH", "FS", "KN", "other"]
SIDES = ["inside", "away", "high", "low"]
MARGIN_BINS = [0, 1, 2, 3, 4.5, 6, 9, 12, 18, np.inf]


def load(season):
    d = pd.read_parquet(ROOT / f"data/interim/pitches_{season}.parquet")
    d = d[d["margin"].gt(0) & d["eligible"]].reset_index(drop=True)
    d["count"] = d["balls"].astype(int).astype(str) + "-" + d["strikes"].astype(int).astype(str)
    if not d["count"].isin(COUNTS).all():
        raise ValueError(f"unexpected count in {season}")
    return d[d["release_speed"].notna()].reset_index(drop=True).assign(season=season)


def dummies(values, levels):
    """0/1 columns for every level but the first."""
    return pd.get_dummies(pd.Categorical(values, levels), dtype=float).iloc[:, 1:]


def design(d, counts=COUNTS):
    """Control variables; the first of `counts` is the reference count."""
    distance = pd.cut(d["margin"], MARGIN_BINS, labels=False).astype(str)
    cells = [f"{s}{i}" for s in SIDES for i in range(len(MARGIN_BINS) - 1)]
    kind = d["pitch_type"].where(d["pitch_type"].isin(TYPES), "other")
    speed = (d["release_speed"] - 90) / 10
    return pd.concat([
        dummies(d["count"], counts), dummies(d["side"].astype(str) + distance, cells), dummies(kind, TYPES),
        pd.DataFrame({"speed": speed, "speed2": speed**2, "same_hand": d["stand"].eq(d["p_throws"]).astype(float)}),
    ], axis=1)


def call_design(d):
    """Controls for the wrong-call test: `design` plus extra two-strike fouls.

    Balls plus strikes fix the pitch number except for fouls with two strikes.
    """
    counts = [c for c in COUNTS if d["count"].eq(c).any()]
    extra = (d["pitch_number"] - 1 - d["balls"] - d["strikes"]).clip(0, 3).astype(int)
    X = pd.concat([design(d, counts), dummies(extra, range(4)).add_prefix("fouls")], axis=1)
    return X.loc[:, X.any()]


def call_sample(group):
    """Out-of-zone pitches labelled by `group` (prior_strike or later_strike), without earlier far misses."""
    d = pd.concat([load(s) for s in SEASONS], ignore_index=True)
    return d[d[group].notna() & ~d["far_strike_before"]].reset_index(drop=True)
