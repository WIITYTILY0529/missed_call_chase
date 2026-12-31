import numpy as np
import pandas as pd

from missed_call_chase.two_stage import TwoStage


def sample(n=6000, effect=0.0, seed=1):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"batter": rng.integers(1, 41, n), "season": rng.integers(2015, 2017, n),
                      "game_pk": rng.integers(1, 200, n)})
    two, x, wrong = rng.integers(0, 2, n), rng.normal(size=n), rng.random(n) < 0.3
    X = pd.DataFrame({"0-2": two.astype(float), "x": x})
    p = 0.3 + 0.1 * two + 0.05 * x + d["batter"] / 400 + effect * wrong
    return d, X, wrong, (rng.random(n) < p).astype(int).to_numpy()


def test_weights_match_repeating_batters_and_sums_match_pitches():
    d, X, wrong, y = sample()
    m = TwoStage(d, X, wrong).set_swings(y)
    r = y - m.expected()
    assert np.isclose(m.estimate()["all"]["fully_adjusted_diff"], r[wrong].mean() - r[~wrong].mean())
    # The coefficient equals least squares with batter-season dummies on the training pitches
    train = ~wrong & (m.fold != 0)
    D = pd.get_dummies(pd.Series(m.unit[train]), dtype=float).to_numpy()
    ref = np.linalg.lstsq(np.column_stack([X[train], D]), y[train], rcond=None)[0][:2]
    assert np.allclose(m.fit_fold(0, np.ones(m.nb))[0], ref, atol=1e-6)
    # Weight 2 on everyone changes nothing about the coefficients
    assert np.allclose(m.fit_fold(0, np.full(m.nb, 2.0))[0], ref, atol=1e-6)


def test_wrong_pitches_do_not_change_the_expected_values():
    d, X, wrong, y = sample()
    a = TwoStage(d, X, wrong).set_swings(y).expected()
    y2 = np.where(wrong, 1 - y, y)
    assert np.allclose(a, TwoStage(d, X, wrong).set_swings(y2).expected())


def test_recovers_a_large_effect():
    d, X, wrong, y = sample(60000, effect=0.10)
    assert abs(TwoStage(d, X, wrong).set_swings(y).estimate()["all"]["fully_adjusted_diff"] - 0.10) < 0.015
