import numpy as np
import pandas as pd
import statsmodels.api as sm

from missed_call_chase.model import clustered_rate, fit


def test_fit_matches_statsmodels_with_group_dummies():
    rng = np.random.default_rng(0)
    n = 600
    g = rng.integers(0, 20, n)
    X = pd.DataFrame({"a": rng.normal(size=n) + g / 10, "b": rng.integers(0, 2, n).astype(float)})
    y = (0.3 * X["a"] + 0.1 * X["b"] + g / 20 + rng.normal(size=n)).to_numpy()
    half = np.arange(n) < 300  # two blocks: groups are cluster-by-block, clusters span blocks
    beta, v = fit([(X[m], y[m], g[m], g[m]) for m in (half, ~half)])
    D = pd.get_dummies(pd.Series(g + 100 * half), dtype=float)
    ref = sm.OLS(y, pd.concat([X, D], axis=1)).fit()
    assert np.allclose(beta, ref.params[["a", "b"]])
    # Same sandwich without small-sample factors
    rob = ref.get_robustcov_results("cluster", groups=g, use_correction=False).cov_params()[:2, :2]
    assert np.allclose(v, rob * 20 / 19 * (n - 1) / (n - 2))


def test_clustered_rate_matches_statsmodels():
    y, g = np.array([1, 0, 1, 1, 0, 0, 1.0]), np.array([1, 1, 2, 2, 3, 3, 3])
    r, se = clustered_rate(y, g)
    ref = sm.OLS(y, np.ones(7)).fit(cov_type="cluster", cov_kwds={"groups": g, "use_correction": False})
    assert np.isclose(r, 4 / 7) and np.isclose(se, ref.bse[0] * np.sqrt(3 / 2))
