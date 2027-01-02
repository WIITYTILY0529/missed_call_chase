import numpy as np
import pandas as pd
import pytest

from missed_call_chase.comparisons import (ALONG, FIRST_PITCH_GROUPS, SLOPE, DistanceContrast, EdgeContrast, FirstPitchContrast, along_edge,
                                           find_events, pair, pair_with_distance)
from missed_call_chase.pitches import expose


def test_events_and_later_pitches():
    # Take 2 in away (ball), take 2 in away (wrong strike), chase low, take 5 in away
    d = expose(pd.DataFrame({
        "pa": 1, "pitch_number": [1, 2, 3, 4], "margin": [2.0, 2.0, 3.0, 5.0], "side_code": [1, 1, 3, 1],
        "called_strike": [0, 1, 0, 0], "swing": [0, 0, 1, 0], "eligible": True, "batter": 7}))
    e = find_events(d)
    assert e["event_pitch"].tolist() == [1, 2] and e["wrong"].tolist() == [0, 1]  # nothing after the wrong call
    p = pair(e, d, ["batter"])
    assert p[["event_pitch", "pitch_number", "same"]].to_numpy().tolist() == [[1, 2, 1], [1, 3, 0], [1, 4, 1], [2, 3, 0], [2, 4, 1]]


def test_contrast_compares_within_cells():
    # Cell 0: wrong 1.0, ball 0.5. Cell 1: wrong 0.2, ball 0.0. Three wrong pitches in cell 0, one in cell 1
    p = pd.DataFrame({"batter": 1, "cell": [0, 0, 0, 0, 1, 1, 1, 1], "wrong": [1, 1, 1, 0, 1, 0, 0, 0], "same": 1})
    r = EdgeContrast(p, np.array([1])).set_values([1, 1, 1, 0.5, 0.2, 0, 0, 0]).estimate()
    assert r["same_edge_diff"] == pytest.approx(0.75 * 0.5 + 0.25 * 0.2) and r["all_later_diff"] == r["same_edge_diff"]


def test_distance_bands_and_position():
    # Wrong call 11 inches away at mid height; later pitches 2 inches and 20 inches from it
    d = expose(pd.DataFrame({
        "pa": 1, "pitch_number": [1, 2, 3], "margin": [1.05, 3.05, 4.0], "side_code": [1, 1, 3],
        "x_in": [-11.0, -13.0, 1.0], "z_in": [30.0, 30.0, 14.0], "z_rel": [0.5, 0.5, -0.2],
        "called_strike": [1, 0, 0], "swing": [0, 1, 1], "eligible": True, "batter": 7}))
    p = pair_with_distance(d, d, ["batter"])
    assert p["distance"].tolist() == pytest.approx([2, 20]) and p["band"].tolist() == [0, 3]
    assert p["same"].tolist() == [1, 0] and p["wrong"].tolist() == [1, 1]
    assert along_edge(d).tolist() == [2, 2, 2]


def test_contrast_by_band():
    p = pd.DataFrame({"batter": 1, "cell": 0, "wrong": [1, 0, 1, 0], "same": [1, 1, 0, 0], "band": [0, 0, 3, 3]})
    r = DistanceContrast(p, np.array([1])).set_values([0.5, 0.2, 0.3, 0.2])
    # Bands with no pitches are not defined
    with np.errstate(all="ignore"):
        r = r.estimate()
    assert r["any", "0-3", "diff"] == pytest.approx(0.3) and r["any", "0-3 minus 12+", "diff"] == pytest.approx(0.2)


def test_first_pitch_contrast_recovers_effects_by_distance():
    rows = []
    for g in range(7):  # margin bins; the last two are joined
        for wrong in (0, 1):
            for batter in (1, 2):
                effect = 0.02 * (min(g, 5) + 1) * wrong
                rows += [{"batter": batter, "cell": g * ALONG, "wrong": wrong, "band": band, "event_margin": 1.0 + min(g, 5),
                          "rest": 0.1 * g + effect * (2 if band == 0 else 1)} for band in (0, 3)]
    p = pd.DataFrame(rows)
    r = FirstPitchContrast(p, np.array([1, 2]), "rest").estimate()
    for g, name in enumerate(FIRST_PITCH_GROUPS):
        assert np.isclose(r["within 3 in", name, "diff"], 0.04 * (g + 1))
        assert np.isclose(r["all later", name, "diff"], 0.03 * (g + 1))
    assert np.isclose(r["within 3 in", SLOPE, "diff"], 0.04)
