"""Mechanics and mixed-clock regression checks on analytic examples."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from circumference import RepeatedSectors, predict
from joint_channels import deviatoric, solve
from mixed import from_raw
from plate_study import score, surrogate
from stress_operator import local_stresses, projection, vm


class ResponseChecks(unittest.TestCase):
    def test_tensor_basis(self):
        rng = np.random.default_rng(719)
        a = rng.normal(size=(250, 6))
        b = local_stresses(a, rng.uniform(0, 2 * np.pi, 250))
        np.testing.assert_allclose(vm(a), vm(b), rtol=2e-14)
        np.testing.assert_allclose(np.linalg.norm(deviatoric(a), axis=1), vm(a), rtol=1e-13)
        self.assertTrue(np.all(abs(vm(a) - vm(b)) <= vm(a - b) + 1e-13))
        hydro = np.array([[33.0, 33.0, 33.0, 0.0, 0.0, 0.0]])
        self.assertAlmostEqual(vm(hydro)[0], 0.0)

    def test_projection_recovers_rotation(self):
        rng = np.random.default_rng(65)
        stat = rng.normal(size=(48, 6)) + 1j * rng.normal(size=(48, 6))
        q = rng.normal(size=40) + 1j * rng.normal(size=40)
        pred, cond = projection(stat, (q[:, None, None] * stat).real)
        np.testing.assert_allclose(q, pred, rtol=1e-13)
        self.assertGreaterEqual(cond, 1.0)

    def test_template_prediction(self):
        theta = np.arange(12) * 30.0 + 3.0
        phase = np.exp(1j * np.radians(theta))
        grid = RepeatedSectors(np.full(12, 1.7), theta, np.ones(12), np.zeros(12), 12)
        a = np.zeros((2, 12, 4))
        b = np.zeros_like(a)
        c0 = np.array([0.5 + 0.4j, 0.0, -1.1 + 0.8j, 0.0])
        c1 = c0 * 1.34 + 0.11j
        a[1] = (c0 * phase[:, None]).real
        b[1] = (c1 * phase[:, None]).real
        q = 0.4 - 0.7j
        f = a[1] + (q * c0 * phase[:, None]).real
        desired = b[1] + (q * c1 * phase[:, None]).real
        result, _ = predict(a, b, f, grid)
        for m in ["pair", "scalar", "projected"]:
            np.testing.assert_allclose(result[m], desired[:, [0, 2]], atol=1e-12)
        with self.assertRaises(ValueError):
            predict(a, np.concatenate([b, [desired]]), f, grid)

    def test_short_last_block(self):
        rng = np.random.default_rng(744)
        n = 13
        ga = rng.normal(size=(n, 48, 5))
        de = rng.normal(size=ga.shape)
        chan = from_raw(ga, de, np.arange(48) < 16, 3)
        self.assertEqual(chan.block.max(), 2)
        for u in [0.0, 0.125, 0.5, 0.8, 1.0]:
            norms = np.linalg.norm(ga[:, :16] + (0.3125 + 0.6875 * u) * de[:, :16], axis=2)
            expected = [norms[5 * k : 5 * k + 5].max() for k in range(3)]
            np.testing.assert_allclose(chan.peak_at(u), expected, rtol=1e-13)
        selected, _, _, _ = solve([chan])
        self.assertLessEqual(chan.gap(selected)[0], 0.0100000001)

    def test_bending_scale(self):
        a = np.array([-11.0, -13.0])
        k = 1.1
        vals = surrogate(-10.0, -10.5, a, k)
        np.testing.assert_allclose(vals["fixed_m"], a / k**2)
        np.testing.assert_allclose(vals["fixed_kappa"], k * a)
        np.testing.assert_allclose(vals["G_fixed_dsigma"], a - 0.5)
        self.assertEqual(score(a, a, a, np.ones(2))["maximum"], 0.0)


if __name__ == "__main__":
    unittest.main()
