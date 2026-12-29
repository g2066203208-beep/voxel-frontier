"""Property checks independent of the study input files. Run with unittest."""

import itertools
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import envelope as en


def direct(w, e, s):
    return np.linalg.norm(w[:, None, :] * (1.0 - s[:, None]) + e[:, None, :] * s[:, None], axis=2)


def brute_pareto(w, e, inner):
    vec = np.column_stack(((w * w).sum(1), (e * e).sum(1), (w * e).sum(1)))[:, : (3 if inner else 2)]
    return {i for i, v in enumerate(vec) if not (np.all(vec >= v, 1) & np.any(vec > v, 1)).any()}


def oracle_possible(w, e, eps, choice):
    # Use all roots of every pairwise threshold comparison, without using the
    # active envelope or optimized interval reduction. Small instances only.
    A = w
    D = e - w
    q = np.stack((np.sum(D**2, 1), 2 * np.sum(A * D, 1), np.sum(A**2, 1)), 1)
    pts = [0.0, 1.0]
    for i in choice:
        for v in q:
            for x in np.roots(q[i] - (1 - eps) ** 2 * v):
                if abs(x.imag) < 1e-11 and 0 < x.real < 1:
                    pts.append(x.real)
    ss = np.unique(pts)
    s = np.r_[ss, 0.5 * (ss[1:] + ss[:-1])]
    f = direct(w, e, s)
    return np.all(f[list(choice)].max(0) >= (1 - eps - 2e-10) * f.max(0))


class TestEnvelope(unittest.TestCase):
    def test_degenerate(self):
        w = np.array([[1.0, 1.0], [2.0, 0.0], [-1.0, -1.0], [2.0, 0.0]])
        e = np.array([[1.0, 1.0], [0.0, 0.0], [-1.0, -1.0], [0.0, 0.0]])
        q, scale = en.coefficients(w, e)
        env = en.envelope(q)
        self.assertEqual({k for _, _, k in env}, {0, 1})
        self.assertAlmostEqual(env[0][1], 1.0 - np.sqrt(0.5))
        self.assertEqual(en.worst(q, env, [0, 1])[0], 0.0)
        self.assertEqual(len(en.solve_shared([q], [env], 0.01)["chosen"]), 2)
        with self.assertRaises(ValueError):
            en.coefficients(w, e[:-1])
        with self.assertRaises(ValueError):
            en.coefficients(w * 0, e * 0)

    def test_hidden_interval(self):
        c = 0.4862777
        w = np.array([[0.5 + c], [0.5 - c], [0.5000001]])
        e = np.array([[0.5 + c - 1], [1.5 - c], [0.5000001]])
        q, _ = en.coefficients(w, e)
        self.assertNotIn(2, en.select_grid(q, 1001))
        arcs = en.envelope(q)
        self.assertIn(2, [i for l, r, i in arcs])
        self.assertAlmostEqual(arcs[1][1] - arcs[1][0], 0.0000002, 10)
        self.assertAlmostEqual(en.worst(q, arcs, [0, 1])[1], c, 10)

    def test_random_direct(self):
        rng = np.random.default_rng(631)
        s = np.linspace(0.0, 1.0, 4001)
        for n in (4, 17, 85):
            for _ in range(7):
                w, e = rng.normal(size=(2, n, 2))
                q, scale = en.coefficients(w, e)
                env = en.envelope(q)
                truth = direct(w, e, s)
                self.assertLess(np.max(abs(truth**2 / scale**2 - en.value(q[:, None, :], s))), 2e-14)
                for l, r, k in env:
                    sel = (l <= s) & (s <= r)
                    self.assertTrue(np.all(truth[k, sel] + 1e-10 >= truth[:, sel].max(0)))
                for flag in (True, False):
                    front = en.pareto(w, e, flag)
                    self.assertEqual(front, brute_pareto(w, e, flag))
                    if flag:
                        self.assertTrue(set(x[2] for x in env) <= front)
                for pick in [[1], list(en.select_grid(q, 3)), list(en.pareto(w, e, False))]:
                    err, x, k, i = en.worst(q, env, pick)
                    check = direct(w, e, np.array([x]))
                    self.assertAlmostEqual(err, 1 - check[pick].max() / check.max(), 10)
                    self.assertGreaterEqual(
                        err + 2e-12, (1 - truth[pick].max(0) / truth.max(0)).max()
                    )

    def test_joint_optimality(self):
        rng = np.random.default_rng(469)
        for eps in (0.01, 0.05, 0.15):
            for _ in range(4):
                data = rng.normal(size=(2, 2, 6, 2))
                qs = [en.coefficients(w, e)[0] for w, e in data]
                envs = [en.envelope(q) for q in qs]
                t = en.solve_shared(qs, envs, eps)
                k = len(t["chosen"])
                self.assertTrue(all(oracle_possible(w, e, eps, t["chosen"]) for w, e in data))
                if k > 1:
                    for c in itertools.combinations(range(6), k - 1):
                        self.assertFalse(all(oracle_possible(w, e, eps, c) for w, e in data))

    def test_cover_lower_bound(self):
        # A triangle: no two sets are disjoint, two frames are still necessary.
        sel, _, lb = en.hitting_set({3: None, 5: None, 6: None})
        self.assertEqual((len(sel), len(lb)), (2, 1))
        rng = np.random.default_rng(641)
        for _ in range(100):
            cons = {int(x): None for x in rng.integers(1, 256, 11)}
            best = min(x.bit_count() for x in range(1, 256) if all(x & k for k in cons))
            actual = en.hitting_set(en.reduce_constraints(cons))[0]
            self.assertEqual(best, len(actual))


if __name__ == "__main__":
    unittest.main()
