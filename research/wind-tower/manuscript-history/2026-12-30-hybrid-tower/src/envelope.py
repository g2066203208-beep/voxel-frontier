"""Continuous load-share envelopes and finite reductions of the shared-frame problem.

(q0,q1,q2) are the power coefficients of squared resultant bending, scaled by
the largest squared single-action amplitude over the saved frames. All routines
use double precision.  They do not certify unsaved times or model uncertainty.
"""

from __future__ import annotations

import functools
import math

import numpy as np

# All pruning is on dimensionless q; decisions are rechecked by a second step.
CROSS_TOL = 3e-14
DOM_TOL = 8e-13
COVER_TOL = 5e-13


def coefficients(w, e):
    """One output channel. Rows are time frames, columns vector components."""
    w, e = np.asarray(w, float), np.asarray(e, float)
    if w.ndim != 2 or e.shape != w.shape or not len(w):
        raise ValueError("aligned, nonempty vector histories required")
    d = e - w
    c = (w * w).sum(axis=1)
    b = 2 * (w * d).sum(axis=1)
    a = (d * d).sum(axis=1)
    sq = max(float(c.max()), float((e * e).sum(axis=1).max()))
    if not (math.isfinite(sq) and sq > 0 and np.isfinite(d).all()):
        raise ValueError("nonfinite data or a completely zero channel")
    return np.column_stack((c, b, a)) / sq, math.sqrt(sq)


def value(q, s):
    return q[..., 0] + s * (q[..., 1] + s * q[..., 2])


def roots3(c, b, a):
    """Stable real roots of c + b s + a s², with near-linear fallback."""
    scale = max(abs(a), abs(b), abs(c))
    if scale == 0:
        return ()
    if abs(a) < 2e-15 * scale or a == 0:
        return (-c / b,) if b else ()
    D = b * b - 4 * a * c
    if D < 0:
        if D < -1.0e-14 * (b * b + abs(4 * a * c)):
            return ()
        D = 0
    t = -0.5 * (b + math.copysign(math.sqrt(D), b))
    if t == 0:
        return (0.0,)
    return t / a, c / t


def max_arc(q, l, r):
    """Maximum of each quadratic on a closed interval."""
    out = np.maximum(value(q, l), value(q, r))
    i = np.flatnonzero(
        (q[:, 2] < 0) & (q[:, 1] + 2 * l * q[:, 2] > 0) & (q[:, 1] + 2 * r * q[:, 2] < 0)
    )
    if len(i):
        out[i] = q[i, 0] - 0.25 * q[i, 1] ** 2 / q[i, 2]
    return out


def _merge_arcs(arcs):
    result = []
    for l, r, i in arcs:
        if r <= l:
            continue
        if result and i == result[-1][2]:
            result[-1] = result[-1][0], r, i
        else:
            result.append((l, r, i))
    return result


def _restricted(q, keep):
    """Insert curves one by one, splitting only at pairwise intersections."""
    keep = sorted(set(map(int, keep)))
    if not keep:
        raise ValueError("empty candidate set")
    arcs = [(0.0, 1.0, keep[0])]
    for i in keep[1:]:
        parts = []
        for l, r, j in arcs:
            c, b, a = q[i] - q[j]
            x = sorted({l, r, *[s for s in roots3(c, b, a) if l < s < r]})
            for ll, rr in zip(x, x[1:]):
                m = 0.5 * (ll + rr)
                parts.append((ll, rr, i if c + m * (b + m * a) > 0 else j))
        arcs = _merge_arcs(parts)
    return arcs


def envelope(q):
    """Find active quadratics, then check dominance on every whole arc.

    The initial grid only seeds the search. A hidden winner, even on a very
    short interval, produces a positive maximum of a quadratic difference.
    """
    q = np.asarray(q, float)
    if q.ndim != 2 or q.shape[1] != 3 or not np.isfinite(q).all() or len(q) == 0:
        raise ValueError("expected nonempty N by 3 finite coefficient array")
    x = np.linspace(0.0, 1.0, 9)
    keep = set(np.argmax(value(q[:, None, :], x), axis=0).tolist())
    while True:
        arcs = _restricted(q, keep)
        extra = set()
        for l, r, k in arcs:
            peak = max_arc(q - q[k], l, r)
            i = int(np.argmax(peak))
            if peak[i] > DOM_TOL:
                if i in keep:
                    raise ArithmeticError("inconsistent root solution")
                extra.add(i)
        if not extra:
            break
        keep.update(extra)
    if arcs[0][0] != 0 or arcs[-1][1] != 1:
        raise ArithmeticError("missing endpoint")
    return arcs


