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
    """Add `margin` (inches outside the zone; negative = inside), `side` (edge missed by most) and position.

    `x_in`: inches from the middle of the plate, positive towards the batter. `z_in`: height in inches.
    `z_rel`: height as a share of the zone (0 = bottom, 1 = top).
    """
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
    d = d.assign(margin=m.max(axis=1).where(ok), side=None, x_in=inside_x, z_in=z, z_rel=(z - bot) / (top - bot))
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
    """Label pitches by the first close call in the plate appearance. Needs `margin`.

    `prior_strike`, `prior_ball`: "wrong" or "correct" on pitches after the first close call of
    that type, up to and including the second. Later calls never change an earlier label.
    `later_strike`: type of the first close called strike, on the pitches before it (placebo).
    `far_strike_before`: an earlier called strike missed by more than CLOSE_MAX_IN.
    """
    d = d.sort_values([*PA, "pitch_number"], ignore_index=True)
    strike, ball = d["description"].eq("called_strike"), d["description"].isin(["ball", "blocked_ball"])
    outside = d["margin"].between(CLOSE_MIN_IN, CLOSE_MAX_IN)
    inside = d["margin"].between(-CLOSE_MAX_IN, -CLOSE_MIN_IN)
    keys = [d[k] for k in PA]

    def before(flag):
        flag = flag.astype(int)
        return flag.groupby(keys).cumsum() - flag

    def label(wrong, close):
        n = before(close)
        first_wrong = (wrong & n.eq(0)).groupby(keys).transform("any")
        kind = pd.Series(np.where(first_wrong, "wrong", "correct"), d.index, dtype=object)
        has_call = close.groupby(keys).transform("any")
        return kind.where(n.eq(1)), kind.where(n.eq(0) & ~close & has_call)

    d["prior_strike"], d["later_strike"] = label(strike & outside, strike & (outside | inside))
    d["prior_ball"], _ = label(ball & inside, ball & (outside | inside))
    d["far_strike_before"] = before(strike & d["margin"].gt(CLOSE_MAX_IN)).gt(0)
    return d
