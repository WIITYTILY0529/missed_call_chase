"""Label pitches: zone margin, swing outcome, and close calls earlier in the plate appearance."""

import numpy as np
import pandas as pd

BALL_RADIUS_IN = 1.45
HALF_PLATE_IN = 8.5
MIN_BATTER_PITCHES = 100
CLOSE_MIN_IN, CLOSE_MAX_IN = 1.0, 3.0

PA = ["game_pk", "at_bat_number"]
SWING = {"swinging_strike", "swinging_strike_blocked", "foul", "foul_tip"}
TAKE = {"called_strike", "ball", "blocked_ball", "hit_by_pitch"}
# Not chase opportunities: bunts, pitchouts, intentional balls, and calls without a pitch
EXCLUDED = {
    "foul_bunt", "missed_bunt", "bunt_foul_tip", "pitchout", "swinging_pitchout", "foul_pitchout",
    "intent_ball", "automatic_ball", "automatic_strike",
}
EXCLUDED_TYPES = {"IN", "PO", "AB"}


def add_zone_margin(d):
    """Add `margin` (inches outside the zone edge; negative = inside) and `side` (nearest edge)."""
    x, z = d["plate_x"] * 12, d["plate_z"] * 12
    top = d.groupby("batter")["sz_top"].transform("mean") * 12
    bot = d.groupby("batter")["sz_bot"].transform("mean") * 12
    inside_x = np.where(d["stand"].eq("R"), -x, x)  # positive = towards the batter
    m = pd.DataFrame({
        "inside": inside_x - HALF_PLATE_IN - BALL_RADIUS_IN,
        "away": -inside_x - HALF_PLATE_IN - BALL_RADIUS_IN,
        "high": z - top - BALL_RADIUS_IN,
        "low": bot - BALL_RADIUS_IN - z,
    }, index=d.index)
    ok = m.notna().all(axis=1)
    d = d.assign(margin=m.max(axis=1).where(ok), side=None)
    d.loc[ok, "side"] = m[ok].idxmax(axis=1)
    return d


def add_swing(d):
    """Add `swing` (1/0) and `eligible` (False for bunts, pitchouts and pitches never thrown)."""
    desc = d["description"]
    in_play = desc.str.startswith("hit_into_play")
    unknown = set(desc[~in_play].unique()) - SWING - TAKE - EXCLUDED
    if unknown:
        raise ValueError(f"unknown descriptions: {unknown}")
    bunt_in_play = in_play & d["des"].fillna("").str.contains("bunt")
    return d.assign(
        swing=(in_play | desc.isin(SWING)).astype(int),
        eligible=~desc.isin(EXCLUDED) & ~bunt_in_play & ~d["pitch_type"].isin(EXCLUDED_TYPES),
    )


def add_prior_call(d):
    """Add `prior_strike` and `prior_ball`: "wrong", "correct" or missing for each pitch.

    Set only on pitches after the close call, in plate appearances with exactly one
    close call of that type. Needs `margin`.
    """
    d = d.sort_values([*PA, "pitch_number"], ignore_index=True)
    outside = d["margin"].between(CLOSE_MIN_IN, CLOSE_MAX_IN)
    inside = d["margin"].between(-CLOSE_MAX_IN, -CLOSE_MIN_IN)
    calls = {
        "prior_strike": (d["description"].eq("called_strike"), outside, inside),
        "prior_ball": (d["description"].isin(["ball", "blocked_ball"]), inside, outside),
    }
    keys = [d[k] for k in PA]
    for name, (called, wrong_loc, correct_loc) in calls.items():
        wrong, close = (called & wrong_loc).astype(int), (called & (wrong_loc | correct_loc)).astype(int)
        before = close.groupby(keys).cumsum() - close
        single = close.groupby(keys).transform("sum").eq(1) & before.eq(1)
        had_wrong = wrong.groupby(keys).transform("sum").eq(1)
        d[name] = np.select([single & had_wrong, single], ["wrong", "correct"], default="")
        d[name] = d[name].replace("", None)
    return d
