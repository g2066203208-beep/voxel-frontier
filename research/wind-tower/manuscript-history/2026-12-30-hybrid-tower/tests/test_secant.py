"""Check the complex minimum-update identity and separation of evaluation from forecasting."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from circumference import RepeatedSectors, predict
from secant import decomp, minimum_change, test_projection


class TestSecant(unittest.TestCase):
    def test_minimum(self):
        rng = np.random.default_rng(82)
        a = rng.normal(size=(80, 2)) + 1j * rng.normal(size=(80, 2))
        b = rng.normal(size=(80, 2)) + 1j * rng.normal(size=(80, 2))
        mat = minimum_change(a, b)
        np.testing.assert_allclose((mat @ a[..., None])[..., 0], b - a, atol=2e-14)
        # Form a general complex free perturbation with H a = 0.
        c = rng.normal(size=(80, 2)) + 1j * rng.normal(size=(80, 2))
        h = c[..., None] * (a[:, None, ::-1] * [1, -1])
        np.testing.assert_allclose(h @ a[..., None], 0, atol=2e-14)
        energy = lambda m: (abs(m) ** 2).sum((1, 2))
        np.testing.assert_allclose(energy(mat + h), energy(mat) + energy(h), atol=2e-13)

    def test_guards(self):
        with self.assertRaises(ValueError):
            minimum_change(np.zeros((2, 2)), np.ones((2, 2)))
        with self.assertRaises(ValueError):
            predict(np.ones((2, 12, 4)), np.ones((3, 12, 4)), None, None)

    def test_recover_and_residual(self):
        layout = RepeatedSectors(np.ones(12), 30 * np.arange(12) + 1, np.ones(12), np.zeros(12), 12)
        rng = np.random.default_rng(84)
        a, b = rng.normal(size=(2, 2, 12, 4))
        x = rng.normal(size=(12, 4))
        forecast = test_projection(layout, a, b, x)
        truth = layout.restore(forecast[3] / np.sqrt([1, 1 / 3]))
        val = decomp(layout, forecast, truth)
        self.assertLess(val["total"][0], 1e-24)
        # An omitted constant mode leaves a pure out-of-subspace residual.
        val = decomp(layout, forecast, truth + [1.0, 3.0])
        self.assertAlmostEqual(val["other_harmonics"][0], 4.0)
        self.assertAlmostEqual(val["total"][0], 4.0)


if __name__ == "__main__":
    unittest.main()
