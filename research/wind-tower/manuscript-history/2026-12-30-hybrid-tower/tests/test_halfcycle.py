"""Compare geometric paths with explicit subset search and linear programs."""

import sys
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from halfcycle import Coverage, interpolate


def exhaustive(rows, targets, limit):
    for k in range(2, len(rows) + 1):
        biggest = 0.0
        for ids in combinations(range(len(rows)), k):
            b = rows[list(ids)]
            if np.linalg.matrix_rank(b) < 2:
                continue
            hull = ConvexHull(np.r_[b, -b])
            eq = hull.equations
            if np.max((targets / limit) @ eq[:, :2].T + eq[:, 2]) <= 2.0e-10:
                biggest = max(biggest, hull.volume)
        if biggest:
            return k, biggest
    raise AssertionError("even full set rejected")


class MinimumRows(unittest.TestCase):
    def test_enumerate(self):
        rng = np.random.default_rng(26273)
        for n in range(3, 10):
            for _ in range(6):
                a = rng.normal(size=(n, 2))
                x = rng.normal(size=(12, 2))
                g = Coverage(a, x)
                for f in (1, 1.05, 1.40):
                    opt = g.choose(f)
                    k, v = exhaustive(a, x, f * g.lb["gauge"])
                    self.assertEqual(k, len(opt.rows))
                    self.assertAlmostEqual(v, opt.area, 9)
                    w = interpolate(a[opt.rows], x)
                    self.assertAlmostEqual(opt.worst, abs(w).sum(1).max(), 9)
                    self.assertLessEqual(np.count_nonzero(w, 1).max(), 2)

    def test_many_directions(self):
        # A regular 18-gon, a zero frame, repeats and opposite candidates.
        a = np.arange(9) * np.pi / 9
        b = np.c_[np.cos(a), np.sin(a)]
        z = np.vstack([b, b[2], -b[1], [0.0, 0.0]])
        g = Coverage(z, b)
        self.assertEqual(len(g.choose().rows), 9)
        self.assertEqual(len(g.choose(2).rows), 2)
        self.assertTrue(np.allclose(interpolate(b, np.array([[0.0, 0.0]])), 0))

    def test_lp_and_transform(self):
        rng = np.random.default_rng(16582)
        A = rng.normal(size=(11, 2))
        X = rng.normal(size=(12, 2))
        T = np.array([[2.0, 5.0], [4.0, -3.0]])
        C = Coverage(A, X).choose()
        D = Coverage(A @ T, X @ T).choose()
        self.assertEqual(sorted(C.rows), sorted(D.rows))
        self.assertAlmostEqual(C.worst, D.worst, 9)
        S = A[C.rows]
        W = interpolate(S, X)
        for w, x in zip(W, X, strict=True):
            P = np.vstack([S, -S])
            sol = linprog(np.ones(len(P)), A_eq=P.T, b_eq=x, method="highs")
            self.assertTrue(sol.success)
            self.assertAlmostEqual(sum(abs(w)), sol.fun, 8)

    def test_degenerate(self):
        with self.assertRaises(ValueError):
            Coverage(np.ones((9, 2)), np.eye(2))
        with self.assertRaises(ValueError):
            Coverage(np.eye(2), np.ones((10, 2)))
        with self.assertRaises(ValueError):
            Coverage(np.eye(2), np.eye(2)).choose(0.99)


if __name__ == "__main__":
    unittest.main()
