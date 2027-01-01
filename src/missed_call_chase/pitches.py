"""Every pitch with codes and exposure to earlier wrong calls in the same plate appearance."""

import numpy as np
import pandas as pd

from missed_call_chase.design import SIDES, TYPES

WRONG_MIN_IN = 1.0
COMPARISON, OTHER_EDGE, SAME_EDGE = 0, 1, 2


def expose(d):
    """Add exposure to earlier wrong calls. Rows must be every pitch, sorted within plate appearance.

    `status`: COMPARISON, OTHER_EDGE or SAME_EDGE (a wrong call already happened, and whether at this
    pitch's edge), or -1 if the only earlier wrong calls missed by WRONG_MIN_IN or less.
    `before_wrong`: 1 if the first wrong call comes later in the plate appearance, 0 if there is none,
    -1 for the first wrongly called pitch itself and everything after it.
    """
    pa = d["pa"].to_numpy()
    start = np.flatnonzero(np.r_[True, pa[1:] != pa[:-1]])
    row_pa = np.repeat(np.arange(len(start)), np.diff(np.r_[start, len(d)]))

    def before(flag):
        c = np.cumsum(flag) - flag
        return c - c[start][row_pa]

    called, m, side = d["called_strike"].to_numpy(bool), d["margin"].to_numpy(float), d["side_code"].to_numpy()
    wrong = called & (m > WRONG_MIN_IN)
    n = before(wrong.astype(int))
    small = before((called & (m > 0) & (m <= WRONG_MIN_IN)).astype(int))
    same = np.zeros(len(d), bool)
    for s in range(len(SIDES)):
        same |= (side == s) & (before((wrong & (side == s)).astype(int)) > 0)
    status = np.where(n > 0, np.where(same, SAME_EDGE, OTHER_EDGE), np.where(small > 0, -1, COMPARISON))
    any_wrong = np.bincount(row_pa, wrong)[row_pa] > 0
    return d.assign(status=status, before_wrong=np.where((n > 0) | wrong, -1, any_wrong.astype(int)))


def load_all(root, seasons):
    """Every regular-season pitch with numeric codes and exposure labels."""
    parts = []
    for s in seasons:
        d = pd.read_parquet(root / f"data/interim/pitches_{s}.parquet", columns=[
            "game_pk", "at_bat_number", "pitch_number", "batter", "stand", "p_throws", "balls", "strikes",
            "pitch_type", "release_speed", "margin", "side", "x_in", "z_in", "z_rel", "called_strike", "swing",
            "eligible"])
        kind = d["pitch_type"].where(d["pitch_type"].isin(TYPES), "other")
        parts.append(pd.DataFrame({
            "game_pk": d["game_pk"].astype("int64"), "batter": d["batter"].astype("int64"), "season": s,
            "pa": d["game_pk"].astype("int64") * 1000 + d["at_bat_number"].astype("int64"),
            "pitch_number": d["pitch_number"].astype(int), "balls": d["balls"].astype(int),
            "strikes": d["strikes"].astype(int), "type_code": pd.Categorical(kind, TYPES).codes.astype(int),
            "side_code": pd.Categorical(d["side"], SIDES).codes.astype(int),
            "release_speed": d["release_speed"].astype(float), "margin": d["margin"].astype(float),
            "x_in": d["x_in"].astype(float), "z_in": d["z_in"].astype(float), "z_rel": d["z_rel"].astype(float),
            "stand": d["stand"].eq("R").astype(int), "throws": d["p_throws"].eq("R").astype(int),
            "same_hand": d["stand"].eq(d["p_throws"]).astype(int), "called_strike": d["called_strike"].astype(bool),
            "swing": d["swing"].astype(int), "eligible": d["eligible"].astype(bool),
        }))
    d = pd.concat(parts, ignore_index=True).sort_values(["pa", "pitch_number"], ignore_index=True)
    return expose(d)


def analysed(d):
    """Rows that can enter the test: out-of-zone, eligible, with a speed."""
    return d[d["margin"].gt(0) & d["eligible"] & d["release_speed"].notna()].reset_index(drop=True)