def select_grid(q, n):
    if n < 1:
        raise ValueError("at least one weight required")
    s = np.linspace(0, 1, n) if n > 1 else np.array([0.5])
    return set(map(int, np.argmax(value(q[:, None, :], s), axis=0)))


def pareto(w, e, inner=False):
    """Frames that are undominated in 2 marginals or 3 Bernstein coefficients."""
    x = np.column_stack(((w * w).sum(1), (e * e).sum(1), (w * e).sum(1)))
    # Descending lexicographic order, with stable treatment of identical rows.
    order = np.lexsort((-x[:, 2], -x[:, 1], -x[:, 0]))
    if not inner:
        b = x[order, 1]
        keep = b > np.r_[-np.inf, np.maximum.accumulate(b[:-1])]
        return set(map(int, order[keep]))
    # Suffix-extrema search for the last component on the current 2D frontier.
    from bisect import bisect_left, bisect_right

    m = []
    front = []
    keep = set()
    for j in order:
        y = -x[j, 1]
        z = x[j, 2]
        k = bisect_right(m, y)
        if k > 0 and front[k - 1] >= z:
            continue
        keep.add(int(j))
        p = bisect_left(m, y)
        e0 = bisect_right(front, z)
        m[p:e0] = [y]
        front[p:e0] = [z]
    return keep


def _polymin(q, l, r):
    y = min(value(q, l), value(q, r))
    if q[2] > 0:
        x = -q[1] / (2 * q[2])
        if l < x < r:
            y = min(y, value(q, x))
    return y


def worst(q, arcs, chosen):
    """Max relative amplitude deficit, its s, true and retained controlling rows.

    Frame ratios are continuous when the full envelope is positive. Values on
    every shared arc attain extrema at endpoints or a quadratic derivative root.
    """
    chosen = sorted(set(map(int, chosen)))
    if not chosen or chosen[0] < 0 or chosen[-1] >= len(q):
        raise ValueError("invalid selection")
    ref = {int(k) for l, r, k in arcs}
    if ref.issubset(chosen):
        return 0.0, 0.0, arcs[0][2], arcs[0][2]
    if len(chosen) > 25:
        sub = [(l, r, chosen[k]) for l, r, k in envelope(q[chosen])]
    else:
        sub = _restricted(q, chosen)
    worst_y = (1.0, 0.0, arcs[0][2], sub[0][2])
    h = 0
    for l, r, k in arcs:
        p, u, v = q[k]
        if _polymin(q[k], l, r) < 1.0e-13:
            raise ArithmeticError("channel has a near-zero peak; relative metric undefined")
        while h < len(sub) and sub[h][1] <= l:
            h += 1
        j = h
        while j < len(sub) and sub[j][0] < r:
            ll, rr, i = sub[j]
            ll = max(ll, l)
            rr = min(rr, r)
            if k != i and rr > ll:
                c, b, a = q[i]
                dr = roots3(b * p - c * u, 2 * (a * p - c * v), a * u - b * v)
                for s in (ll, rr, *dr):
                    if ll <= s <= rr:
                        rat = (c + s * (b + s * a)) / (p + s * (u + s * v))
                        if rat < worst_y[0]:
                            worst_y = (rat, s, k, i)
            j += 1
    rat, s, k, i = worst_y
    return 1.0 - math.sqrt(max(0.0, rat)), float(s), int(k), int(i)


def bits(x):
    while x:
        b = x & -x
        yield b.bit_length() - 1
        x ^= b


def _encode(mask):
    return int.from_bytes(np.packbits(mask, bitorder="little").tobytes(), "little")


