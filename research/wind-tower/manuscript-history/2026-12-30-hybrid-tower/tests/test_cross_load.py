"""Leave-out logic and exact tensor cross term on independent synthetic inputs."""

import sys
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from halfcycle import interpolate
from transfer_test import TEST, WINDS, candidate_only, decompose, split


class TransferTest(unittest.TestCase):
    def test_whole_load(self):
        for t in TEST:
            self.assertNotIn(t, split(t))
            self.assertEqual(set(split(t)), set(WINDS) - {t})
        with self.assertRaises(ValueError):
            split("noncase")

    def test_target_free_pair_on_candidate_set(self):
        rng = np.random.default_rng(480)
        C = rng.normal(size=(23, 2))

        def g(pair):
            return np.abs(C @ np.linalg.inv(C[list(pair)])).sum(axis=1).max()

        result = dict(candidate_only(C))
        self.assertAlmostEqual(
            min(g(t) for t in combinations(range(len(C)), 2)), g(result["candidate"]), places=10
        )
        self.assertLessEqual(g(result["candidate"]), g(result["area"]) + 1.0e-10)

    def test_signed_energy(self):
        rng = np.random.default_rng(91741)
        C = rng.normal(size=(21, 2))
        V = rng.normal(size=(18, 2))
        D = rng.normal(size=(21, 7, 6))
        Y = rng.normal(size=(18, 7, 6))
        mask = np.arange(7) < 3
        ix = np.array([8, 9, 12])
        W = interpolate(C[ix], V)
        z = decompose(C, V, D, Y, ix, W, mask)
        direct = ((W @ D[ix].reshape(3, -1)).reshape(Y.shape) - Y) ** 2
        for nm, idx in [("inner", mask), ("outer", ~mask)]:
            m = direct[:, idx].sum(2) + direct[:, idx, 3:].sum(2)
            self.assertAlmostEqual(z[nm]["total"], m.mean(), places=10)
            self.assertLess(z[nm]["closure"], 1.0e-10)

    def test_zero_modelling_residual(self):
        rng = np.random.default_rng(307)
        C = rng.normal(size=(22, 2))
        V = rng.normal(size=(19, 2))
        D = rng.normal(size=(2, 7 * 6))
        ix = np.array([1, 9])
        W = interpolate(C[ix], V)
        z = decompose(
            C, V, (C @ D).reshape(22, 7, 6), (V @ D).reshape(19, 7, 6), ix, W, np.arange(7) < 3
        )
        for row in z.values():
            self.assertLess(row["total"], 1.0e-21)
