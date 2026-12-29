"""Small counterexamples and independent numerical checks for two-frame transfer."""

import sys
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from design import gauge_lower, minimax_pair
from pilot import max_area, mix, predictions, prepare


class DesignTests(unittest.TestCase):
    def test_against_every_basis_and_lp(self):
        for seed in range(12):
            rng = np.random.default_rng(seed)
            X = rng.normal(size=(7, 2))
            Y = rng.normal(size=(8, 2)) @ np.array([[1.0, -0.2], [0.3, 4.0]])
            ix, meta = minimax_pair(X, Y)
            vals = {}
            for p in combinations(range(len(X)), 2):
                F = np.linalg.inv(X[list(p)])
                vals[p] = np.linalg.norm(Y @ F, ord=1, axis=1).max()
            self.assertAlmostEqual(meta["minimax_gain"], min(vals.values()), places=9)
            self.assertAlmostEqual(meta["minimax_gain"], vals[tuple(ix)], places=9)
            scores = []
            for v in Y:
                fit = linprog(
                    np.ones(2 * len(X)), A_eq=np.hstack([X.T, -X.T]), b_eq=v, method="highs"
                )
                self.assertTrue(fit.success)
                scores.append(fit.fun)
            self.assertAlmostEqual(max(scores), meta["gauge"], places=9)
            self.assertLessEqual(meta["gauge"], meta["minimax_gain"] + 1.0e-10)
            self.assertLessEqual(abs(mix(X, X[max_area(X)])).max(), 1 + 1.0e-10)

    def test_coordinate_change(self):
        rng = np.random.default_rng(4)
        X = rng.normal(size=(11, 2))
        Y = rng.normal(size=(14, 2))
        D = np.array([[2, -9], [0.1, 4.0]])
        p, d = minimax_pair(X, Y)
        q, e = minimax_pair(X @ D, Y @ D)
        self.assertAlmostEqual(d["minimax_gain"], e["minimax_gain"], places=10)
        self.assertAlmostEqual(d["gauge"], e["gauge"], places=10)
        self.assertTrue(np.array_equal(p, q))

    def test_obstruction_and_degeneracies(self):
        with self.assertRaises(ValueError):
            max_area(np.ones((3, 2)))
        with self.assertRaises(ValueError):
            minimax_pair(np.ones((3, 2)), np.eye(2))
        A = np.array([[1.0, 0.0], [0.0, 0.1], [-1, 0], [0, 0]])
        Y = np.array([[1.0, 1.0], [0.0, 1.0]])
        self.assertAlmostEqual(gauge_lower(A, Y)["gauge"], 11.0)
        self.assertAlmostEqual(minimax_pair(A, Y)[1]["minimax_gain"], 11.0)

    def test_exact_response_difference(self):
        rng = np.random.default_rng(20261230)
        u, v = rng.normal(size=(2, 5, 6)) + 1j * rng.normal(size=(2, 5, 6))
        w = rng.normal(size=(2, 5, 6))
        c = rng.normal(size=(30, 2))
        A = c[:, 0, None, None] * u.real - c[:, 1, None, None] * u.imag
        changes = np.einsum("ij,jkl->ikl", c, w)
        settings = prepare(u, v, A[:15], A[15:])
        queries = []

        def f(seq):
            self.assertTrue(np.all(np.asarray(seq) < 15))
            queries.append(len(seq))
            return changes[seq]

        for name, cost, change in predictions(settings, f):
            if name.startswith("pair_") or name == "all":
                self.assertTrue(np.allclose(change, changes[15:], atol=1.0e-10))
            if cost:
                self.assertEqual(cost, queries[-1])
        self.assertEqual(queries, [1, 2, 2, 2, 2, 15])


if __name__ == "__main__":
    unittest.main()
