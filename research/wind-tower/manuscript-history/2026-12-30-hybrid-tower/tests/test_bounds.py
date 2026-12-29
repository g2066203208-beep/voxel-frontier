"""Exhaustive resolution of small endpoint uncertainty problems by direct enumeration."""

import sys
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from spatial import bounds, robust_selection
from verify_spatial import adverse, certified


class SharpBounds(unittest.TestCase):
    def generate(self, seed):
        rg = np.random.default_rng(seed)
        e = rg.uniform(1.0, 2.0, (5, 2))
        m = rg.normal(size=(5, 2, 2, 3))
        m *= (
            e[:, :, None, None]
            / np.linalg.norm(m, axis=-1)[:, :, :, None]
            * rg.uniform(0.85, 1.0, (5, 2, 2, 1))
        )
        a = m[:, 0]
        b = m[:, 1] - a
        q = np.stack([(a * a).sum(-1), 2 * (a * b).sum(-1), (b * b).sum(-1)], axis=2)
        return e, np.column_stack((np.arange(5), e)), q

    def test_robust(self):
        # Test both feasibility and exact optimality against enumeration.
        for i in range(15):
            e, x, q = self.generate(i)
            u, l, m = bounds(x, q, 0.55)
            lower = np.concatenate([m, l], axis=1)
            ans, _, _, _, _ = robust_selection(u, lower)
            p = e[:, 0]
            b = e[:, 1]
            rev = np.stack([p**2, -2 * p * (p + b), (p + b) ** 2], 1)
            allq = np.concatenate([q, rev[:, None]], axis=1)

            def loss(k, allq=allq, e=e):
                a = allq[list(k)].reshape(-1, 3)
                ends = e[sorted(set(range(5)) - set(k))]
                return 1 - adverse(a, ends, 0.55)[0]

            self.assertLessEqual(loss(ans), 0.01)
            if len(ans) > 1:
                self.assertTrue(all(loss(k) > 0.01 for k in combinations(range(5), len(ans) - 1)))

    def test_aligned(self):
        # A single unobserved site can attain either endpoint bound by collinearity.
        rng = np.random.default_rng(23)
        for _ in range(50):
            a, b = rng.uniform(1.0, 9.0, 2)
            g = rng.normal(size=5)
            g /= np.linalg.norm(g)
            y = rng.uniform()
            for h in [-1, 1]:
                self.assertAlmostEqual(
                    np.linalg.norm((1 - y) * a * g + h * y * b * g), abs((1 - y) * a + h * y * b)
                )

    def test_reject_inadequate(self):
        with self.assertRaises(ArithmeticError):
            certified(np.array([[1.0, 0.0, 0.0]]), np.array([[2.0, 2.0]]), 0.3125, 0.9801)

    def test_ratio(self):
        # Independent analytic check of a nonsmooth minimum.
        q = np.array([[4.0, -8.0, 4.0], [0.0, 0.0, 4.0]])
        r, w, j = adverse(q, np.array([[1.0, 1.0], [2.0, 1.0]]), 0.0)
        self.assertAlmostEqual(w, 0.5)
        self.assertAlmostEqual(r, 2 / 3)
        self.assertEqual(j, 1)


if __name__ == "__main__":
    unittest.main()
