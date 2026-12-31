import numpy as np
import pandas as pd
import pytest

from missed_call_chase.labels import add_prior_call, add_swing, add_zone_margin


def pa(*pitches, at_bat=1):
    """Pitches as (description, margin)."""
    return pd.DataFrame({
        "game_pk": 1, "at_bat_number": at_bat, "pitch_number": range(1, len(pitches) + 1),
        "description": [p[0] for p in pitches], "margin": [p[1] for p in pitches],
    })


def test_margin_uses_season_average_zone_and_ball_radius():
    d = pd.DataFrame({
        "batter": 1, "stand": ["R", "R", "L", "R", "R"], "sz_top": [3.4, 3.6, 3.5, 3.5, 3.5], "sz_bot": 1.5,
        "plate_x": [0, 1.0, 1.0, 0, np.nan], "plate_z": [2.5, 2.5, 2.5, 4.0, 2.5],
    })
    m = add_zone_margin(d)
    assert m["margin"][:4].tolist() == pytest.approx([-9.95, 12 - 9.95, 12 - 9.95, 48 - 42 - 1.45])
    assert m["side"][1:4].tolist() == ["away", "inside", "high"]
    assert np.isnan(m["margin"][4]) and m["side"][4] is None


def test_swing_and_exclusions():
    desc = ["foul", "ball", "hit_into_play", "hit_into_play", "foul_bunt", "intent_ball", "foul_tip", "hit_by_pitch"]
    d = pd.DataFrame({"description": desc, "pitch_type": "FF",
                      "des": [None, None, "singles on a line drive", "out on a sacrifice bunt", None, None, None, None]})
    r = add_swing(d)
    assert r["swing"][[0, 1, 2, 6, 7]].tolist() == [1, 0, 1, 1, 0]
    assert r["eligible"].tolist() == [True, True, True, False, False, False, True, True]
    with pytest.raises(ValueError):
        add_swing(d.assign(description="new_label"))


def test_prior_call_marks_only_later_pitches():
    d = pa(("ball", 9), ("called_strike", 2), ("ball", 5), ("foul", 1))
    assert add_prior_call(d)["prior_strike"].fillna("").tolist() == ["", "", "wrong", "wrong"]
    d = pa(("called_strike", -2), ("ball", 5))
    assert add_prior_call(d)["prior_strike"].fillna("").tolist() == ["", "correct"]
    d = pa(("blocked_ball", -2), ("foul", 5))
    assert add_prior_call(d)["prior_ball"].fillna("").tolist() == ["", "wrong"]


def test_labels_never_depend_on_later_pitches():
    d = pa(("ball", 5), ("called_strike", 2), ("foul", 5), ("called_strike", 1.5), ("foul", 5))
    r = add_prior_call(d)
    assert r["prior_strike"].fillna("").tolist() == ["", "", "wrong", "wrong", ""]
    assert r["later_strike"].fillna("").tolist() == ["wrong", "", "", "", ""]
    for n in range(1, 6):
        assert add_prior_call(d.head(n))["prior_strike"].fillna("").tolist() == r["prior_strike"].fillna("").tolist()[:n]


def test_far_miss_and_plate_appearance_boundary():
    d = pa(("called_strike", 0.5), ("called_strike", 4), ("foul", 5))
    r = add_prior_call(d)
    assert r["prior_strike"].isna().all() and r["far_strike_before"].tolist() == [False, False, True]
    d = pd.concat([pa(("called_strike", 2)), pa(("foul", 5), at_bat=2)])
    assert add_prior_call(d)["prior_strike"].isna().all()
