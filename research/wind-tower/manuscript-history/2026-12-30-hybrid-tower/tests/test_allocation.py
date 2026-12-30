"""Independent toy problems with tied/non-nested optima and continuous shares."""

import sys
import unittest
from itertools import combinations, product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from allocation import frontier, pool
from verify_allocation import bound_residual, count_needed, min_cover


class AllocationTest(unittest.TestCase):
    def test_pool_exhaustive(self):
        rng = np.random.default_rng(7974)
        for repeat in range(15):
            cases = {}
            for j in range(4):
                errs = sorted(rng.integers(0, 12, size=int(rng.integers(0, 4))), reverse=True) + [0]
                cases[j] = [
                    dict(k=i + 1, hi_pct=float(v), lo_pct=float(v)) for i, v in enumerate(errs)
                ]
            brute = {}
            for sel in product(*cases.values()):
                K = sum(a["k"] for a in sel)
                brute[K] = min(brute.get(K, 100), max(a["hi_pct"] for a in sel))
            for K, v in brute.items():
                p, l, h = pool(cases, K)
                self.assertEqual(l, v)
                self.assertEqual(h, v)
                self.assertEqual(len(p), len(cases))
            with self.assertRaises(ValueError):
                pool(cases, len(cases) - 1)

    def test_lower_no_pair_disjoint(self):
        self.assertEqual(min_cover([{0, 1}, {1, 2}, {2, 0}]), 2)
        self.assertEqual(min_cover([{0, 1, 2}, {1, 2}, {1}]), 1)
        with self.assertRaises(ValueError):
            min_cover([set()])

    def test_hidden_middle_peak(self):
        # Pure wind/quake winners cannot cover the middle share.
        a = np.array([[1.0, 0], [0.0, 0], [0.7, 0]])
        b = np.array([[0.0, 0], [1.0, 0], [0.7, 0]])
        self.assertGreater(bound_residual(a, b, [0, 1], 0.2)[0], 0)
        self.assertLess(bound_residual(a, b, [0, 1], 0.3)[0], 0)
        self.assertEqual(
            count_needed(a[:, None], b[:, None], [(0, x) for x in (0, 0.5, 1.0)], 0.2), 3
        )
        c = frontier(
            (("W40S01M", "R01", 0, 30), np.stack([a] * 3, axis=1), np.stack([b] * 3, axis=1))
        )
        self.assertEqual(len(c), 3)
        # Choosing only the constant line misses 30% at either end.
        for r, d in zip(c, (30.0, 100 * (1 - 0.5 / 0.7), 0.0), strict=True):
            self.assertAlmostEqual(r["hi_pct"], d, places=4)

    def test_interval_bound(self):
        rng = np.random.default_rng(904)
        for _ in range(6):
            a, b = rng.normal(size=(2, 5, 2))
            t = np.linspace(0, 1, 3001)[:, None, None]
            curves = np.sum(((1 - t) * a + t * b) ** 2, axis=2)
            unit = max(curves[0].max(), curves[-1].max())
            for sel in combinations(range(5), 2):
                exact, n = bound_residual(a, b, list(sel), 0.05)
                grid = np.max(0.95**2 * curves.max(axis=1) - curves[:, sel].max(axis=1)) / unit
                self.assertGreaterEqual(n, 1)
                self.assertLessEqual(grid, exact + 1e-12)
                self.assertLess(exact - grid, 0.002)
