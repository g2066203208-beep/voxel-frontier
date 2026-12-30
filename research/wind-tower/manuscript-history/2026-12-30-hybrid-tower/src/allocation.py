"""Pool fixed per-case reading costs into a total minimax frame budget.

A capacity k can omit some of the frames used at capacity k-1. Only the
optimal values, not the selected sets, need be monotone. Counts and losses
are for the archived time grid, with load share varying continuously.
"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from envelope import coefficients, envelope, select_grid, solve_shared, worst
from sensitivity import minimax
from study import OUT, idx_txt, names, rows, write_to

BUDGETS = (1612, 2179, 2218)
TOL = 3.0e-7


def make_problem(w, e):
    qs = [coefficients(w[:, j], e[:, j])[0] for j in range(w.shape[1])]
    return qs, [envelope(q) for q in qs]


def frontier(arg):
    key, w, e = arg
    case = names(key)
    qs, arcs = make_problem(w, e)
    exact = sorted({i for a in arcs for _, _, i in a})
    sizes = {n: len(set.union(*(select_grid(q, n) for q in qs))) for n in (3, 9)}
    # A growing greedy set is only used to start the independent bisections.
    chosen = [int(np.linalg.norm(w[:, 1] + e[:, 1], axis=1).argmax())]
    curve = []
    for k in range(1, len(exact) + 1):
        if k == len(exact):
            lo, hi, sol = 0.0, 0.0, tuple(exact)
        else:
            lo, hi, sol = minimax(qs, arcs, tuple(sorted(chosen)), tol=TOL)
        if len(sol) > k or hi - lo > TOL + 1e-8:
            raise ArithmeticError((case, k, lo, hi))
        curve.append(
            dict(
                case=case,
                k=k,
                lo_pct=lo * 100,
                hi_pct=hi * 100,
                selected=len(sol),
                frames=idx_txt(sol),
                grid3=sizes[3],
                grid9=sizes[9],
            )
        )
        if k < len(exact):
            gap, s, i, pick, j = max(
                (*worst(q, a, chosen), j) for j, (q, a) in enumerate(zip(qs, arcs))
            )
            if i in chosen:
                i = next(i for i in exact if i not in chosen)
            chosen.append(i)
    # Use tighter feasible sets from smaller capacities whenever there are ties.
    for a, b in zip(curve, curve[1:]):
        if b["hi_pct"] > a["hi_pct"]:
            for col in ["hi_pct", "selected", "frames"]:
                b[col] = a[col]
    for i in range(len(curve) - 2, -1, -1):
        curve[i]["lo_pct"] = max(curve[i]["lo_pct"], curve[i + 1]["lo_pct"])
    for x in curve:
        if x["hi_pct"] + 1e-7 < x["lo_pct"]:
            raise ArithmeticError(x)
    return curve


def pool(curves, K):
    """Sorted loss thresholds, descending, with lower k first on ties."""
    if K < len(curves) or K > sum(len(c) for c in curves.values()):
        raise ValueError("budget outside the useful range")
    allopts = [(r["hi_pct"], r["lo_pct"], name, r["k"]) for name, c in curves.items() for r in c[:-1]]
    events = sorted(allopts, key=lambda x: (-x[0], x[3], x[2]))
    n = K - len(curves)
    assignments = Counter(c for _, _, c, _ in events[:n])
    plan = [c[assignments[name]] for name, c in curves.items()]
    hi = max(x["hi_pct"] for x in plan)
    lo = sorted((e[1] for e in events), reverse=True)[n] if n < len(events) else 0.0
    if sum(x["k"] for x in plan) != K or (n < len(events) and hi != events[n][0]):
        raise AssertionError("event index")
    return plan, lo, hi


def breakdown(curves, K):
    plan, lo, hi = pool(curves, K)
    critical = max(plan, key=lambda x: x["hi_pct"])
    common = {"budget": K, "target_low_pct": max(0.0, lo - 5e-6), "target_high_pct": hi + 5e-6}
    moves = []
    for rec in plan:
        c = rec["case"]
        r = curves[c]
        grid_count = r[0]["grid3" if K == 1612 else "grid9"]
        fixed = r[min(grid_count, len(r)) - 1]
        x = dict(
            **common,
            case=c,
            allocation=rec["k"],
            selected=rec["selected"],
            frames=rec["frames"],
            error_pct=rec["hi_pct"],
            benchmark_budget=grid_count,
            benchmark_opt_pct=fixed["hi_pct"],
            difference=rec["k"] - grid_count,
        )
        moves.append(x)
    x = [m["error_pct"] for m in moves]
    summary = dict(
        **common,
        critical=critical["case"],
        bracket_pct=hi - lo,
        observed_hi_pct=hi,
        sum_selected=sum(p["selected"] for p in plan),
        over_one=sum(v > 1 + 1e-9 for v in x),
        p95_pct=np.percentile(x, 95),
        reduced_cases=sum(t["difference"] < 0 for t in moves),
        increased_cases=sum(t["difference"] > 0 for t in moves),
        extra=sum(max(0, t["difference"]) for t in moves),
        released=sum(max(0, -t["difference"]) for t in moves),
        fixed_max_pct=max(t["benchmark_opt_pct"] for t in moves),
        fixed_over_one=sum(t["benchmark_opt_pct"] > 1 + 1e-9 for t in moves),
    )
    return moves, summary


def prove(args):
    key, w, e, targets = args
    qs, arcs = make_problem(w, e)
    proof = []
    for K, l in targets:
        solution = solve_shared(qs, arcs, l / 100)
        # All irredundant rows are given. The verifier never needs to trust their count.
        for mask, (j, s) in solution["witness"].items():
            proof.append(
                dict(
                    budget=K,
                    case=names(key),
                    cut_index=j,
                    share=s,
                    lower_target_pct=l,
                    min_required=len(solution["chosen"]),
                )
            )
    return proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--result-dir", type=Path, default=OUT)
    opt = parser.parse_args()
    root = opt.result_dir
    curves = {}
    with ProcessPoolExecutor(max_workers=opt.workers) as executor:
        for i, c in enumerate(executor.map(frontier, rows())):
            curves[c[0]["case"]] = c
            if (i + 1) % 100 == 0:
                print("computed", i + 1, flush=True)
        assert len(curves) == 630
        write_to(root, "allocation_frontiers", [x for c in curves.values() for x in c])
        summary = []
        moves = []
        targets = []
        for K in BUDGETS:
            m, r = breakdown(curves, K)
            targets.append((K, r["target_low_pct"]))
            summary.append(r)
            moves.extend(m)
            print("budget", K, r["target_low_pct"], r["target_high_pct"], r["critical"], flush=True)
        write_to(root, "allocation_summary", summary)
        write_to(root, "allocation_cases", moves)
        proofs = []
        for g in executor.map(prove, ((*args, targets) for args in rows())):
            proofs.extend(g)
        write_to(root, "allocation_witnesses", proofs)


if __name__ == "__main__":
    main()
