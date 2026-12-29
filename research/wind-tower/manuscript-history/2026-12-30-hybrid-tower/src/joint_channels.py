"""Mixed-output extension. The decision variable is a frame, not an individual site.

The load ratio r runs from 1.25/4.00 to 1. Wind remains fixed. Prestress plus
gravity remains fixed, and is added only once to the two signed stress increments.
The residual is relative to the peak of each channel at each r, evaluated over
the 0.25 s common regular grid. No full-plate guarantee is inferred from 48 sites.
"""

from __future__ import annotations

import math

import numpy as np

from envelope import (
    coefficients,
    envelope,
    hitting_set,
    reduce_constraints,
    solve_shared,
    value,
    worst,
)
from study import idx_txt, names

E_MIN = 0.3125


def deviatoric(s):
    """Five-dimensional vector whose Euclidean norm is von Mises stress."""
    a, b, c, d, e, f = np.moveaxis(s, -1, 0)
    root3 = math.sqrt(3.0)
    return np.stack(
        [root3 * 0.5 * (a - b), 0.5 * (a + b - 2 * c), root3 * d, root3 * e, root3 * f], -1
    )


class Channel:
    def __init__(self, g0, d):
        n, k, c = g0.shape
        if d.shape != g0.shape:
            raise ValueError("need matched histories")
        self.n = n
        self.k = k
        self.q, self.scale = coefficients(
            (g0 + E_MIN * d).reshape(n * k, c), (g0 + d).reshape(n * k, c)
        )
        self.env = envelope(self.q)

    def peak_frames(self):
        return {k // self.k for l, r, k in self.env}

    def cell(self, s, eps=0.01):
        vals = value(self.q, s).reshape(self.n, self.k).max(1)
        mask = vals >= (1.0 - eps) ** 2 * vals.max() - 3e-13
        return int.from_bytes(np.packbits(mask, bitorder="little").tobytes(), "little")

    def gap(self, selection):
        if self.peak_frames().issubset(selection):
            return (0.0, 0.0)
        choose = [i * self.k + j for i in selection for j in range(self.k)]
        err, s, _, _ = worst(self.q, self.env, choose)
        return err, s

    def peak_at(self, s):
        return np.sqrt(np.maximum(value(self.q, s).reshape(self.n, self.k).max(1), 0.0)) * self.scale


def solve(active, eps=0.01):
    """Add a witness wherever a finite relaxation misses a continuous peak."""
    pool = {}
    for j, c in enumerate(active):
        for s in sorted(
            {0.0, 1.0, 0.5, *[l for l, r, i in c.env], *[0.5 * (l + r) for l, r, i in c.env]}
        ):
            pool.setdefault(c.cell(s, eps), (j, s))
    it = 0
    while True:
        it += 1
        small = reduce_constraints(pool)
        selection, _, disjoint = hitting_set(small)
        old = len(pool)
        viol = []
        for j, c in enumerate(active):
            err, s = c.gap(selection)
            if err > eps + 1.0e-10:
                pool.setdefault(c.cell(s, eps), (j, s))
                viol.append(err)
        if not viol:
            return selection, small, disjoint, it
        if len(pool) == old:
            raise ArithmeticError("witness generation stalled")


def analyze(arg, groups=None):
    key, w, e, ipw, ipe, inside = arg
    nm = names(key)
    m = [Channel(w[:, j : j + 1], e[:, j : j + 1]) for j in range(3)]
    z = (
        groups
        if groups is not None
        else [Channel(ipw[:, mask], ipe[:, mask]) for mask in (inside, ~inside)]
    )
    allc = m + z
    exact_m = set.union(*(v.peak_frames() for v in m))
    exact_joint = set.union(*(v.peak_frames() for v in allc))
    bending = solve_shared([v.q for v in m], [v.env for v in m], 0.01)["chosen"]
    common, low, disjoint, it = solve(allc)
    if any(len(common) > n for n in [len(exact_joint)]):
        raise ArithmeticError("unexpected count")
    if len(common) < len(bending):
        raise ArithmeticError("failed minimum")
    checks = [
        dict(
            case=nm,
            channel=["C31", "FL", "S01", "inner", "outer"][j],
            r=E_MIN + s * (1 - E_MIN),
            rank=a,
            disjoint=int(a in disjoint),
            eligible=idx_txt(x for x in range(mask.bit_length()) if mask & (1 << x)),
        )
        for a, (mask, (j, s)) in enumerate(low.items())
    ]
    out = dict(
        case=nm,
        speed=int(key[0][1:3]),
        record=key[1],
        n_frames=len(w),
        n_moment=len(bending),
        n_joint=len(common),
        n_exact_m=len(exact_m),
        n_exact_joint=len(exact_joint),
        witness_count=len(low),
        disjoint_count=len(disjoint),
        iterations=it,
        frames_m=idx_txt(bending),
        frames_joint=idx_txt(common),
    )
    ix = np.linalg.norm(w[:, 1] + e[:, 1], axis=1).argmax()
    out["t_fl_beta1"] = key[3] + 0.25 * ix
    for label, k in [("m", bending), ("exact_m", exact_m), ("joint", common)]:
        errs = [c.gap(k) for c in allc]
        out[label + "_M_pct"] = max(x[0] for x in errs[:3]) * 100.0
        out[label + "_local_pct"] = max(x[0] for x in errs[3:]) * 100.0
        for j, zone in enumerate(["inner", "outer"]):
            err, s = errs[3 + j]
            out[label + "_" + zone + "_pct"] = err * 100
            out[label + "_" + zone + "_r"] = E_MIN + (1 - E_MIN) * s
    for zone, c in zip(["inner", "outer"], z):
        a = c.peak_at(1.0)
        out[zone + "_peak_MPa"] = a.max()
        out[zone + "_peak_s"] = key[3] + 0.25 * a.argmax()
        out[zone + "_from_FL_pct"] = 100 * (1 - a[ix] / a.max())
        out[zone + "_from_joint_pct"] = 100 * (1 - a[list(common)].max() / a.max())
    if max(out["joint_M_pct"], out["joint_local_pct"]) > 1.0 + 1e-8:
        raise ArithmeticError("joint set not admissible")
    return out, checks
