"""Sensitivity to the coefficient range, frame count and frame selection baseline.

The minimax brackets compare solutions at exactly the same case-specific budget.
A solution with fewer distinct rows can be padded by arbitrary unused rows without
enlarging the error. No claim is made about time-domain peaks between outputs.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor

from envelope import (
    coefficients,
    constraints,
    envelope,
    hitting_set,
    reduce_constraints,
    select_grid,
    worst,
)
from study import OUT, idx_txt, names, rows, write_to


def minset(qs, arcs, eps, mask=None):
    all_masks = {}
    for q, a in zip(qs, arcs):
        for k, s in constraints(q, a, eps).items():
            key = k if mask is None else k & mask
            if not key:
                raise ValueError("empty restricted set")
            all_masks[key] = s
    return hitting_set(reduce_constraints(all_masks))[0]


def minimax(qs, arcs, upper_choice, tol=2.0e-7):
    """Bracket the least worst-case amplitude error at this frame count."""
    score = lambda c: max(worst(q, a, c)[0] for q, a in zip(qs, arcs))
    K = len(upper_choice)
    exact = {i for a in arcs for l, r, i in a}
    if len(exact) <= K:
        return 0.0, 0.0, tuple(sorted(exact))
    hi = score(upper_choice)
    lo = 0.0
    solution = upper_choice
    while hi - lo > tol:
        eps = (lo + hi) / 2
        test = minset(qs, arcs, eps)
        if len(test) > K:
            lo = eps
        else:
            hi = eps
            solution = test
    achieved = score(solution)
    if not (lo - 1.0e-8 <= achieved <= hi + 1.0e-8):
        raise ArithmeticError("failed minimax bracket")
    return lo, achieved, tuple(sorted(solution))


def challenge(arg):
    key, w, e = arg
    case = names(key)
    qs = [coefficients(w[:, j], e[:, j])[0] for j in range(3)]
    arcs = [envelope(q) for q in qs]
    exact = {k for a in arcs for l, r, k in a}
    pick = lambda n: set.union(*(select_grid(q, n) for q in qs))
    losses = lambda c: max((*worst(q, a, c), j) for j, (q, a) in enumerate(zip(qs, arcs)))
    eps = 0.01
    full = minset(qs, arcs, eps)
    # Greedy exchange: start at W-only and E-only, add the true peak frame for
    # the largest current miss, then reverse-delete redundant rows.
    greedy = sorted(pick(2))
    while True:
        err, s, i, h, j = losses(greedy)
        if err <= eps + 5.0e-12:
            break
        if i in greedy:
            raise ArithmeticError("exchange stalled")
        greedy.append(i)
    ng = len(greedy)
    for i in reversed(greedy.copy()):
        reduced = [k for k in greedy if k != i]
        if reduced and losses(reduced)[0] <= eps + 5.0e-12:
            greedy = reduced
    only = minset(qs, arcs, eps, mask=sum(1 << i for i in exact))
    uni = pick(9)
    lo, ach, c = minimax(qs, arcs, uni)
    if len(full) > min(len(only), len(greedy)):
        raise ArithmeticError("inconsistent lower bound")
    low, hi, which = minimax(qs, arcs, full)
    res = dict(
        case=case,
        speed=key[0][1:3],
        n_all=len(w),
        n_exact=len(exact),
        n_1=len(full),
        n_greedy=ng,
        n_greedy_pruned=len(greedy),
        n_envelope_only=len(only),
        n_grid9=len(uni),
        grid9_miss_pct=100 * losses(uni)[0],
        mm9_lo_pct=100 * lo,
        mm9_hi_pct=100 * ach,
        mm9_frames=idx_txt(c),
        mm1_lo_pct=100 * low,
        mm1_hi_pct=100 * hi,
        mm1_frames=idx_txt(which),
    )
    # Restrict share by affine reparametrization, without extrapolating the input.
    for i, (l, r) in enumerate([(0.5, 1.30 / 2.28), (0.55 / 1.55, 1.30 / 2.28), (0.25, 0.75)]):
        w1 = w * (1 - l) + e * l
        e1 = w * (1 - r) + e * r
        nq = [coefficients(w1[:, j], e1[:, j])[0] for j in range(3)]
        na = [envelope(q) for q in nq]
        ms = minset(nq, na, eps)
        end = set.union(*(select_grid(q, 2) for q in nq))
        left = set(int(q[:, 0].argmax()) for q in nq)
        ex = {k for a in na for l0, r0, k in a}
        for label, subset in [("left", left), ("end", end), ("min", ms)]:
            res[f"range{i}_{label}_n"] = len(subset)
            res[f"range{i}_{label}_pct"] = max(worst(q, a, subset)[0] for q, a in zip(nq, na)) * 100
        res[f"range{i}_exact_n"] = len(ex)
    return res


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--result-dir", type=type(OUT), default=OUT)
    opts = p.parse_args()
    z = []
    with ProcessPoolExecutor(opts.workers) as ex:
        for j, r in enumerate(ex.map(challenge, rows(), chunksize=2)):
            z.append(r)
            if (j + 1) % 50 == 0:
                print("checked", j + 1, flush=True)
    write_to(opts.result_dir, "robustness", z)


if __name__ == "__main__":
    main()
