"""Basic displacement kinematics on duplicate elevations and a known beam."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kinematics import geometry, horiz, kinematic, static


class GeometricIdentity(unittest.TestCase):
    def test_constant_curvature(self):
        z = np.array([0.0, 2.0, 2.0, 5.0, 8.0, 13.0])
        k = np.array([0.004, -0.008])
        s = z[None, :, None] * k
        u = z[None, :, None] ** 2 * k / 2
        b, e, base = kinematic(z, u, s)
        np.testing.assert_allclose(e, 0, atol=1.0e-12)
        np.testing.assert_allclose(b.sum(1), u[:, -1])
        np.testing.assert_allclose(base, 0, atol=1.0e-12)

    def test_jump_and_tilt(self):
        z = np.array([0.0, 1.0, 1.0, 5.0])
        s = np.array([[[1.0, 0], [1.0, 0], [2.0, 0], [2.0, 0]]])
        u = np.array([[[0.0, 1.0], [1.0, 1.0], [3.0, 2.0], [11.0, 2.0]]])
        b, e, base = kinematic(z, u, s)
        np.testing.assert_allclose(b[:, 1], [[4.0, 0.0]])
        np.testing.assert_allclose(e[:, 1], [[2.0, 1.0]])
        np.testing.assert_allclose(base, [[5.0, 1.0]])
        np.testing.assert_allclose(horiz(np.array([[2.0, -3.0]])), [[3.0, 2.0]])

    def test_independent_quadrature(self):
        a = geometry()
        b = geometry(16)
        np.testing.assert_allclose(a.flex158, b.flex158, rtol=1.0e-10)
        d = static(a)
        self.assertAlmostEqual(d[0]["mm_per_kN"], 1.222282, places=5)
        self.assertAlmostEqual(d[0]["percent"], 100.0, places=11)
        self.assertAlmostEqual(sum(x["percent"] for x in d[1:6]), 100.0, places=10)
        # The regular n-gon formula follows independently from summing
        # each side cross product times the quadratic y moment factor.
        for n, ix in [(24, -1), (48, 0)]:
            t = np.arange(n) * 2 * np.pi / n
            x, y = np.cos(t), np.sin(t)
            u, v = np.roll(x, -1), np.roll(y, -1)
            val = np.sum((x * v - y * u) * (y * y + y * v + v * v)) / 12.0
            self.assertAlmostEqual(val / (np.pi / 4), a.faceted.iloc[ix], places=12)


if __name__ == "__main__":
    unittest.main()
