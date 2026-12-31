import numpy as np
import pandas as pd
import pytest

from missed_call_chase.same_pa import expose
from missed_call_chase.same_take import Contrast, find_events, pair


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
    r = Contrast(p, np.array([1])).set_values([1, 1, 1, 0.5, 0.2, 0, 0, 0]).estimate()
    assert r["same_edge_diff"] == pytest.approx(0.75 * 0.5 + 0.25 * 0.2) and r["all_later_diff"] == r["same_edge_diff"]
