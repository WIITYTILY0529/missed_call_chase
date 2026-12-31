import numpy as np
import pandas as pd

from missed_call_chase.same_pa import SamePA, controls, expose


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


def test_estimates_match_pitch_level_averages():
    rng = np.random.default_rng(3)
    n = 20000
    d = pd.DataFrame({
        "batter": rng.integers(1, 41, n), "season": 2015, "game_pk": rng.integers(1, 150, n),
        "balls": rng.integers(0, 4, n), "strikes": rng.integers(0, 3, n), "side_code": rng.integers(0, 4, n),
        "type_code": rng.integers(0, 12, n), "margin": rng.uniform(0.1, 25, n), "release_speed": rng.normal(90, 5, n),
        "same_hand": rng.integers(0, 2, n),
    })
    d["pitch_number"] = d["balls"] + d["strikes"] + 1 + rng.integers(0, 5, n)
    status = rng.choice(3, n, p=[0.7, 0.2, 0.1])
    y = rng.random(n) < 0.2 + 0.1 * (d["strikes"] == 2)
    m = SamePA(d, status).set_swings(y)
    r, e = m.estimate()["all"], pd.Series(y - m.expected())
    assert np.isclose(r["fully_adjusted_diff"], e[status > 0].mean() - e[status == 0].mean())
    assert np.isclose(r["same_edge_diff"], e[status == 2].mean() - e[status == 1].mean())
    game_mean = e[status == 0].groupby(d["game_pk"]).mean()
    assert np.isclose(r["same_game_diff"], (e - d["game_pk"].map(game_mean))[status > 0].mean())
    X, names = controls(d)
    assert X.shape == (n, len(names)) and X[:, names.index("0-2")].sum() == ((d.balls == 0) & (d.strikes == 2)).sum()
