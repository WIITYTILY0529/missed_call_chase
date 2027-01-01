import numpy as np
import pandas as pd

from missed_call_chase.pitches import expose


def pitches(*rows, pa=1):
    """(called strike?, margin, side code) for each pitch."""
    return pd.DataFrame(rows, columns=["called_strike", "margin", "side_code"]).assign(pa=pa)


def test_users_example_pitches_after_the_wrong_call_until_the_pa_ends():
    # Pitch 2 is the wrong call: pitches 3 to n are exposed, the next plate appearance is not
    d = pd.concat([pitches((0, 5, 0), (1, 2, 1), (0, 4, 1), (0, 3, 2)), pitches((0, 3, 1), pa=2)], ignore_index=True)
    r = expose(d)
    assert r["status"].tolist() == [0, 0, 2, 1, 0]
    assert r["before_wrong"].tolist() == [1, -1, -1, -1, 0]


def test_one_inch_minimum_and_no_maximum():
    assert expose(pitches((1, 1.0, 1), (0, 3, 1)))["status"].tolist() == [0, -1]
    assert expose(pitches((1, 0.5, 1), (1, 9, 1), (0, 3, 1)))["status"].tolist() == [0, -1, 2]
    assert expose(pitches((1, -2, 1), (0, 3, 1)))["status"].tolist() == [0, 0]
    assert expose(pitches((1, np.nan, -1), (0, 3, 1)))["status"].tolist() == [0, 0]