def constraints(q, arcs, eps):
    """Hit one frame in each feasibility cell. Endpoints follow by continuity.

    To limit the candidate count, an analytic maximum test removes inequalities
    that cannot be satisfied even once. An isolated feasible equality cannot
    help to cover any open subinterval. A strict failure at an endpoint would
    imply one nearby.
    """
    if not 0.0 < eps < 1.0:
        raise ValueError("0 < epsilon < 1 required")
    constraints = {}
    f = (1.0 - eps) ** 2
    for l, r, k in arcs:
        diff = q - f * q[k]
        idx = np.flatnonzero(max_arc(diff, l, r) >= -COVER_TOL)
        pts = {l, r}
        for c, b, a in diff[idx]:
            pts.update(float(s) for s in roots3(c, b, a) if l < s < r)
        pts = np.asarray(sorted(pts))
        s = pts[:-1] + 0.5 * np.diff(pts)
        # Retain extremely thin cells. The final independent ratio check guards
        # against numerical errors near a repeated root.
        m = value(diff[idx, None, :], s) >= -COVER_TOL
        bm = [1 << int(i) for i in idx]
        for j, x in enumerate(s):
            mask = sum(bm[i] for i in np.flatnonzero(m[:, j]))
            if not mask:
                raise ArithmeticError("empty coverage cell")
            if mask not in constraints:
                constraints[mask] = float(x)
    return constraints


def reduce_constraints(group):
    """Supersets are redundant. Keep a witness s for every irredundant row."""
    out = {}
    for mask in sorted(group, key=lambda v: (v.bit_count(), v)):
        if not any((v & mask) == v for v in out):
            out[mask] = group[mask]
    return out


def hitting_set(witness):
    """Exact minimum-cardinality transversal by dynamic programming.

    Each state is a mask of still-uncovered constraints. Branch on the shortest
    remaining constraint. At equal cost, a frame hitting a superset of another
    frame's constraints dominates the latter. Ties use the smaller row index.
    """
    rows = list(witness)
    m = len(rows)
    if not m:
        return (), 0, ()
    columns = {}
    used = 0
    disjoint = []
    for a, mask in enumerate(rows):
        if not mask:
            raise ValueError("infeasible")
        if mask & used == 0:
            disjoint.append(a)
            used |= mask
        for i in bits(mask):
            columns[i] = columns.get(i, 0) | (1 << a)

    @functools.lru_cache(None)
    def solve(needed):
        if not needed:
            return ()
        r = (needed & -needed).bit_length() - 1
        options = {}
        for i in bits(rows[r]):
            key = columns[i] & needed
            if key not in options:
                options[key] = i
        if needed in options:
            return (options[needed],)
        maximal = []
        best = None
        for key in sorted(options, key=lambda a: (-a.bit_count(), options[a])):
            if any((key & prev) == key for prev in maximal):
                continue
            maximal.append(key)
            pick = tuple(sorted((options[key],) + solve(needed ^ key)))
            if best is None or (len(pick), pick) < (len(best), best):
                best = pick
        return best

    selection = solve((1 << m) - 1)
    mask = sum(1 << i for i in selection)
    if not all(mask & c for c in rows):
        raise ArithmeticError("missed a constraint")
    return selection, solve.cache_info().currsize, tuple(disjoint)


def solve_shared(qs, arcs, eps):
    """Minimum common set with per-channel, all-weight amplitude guarantees."""
    if len(qs) != len(arcs) or not qs or len(set(map(len, qs))) != 1:
        raise ValueError("channels require equal row counts and their envelopes")
    witness = {}
    for j, (q, arc) in enumerate(zip(qs, arcs)):
        for mask, x in constraints(q, arc, eps).items():
            if mask not in witness:
                witness[mask] = (j, x)
    small = reduce_constraints(witness)
    chosen, states, disjoint = hitting_set(small)
    residual = max((*worst(q, a, chosen), j) for j, (q, a) in enumerate(zip(qs, arcs)))
    if residual[0] > eps + 3e-10:
        raise ArithmeticError(f"failed bound {residual}")
    return dict(
        chosen=chosen,
        worst=residual,
        n_unique=len(witness),
        witness=small,
        states=states,
        disjoint=disjoint,
    )
