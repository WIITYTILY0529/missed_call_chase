"""Linear probability model with absorbed groups and clustered standard errors."""

import numpy as np
import pandas as pd


def demean(a, codes):
    n = np.bincount(codes)
    a = np.asarray(a, float)
    if a.ndim == 1:
        return a - (np.bincount(codes, a) / n)[codes]
    return np.column_stack([demean(a[:, j], codes) for j in range(a.shape[1])])


def fit(blocks):
    """Fit one common set of coefficients to blocks of (X, y, group, cluster).

    X is a DataFrame. Groups are absorbed and must nest in clusters; a cluster may span blocks.
    Returns coefficients and their clustered covariance matrix.
    """
    data = []
    for X, y, group, cluster in blocks:
        codes = pd.factorize(group)[0]
        data.append((demean(X.to_numpy(float), codes), demean(y, codes), np.asarray(cluster)))
    names = blocks[0][0].columns
    xtx = sum(x.T @ x for x, _, _ in data)
    used = np.diag(xtx) > 1e-9
    bread = np.linalg.inv(xtx[np.ix_(used, used)])
    beta = bread @ sum(x[:, used].T @ y for x, y, _ in data)
    scores = pd.concat([
        pd.DataFrame(x[:, used] * (y - x[:, used] @ beta)[:, None]).groupby(c).sum() for x, y, c in data
    ])
    scores = scores.groupby(level=0).sum().to_numpy()
    n, g, k = sum(len(y) for _, y, _ in data), len(scores), used.sum()
    v = bread @ (scores.T @ scores) @ bread * g / (g - 1) * (n - 1) / (n - k)
    return pd.Series(beta, names[used]), pd.DataFrame(v, names[used], names[used])


def clustered_rate(y, cluster):
    """Mean of y with its cluster-robust standard error."""
    y = np.asarray(y, float)
    r = y.mean()
    s = pd.Series(y - r).groupby(np.asarray(cluster)).sum()
    g = len(s)
    return r, np.sqrt((s**2).sum() * g / (g - 1)) / len(y)
