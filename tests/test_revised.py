import numpy as np
import pandas as pd
import pytest

from missed_call_chase.revised import EDGES, STRIKES, CountModel, batter_effects, expected_swing, units_and_folds

N = 60000


@pytest.fixture(scope="module")
def world():
    """Pitches with known batter levels, strike and edge responses and count effects that change by season."""
    rng = np.random.default_rng(5)
    d = pd.DataFrame({
        "batter": rng.integers(1, 31, N), "season": rng.integers(2015, 2017, N), "balls": rng.integers(0, 4, N),
        "strikes": rng.integers(0, 3, N), "side_code": rng.integers(0, 4, N), "type_code": rng.integers(0, 12, N),
        "margin": rng.uniform(0.1, 20, N), "z_rel": rng.uniform(-0.3, 1.3, N), "x_in": rng.uniform(-15, 15, N)})
    d["game_pk"] = d["season"] * 1000 + rng.integers(0, 300, N)
    d["status"] = (rng.random(N) < 0.1).astype(int)
    edge, level = rng.normal(0, 0.06, (31, 4)), rng.normal(0, 0.05, 31)
    d["p"] = (0.35 + level[d["batter"]] + edge[d["batter"], d["side_code"]] + 0.1 * (d["strikes"] == 2) * (d["season"] - 2014)
              - 0.01 * d["margin"] + 0.03 * d["status"])
    d["swing"] = (rng.random(N) < d["p"]).astype(int)
    return d, edge


def test_full_model_recovers_probabilities_and_the_added_effect(world):
    d, _ = world
    e = expected_swing(d)
    free = d["status"].eq(0)
    # Single regions hold about 25 pitches here, so averages are checked: chance alone gives 0.003 and 0.021
    error = (d["p"] - e)[free]
    assert error.groupby([d["season"], d["strikes"]]).mean().abs().max() < 0.012
    assert np.sqrt((error.groupby([d["batter"], d["side_code"]]).mean()**2).mean()) < 0.025
    assert abs((d["p"] - e)[~free].mean() - (d["p"] - e)[free].mean() - 0.03) < 0.004


def test_prediction_ignores_its_own_game_and_swings_after_wrong_calls(world):
    d, _ = world
    fold = units_and_folds(d)[5]
    changed = d.assign(swing=np.where((fold == 2) | d["status"].gt(0), 1 - d["swing"], d["swing"]))
    a, b = expected_swing(d), expected_swing(changed)
    assert np.allclose(a[fold == 2], b[fold == 2])
    assert not np.allclose(a[fold == 1], b[fold == 1])


def test_batter_edge_responses_are_recovered():
    rng = np.random.default_rng(1)
    edge = rng.normal(0, 0.08, (200, 4))
    edge -= edge.mean(1, keepdims=True)
    n = np.full((200, 12), 400.0)
    s = n * 0.3 + n * (edge @ EDGES) + rng.normal(0, np.sqrt(400 * 0.2), (200, 12))
    a, u = batter_effects(n, s, np.arange(200), np.zeros(200, int), 0.2, np.vstack([STRIKES, EDGES]), np.ones(200))
    got = u[:, 3:] - u[:, 3:].mean(1, keepdims=True)
    assert np.corrcoef(got.ravel(), edge.ravel())[0, 1] > 0.97
    assert abs(a.mean() + u[:, :3].mean() + u[:, 3:].mean() - 0.3) < 0.005


def test_count_model_matches_pitch_level_averages(world):
    d, _ = world
    m = CountModel(d, d["status"]).set_swings(d["swing"])
    r, rest, hit = m.estimate(), d["swing"] - m.expected(), d["status"].gt(0)
    assert np.isclose(r["all"]["own_average_diff"], rest[hit].mean() - rest[~hit].mean())
    game = rest[~hit].groupby(d["game_pk"]).mean()
    assert np.isclose(r["all"]["same_game_diff"], (rest - d["game_pk"].map(game))[hit].mean())
    one = d["season"].eq(2016)
    assert np.isclose(r[2016]["own_average_diff"], rest[hit & one].mean() - rest[~hit & one].mean())


def test_batter_weights_equal_repeating_the_batter(world):
    d = world[0][["batter", "season", "balls", "strikes", "game_pk", "status", "swing"]]
    w = np.ones(30)
    w[4] = 2
    a = CountModel(d, d["status"]).set_swings(d["swing"]).estimate(w)["all"]
    twice = pd.concat([d, d[d["batter"].eq(5)].assign(batter=99)], ignore_index=True)
    b = CountModel(twice, twice["status"]).set_swings(twice["swing"]).estimate()["all"]
    assert np.isclose(a["own_average_diff"], b["own_average_diff"]) and np.isclose(a["same_game_diff"], b["same_game_diff"])
