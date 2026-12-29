"""Choose a pair for a *known* cloud of reference stresses.

The target deck's dynamic values are never inputs to this design search.
This is a post hoc comparison, not a chronological forecast.
"""

import numpy as np
from scipy.spatial import ConvexHull


def gauge_lower(train, cloud):
    """Maximum gauge of the target cloud in the symmetric calibration hull.

    This is exact for unrestricted linear combinations, and is a lower bound
    for any one fixed set of two anchors. Return a supporting plane certificate.
    """
    A = np.asarray(train, float)
    X = np.asarray(cloud, float)
    S = np.concatenate((A, -A))
    H = ConvexHull(S)
    eq = H.equations
    d = eq[:, :2] / (-eq[:, 2:])
    z = X @ d.T
    k, j = np.unravel_index(z.argmax(), z.shape)
    dual = d[j]
    edge = H.simplices[j]
    p = np.linalg.solve(S[edge].T, X[k])
    if (
        np.max(np.abs(A @ dual)) > 1.0 + 1.0e-8
        or p.min() < -1.0e-8
        or abs(p.sum() - z[k, j]) > 1.0e-8
    ):
        raise ArithmeticError("support witness mismatch")
    return dict(
        gauge=z[k, j],
        extreme_index=int(k),
        dual_1=dual[0],
        dual_2=dual[1],
        edge_1=int(edge[0] % len(A)),
        edge_2=int(edge[1] % len(A)),
        edge_1_weight=p[0] * (1 if edge[0] < len(A) else -1),
        edge_2_weight=p[1] * (1 if edge[1] < len(A) else -1),
    )


def minimax_pair(train, targets):
    """Exact finite search (up to roundoff), including interior anchors.

    In R^2 the sum of absolute interpolation coefficients is a convex
    function of the query. It suffices to check target hull vertices.
    """
    A = np.asarray(train, float)
    X = np.asarray(targets, float)
    if any(y.ndim != 2 or y.shape[1] != 2 or not np.all(np.isfinite(y)) for y in [A, X]):
        raise ValueError("finite N by 2 coordinates required")
    if min(np.linalg.matrix_rank(A), np.linalg.matrix_rank(X)) < 2:
        raise ValueError("rank")
    # Pair denominators, and numerators for all target vertices.
    ids = ConvexHull(np.concatenate((X, -X))).vertices
    idx = np.unique(ids % len(X))
    tx = X[idx]
    num = np.abs(A[:, 0, None] * tx[:, 1] - A[:, 1, None] * tx[:, 0])
    i, j = np.triu_indices(len(A), 1)
    det = np.abs(A[i, 0] * A[j, 1] - A[i, 1] * A[j, 0])
    best = np.inf
    location = -1
    for start in range(0, len(i), 16384):
        s = slice(start, start + 16384)
        sums = (num[i[s]] + num[j[s]]).max(1)
        amp = np.divide(sums, det[s], where=det[s] > 0, out=np.full(len(sums), np.inf))
        p = int(np.argmin(amp))
        if amp[p] < best:
            location = start + p
            best = amp[p]
    if location < 0:
        raise ArithmeticError("no spanning pair")
    selected = np.array([i[location], j[location]])
    # Independent check over all original query points.
    m = np.linalg.solve(A[selected].T, X.T).T
    full = np.abs(m).sum(1)
    lb = gauge_lower(A, X)
    if abs(full.max() - best) > 1.0e-8 or best < lb["gauge"] - 1.0e-8:
        raise ArithmeticError("minimax interpolation check")
    return selected, dict(
        pairs=len(det), vertices=len(idx), worst_index=int(full.argmax()), minimax_gain=best, **lb
    )
