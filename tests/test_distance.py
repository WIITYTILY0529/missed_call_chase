import numpy as np
import pandas as pd
import pytest

from missed_call_chase.distance import DistanceContrast, along_edge, pair_with_distance
from missed_call_chase.same_pa import expose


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
