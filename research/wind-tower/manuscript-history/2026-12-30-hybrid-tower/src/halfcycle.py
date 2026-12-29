"""Minimum frame count for bounded coefficient amplification in two coordinates.

Each stored frame gives a row a and its negative. After folding to half a
circle we need a path from a to -a. A directed segment is allowed exactly
when its inner half-plane contains the scaled, symmetric target hull.
No altered time history or errors are used to choose rows.
"""

from dataclasses import dataclass

import numpy as np
from scipy.spatial import ConvexHull

from design import gauge_lower

TOL = 5.0e-11


def det(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def checked(a):
    a = np.asarray(a, dtype=float)
    if a.ndim != 2 or a.shape[1] != 2 or not np.isfinite(a).all() or np.linalg.matrix_rank(a) != 2:
        raise ValueError("a finite, spanning set of 2D rows is required")
    return a


@dataclass
class Design:
    rows: np.ndarray  # zero-based in the original candidate set
    signs: np.ndarray  # sign of each row as traversed on this half-circle
    area: float  # doubled area of the half polygon = area of the full polygon
    tested_starts: int
    worst: float
    lower: dict


def signed_order(a):
    """Keep all nonzero candidates including interior and repeated rows."""
    nz = np.flatnonzero(np.any(a != 0, axis=1))
    x, y = a[nz].T
    signs = np.where((y < 0) | ((y == 0) & (x < 0)), -1, 1)
    t = a[nz] * signs[:, None]
    # Positive horizontal direction includes subtractively generated -0.
    order = np.argsort(np.arctan2(t[:, 1] + 0.0, t[:, 0]), kind="stable")
    return nz[order], signs[order], t[order]


class Coverage:
    def __init__(self, train, test):
        self.a = checked(train)
        self.x = checked(test)
        self.lb = gauge_lower(self.a, self.x)
        self.dual = np.array([self.lb["dual_1"], self.lb["dual_2"]])
        self.ids, self.sign, self.half = signed_order(self.a)
        n = len(self.half)
        # Ordered pairs in one turn of the half-circle. Crossing the seam
        # reverses the sign of the second end, never the source index.
        self.both = np.concatenate([self.half, -self.half])
        vs = ConvexHull(np.concatenate([self.x, -self.x])).vertices
        v = self.x[np.unique(vs % len(self.x))]
        # Edge support max_d |det(v-u,d)| / det(u,v), where d ranges over
        # vertex rows of the (centrally symmetric) unscaled target hull.
        ii = np.arange(n)[:, None]
        jj = ii + np.arange(1, n)[None, :]
        u = self.half[:, None, :]
        w = self.both[jj]
        delta = w - u
        support = np.zeros((n, n - 1))
        for p in v:
            np.maximum(support, np.abs(det(delta, p)), out=support)
        area = det(u, w)
        good = area > 0
        self.cost = np.divide(support, area, where=good, out=np.full_like(area, np.inf))
        self.area = area

    def choose(self, factor=1.0):
        """Choose for at most factor times the best possible amplification.

        Exact in the finite geometric model up to the tolerance in edge
        membership. Break ties by the largest inscribed polygon area,
        then by indices in the folded polar ordering.
        """
        if not np.isfinite(factor) or factor < 1.0:
            raise ValueError("factor must be finite and at least one")
        bound = self.lb["gauge"] * factor * (1.0 + TOL)
        n = len(self.half)
        # Some selected row must support the extreme query in this dual
        # direction. Trying only this cap avoids solving n redundant DAGs.
        cap = np.flatnonzero(abs(self.half @ self.dual) >= (1.0 - 2 * TOL) / factor)
        pred = [np.flatnonzero(self.cost[i] <= bound) + 1 for i in range(n)]
        masks = np.zeros((n, n + 1), dtype=bool)
        edges = np.zeros((n, n + 1), dtype=float)
        for i, offset in enumerate(pred):
            ind = (i + offset) % n
            masks[ind, offset] = True
            edges[ind, offset] = self.area[i, offset - 1]
        best = None
        for first in cap:
            dist = np.full(n + 1, n + 2, dtype=np.int32)
            area = np.full(n + 1, -np.inf)
            parent = np.full(n + 1, -1, dtype=np.int32)
            dist[0] = 0
            area[0] = 0.0
            for j in range(1, n + 1):
                idx = (first + j) % n
                offsets = np.flatnonzero(masks[idx, : j + 1])
                if not len(offsets):
                    continue
                prev = j - offsets
                value = dist[prev].min()
                if value > n:
                    continue
                val = np.where(dist[prev] == value, area[prev] + edges[idx, offsets], -np.inf)
                k = val.argmax()
                dist[j] = value + 1
                area[j] = val[k]
                parent[j] = prev[k]
            if parent[n] < 0:
                continue
            key = (dist[n], -area[n], first)
            if best is None or key < best[0]:
                r, path = n, []
                while r > 0:
                    r = parent[r]
                    if r < 0:
                        raise ArithmeticError("broken path")
                    path.append(first + r)
                best = key, np.array(path[::-1])
        if best is None:
            raise ArithmeticError("target geometry not enclosed")
        (count, neg_area, _), p = best
        ix = self.ids[p % n]
        sg = self.sign[p % n] * np.where(p >= n, -1, 1)
        assert count == len(np.unique(ix))
        # Recheck with the independent convex hull construction.
        hull = np.concatenate((self.a[ix], -self.a[ix]))
        area = ConvexHull(hull).volume
        if not np.isclose(area, -neg_area, rtol=1e-9, atol=1e-12):
            raise ArithmeticError("area/traversal check failed")
        worst = gauge_lower(self.a[ix], self.x)["gauge"]
        if worst > bound * (1 + 1e-10) or worst < self.lb["gauge"] * (1 - 1.0e-10):
            raise ArithmeticError("selected support bound failed")
        return Design(ix, sg, area, len(cap), worst, self.lb)


def interpolate(rows, targets):
    """Signed two-sparse weights on the active edge, not least squares.

    The row count is that of the chosen dictionary. For each target either
    one or two rows have nonzero coefficients. A zero query needs none.
    """
    a = checked(rows)
    x = np.asarray(targets, dtype=float)
    if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError("invalid target array")
    s = np.concatenate([a, -a])
    hull = ConvexHull(s)
    eq = hull.equations
    gauge = x @ (eq[:, :2] / -eq[:, 2:]).T
    active = np.argmax(gauge, axis=1)
    ans = np.zeros((len(x), len(a)), float)
    for j in np.unique(active):
        keep = active == j
        edge = hull.simplices[j]
        coeff = np.linalg.solve(s[edge].T, x[keep].T).T
        if coeff.min() < -1e-8:
            raise ArithmeticError("non-extreme edge")
        ans[np.ix_(keep, edge % len(a))] = coeff * np.where(edge >= len(a), -1, 1)
    if not np.allclose(ans @ a, x, rtol=1e-9, atol=1e-9) or not np.allclose(
        abs(ans).sum(axis=1), gauge.max(1), rtol=1e-9, atol=1e-9
    ):
        raise ArithmeticError("interpolation witness failed")
    return ans
