"""Independent feasibility and lower-bound checks for endpoint-informed retrieval.

No envelope construction and no combinatorial optimisation are used. Each accepted
interval has one retained lower curve that beats every omitted chord throughout.
An independent fractional-program calculation gives the worst admissible loss.
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def certified(kept, ends, left, threshold):
    if not len(ends):
        return 0, -np.inf
    a = ends[:, 0]
    b = ends[:, 1] - a
    todo = [(left, 1.0)]
    n = 0
    residual = -np.inf
    sq = ends.max() ** 2
    while todo:
        l, r = todo.pop()
        h = (l + r) / 2
        p, t, z = kept.T
        j = np.argmax(p + h * (t + h * z))
        c = threshold * a * a - p[j]
        d = threshold * 2 * a * b - t[j]
        e = threshold * b * b - z[j]
        points = [(c + l * (d + e * l)).max(), (c + r * (d + e * r)).max()]
        valid = (e < 0) & (d + 2 * e * l > 0) & (d + 2 * e * r < 0)
        if valid.any():
            points.append((c[valid] - 0.25 * d[valid] ** 2 / e[valid]).max())
        peak = max(points) / sq
        if peak < -1.0e-13:
            n += 1
            residual = max(residual, peak)
        elif r - l > 1.0e-12:
            todo.extend([(l, h), (h, r)])
        else:
            raise ArithmeticError(("no negative residual", peak, l, r))
    return n, residual


def adverse(kept, ends, left):
    """For each possible missed frame minimise max_k q_k(r)/U_i(r)^2.

    Set y=r/U_i. Then both 1/U_i and r/U_i are affine in y and each
    squared ratio is convex. Order in y coincides with order in r. The
    sign of any active derivative suffices to bracket a minimiser.
    """
    if not len(ends):
        return 1.0, left, -1
    p, t, z = kept.T
    a = ends[:, 0]
    b = ends[:, 1] - a
    if np.min(ends) <= 0:
        raise AssertionError("positive endpoints required")
    lo = np.full(len(a), float(left))
    hi = np.ones_like(lo)
    for _ in range(46):
        h = (lo + hi) / 2
        q = p[None] + h[:, None] * (t[None] + h[:, None] * z[None])
        j = q.argmax(axis=1)
        inc = (t[j] * a - 2 * p[j] * b) + h * (2 * z[j] * a - t[j] * b) >= 0
        hi[inc] = h[inc]
        lo[~inc] = h[~inc]
    v = np.sqrt(q.max(1)) / (a + h * b)
    i = v.argmin()
    return float(v[i]), float(h[i]), int(i)


def load(d, k):
    with (d / (k + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def run(d):
    table = load(d, "whole_plate")
    weights = defaultdict(list)
    for j in load(d, "whole_plate_witness"):
        weights[j["case"], j["r_min"], j["method"]].append((int(j["frame"]), float(j["r"])))
    unique = set()
    rows = []
    with np.load(ROOT / "inputs" / "endpoint.npz", allow_pickle=False) as z:
        for rec in table:
            key = rec["case"]
            method = rec["method"]
            low = rec["r_min"]
            left = float(low)
            uid = (key, low, method)
            if uid in unique:
                raise AssertionError("duplicate")
            unique.add(uid)
            pts = z[key + "_ends"]
            ends = pts[:, 1:]
            a, b = ends.T
            s = z[key]
            rev = np.stack([a**2, -2 * a * (a + b), (a + b) ** 2], 1)[:, None]
            g = {"scalar": rev, "sites": s, "bounds": np.concatenate([rev, s], 1)}[method]
            chosen = list(map(int, rec["selected"].split()))
            occupied = set()
            outside_margin = np.inf
            for i, r in weights[uid]:
                if not (left <= r <= 1.0 and 0 <= i < len(pts)):
                    raise AssertionError("invalid witness")
                v = g[:, :, 0] + r * (g[:, :, 1] + r * g[:, :, 2])
                goal = 0.99 * ((1 - r) * a[i] + r * b[i])
                diff = np.sqrt(np.maximum(v.max(1), 0)) / goal - 1
                ok = set(map(int, np.flatnonzero(diff >= -1.0e-10))) | {i}
                if occupied & ok or len(set(chosen) & ok) != 1:
                    raise AssertionError("invalid disjoint proof")
                if len(ok) < len(v):
                    diff[list(ok)] = -np.inf
                    outside_margin = min(outside_margin, -diff.max())
                occupied |= ok
            n = len(weights[uid])
            if n != len(chosen) or int(rec["n_selected"]) != len(chosen) or len(set(chosen)) != n:
                raise AssertionError("lower bound failure")
            other = np.setdiff1d(np.arange(len(pts)), chosen)
            ref = g[chosen].reshape(-1, 3)
            nc, margin = certified(ref, ends[other], left, 0.9801)
            ratio, r, i = adverse(ref, ends[other], left)
            if ratio < 0.99:
                raise ArithmeticError("ratio check failed")
            row = dict(
                case=key,
                r_min=left,
                method=method,
                count=n,
                lower_bound=n,
                n_intervals=nc,
                lower_margin="" if np.isinf(outside_margin) else outside_margin,
                max_residual="" if not len(other) else margin,
                sup_loss_pct=max(0.0, 100 * (1 - ratio)),
                critical_r=r if len(other) else "",
                largest_challenger_s=pts[other[i], 0] if len(other) else "",
            )
            if key.startswith("W") and method == "bounds":
                mid = 234
                rest = np.setdiff1d(np.arange(len(pts)), [mid])
                rat, critical, k = adverse(g[mid], ends[rest], left)
                row.update(
                    monitor_only_worst_pct=max(0.0, 100 * (1 - rat)),
                    adverse_r=critical,
                    adverse_t=pts[rest[k], 0],
                )
            rows.append(row)
    if len(rows) != 54 or set(weights.keys()) != unique:
        raise AssertionError("missing scenarios")
    with (d / "whole_plate_verification.csv").open("w", encoding="utf-8", newline="") as f:
        wt = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for b in rows for k in b)))
        wt.writeheader()
        wt.writerows(rows)
    print("Certified", len(rows), "comparisons", max(b["sup_loss_pct"] for b in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=ROOT / "results")
    run(p.parse_args().result_dir)
