"""Rebuild finite lower bounds and all quadratic inequalities from vector data.

No import from the envelope, selection or resource allocation modules. For
each trial target the candidate sets are *enlarged* by the roundoff guard.
A bound from a finite subset of necessary constraints is sufficient.
"""

import argparse
import csv
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read(d, name):
    with (d / (name + ".csv")).open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def min_cover(admissible):
    """Bit i of a state means that the i-th witness has already been hit.
    Shortest number of frames by adding each distinct coverage column once.
    """
    if not admissible or any(not x for x in admissible):
        raise ValueError("empty witness or candidate set")
    columns = defaultdict(int)
    for i, a in enumerate(admissible):
        for frame in a:
            columns[frame] |= 1 << i
    d = {0: 0}
    for mask in set(columns.values()):
        for state, distance in list(d.items()):
            nxt = state | mask
            if distance + 1 < d.get(nxt, np.inf):
                d[nxt] = distance + 1
    return d[(1 << len(admissible)) - 1]


def count_needed(y0, y1, witnesses, eps):
    admissible = []
    for cut, share in witnesses:
        if cut not in range(y0.shape[1]) or not 0 <= share <= 1:
            raise ValueError("invalid witness")
        M = (1 - share) * y0[:, cut] + share * y1[:, cut]
        a = np.hypot(M[:, 0], M[:, 1])
        ids = set(np.flatnonzero(a >= (1.0 - eps - 1.0e-10) * a.max()))
        admissible.append(ids)
    return min_cover(admissible)


def bound_residual(x, z, sel, eps):
    """All intersections of picked curves partition the domain. On each cell
    compute the maximum of (1-eps)^2 times each original square minus the
    picked maximum square by evaluating endpoints and interior maxima.
    """
    A = x[:, 0] ** 2 + x[:, 1] ** 2
    C = z[:, 0] ** 2 + z[:, 1] ** 2
    B = (x * z).sum(axis=1)
    D = np.stack([A + C - 2 * B, 2 * (B - A), A], axis=1)
    points = {0.0, 1.0}
    for i, j in combinations(sel, 2):
        for r in np.roots(D[i] - D[j]):
            if abs(r.imag) < 1.0e-9 and 0 < r.real < 1:
                points.add(float(r.real))
    worst = -np.inf
    values = sorted(points)
    for l, r in zip(values, values[1:]):
        s = 0.5 * (l + r)
        q = (1 - s) * x[sel] + s * z[sel]
        j = sel[int(np.hypot(*q.T).argmax())]
        a, b, c = (((1 - eps) ** 2) * D - D[j]).T
        best = np.maximum((a * l + b) * l + c, (a * r + b) * r + c)
        m = a < 0
        s = np.clip(-b[m] / (2 * a[m]), l, r)
        best[m] = np.maximum(best[m], (a[m] * s + b[m]) * s + c[m])
        worst = max(worst, float(best.max() / max(A.max(), C.max())))
    return worst, len(values) - 1


def main(d):
    limits = {
        int(x["budget"]): [float(x[k]) / 100 for k in ("target_low_pct", "target_high_pct")]
        for x in read(d, "allocation_summary")
    }
    if set(limits) != {1612, 2179, 2218}:
        raise ValueError("unexpected budgets")
    a = read(d, "allocation_cases")
    proof = defaultdict(list)
    for item in read(d, "allocation_witnesses"):
        proof[int(item["budget"]), item["case"]].append(
            (int(item["cut_index"]), float(item["share"]))
        )
    with np.load(ROOT / "inputs" / "moments.npz", allow_pickle=False) as z:
        data = {k: z[k] for k in z}
    cases = {
        f"{w}_{e}_{r}_{t}"
        for w, e, r, t in product(
            (x for x in data if x.startswith("W")),
            (x for x in data if x.startswith("R")),
            ("000", "180"),
            ("30", "40", "50"),
        )
    }
    if len(cases) != 630 or len(a) != len(cases) * len(limits):
        raise ValueError("missing data")
    results = []
    for K, (lo, hi) in limits.items():
        if not 0 < lo < hi < 1 or hi - lo > 5e-7:
            raise ValueError("invalid bracket")
        used = need = allocated = intervals = 0
        high = -np.inf
        seen = set()
        for item in a:
            if int(item["budget"]) != K:
                continue
            key = item["case"]
            if key in seen:
                raise ValueError("duplicate")
            seen.add(key)
            w, e, ang, t = key.split("_")
            b = 4 * (int(t) - 30)
            y1 = data[e] * (-1.0 if ang == "180" else 1.0)
            y0 = data[w][b : b + len(y1)]
            m = count_needed(y0, y1, proof[K, key], lo)
            need += m
            sel = list(map(int, item["frames"].split()))
            if (
                not sel
                or min(sel) < 0
                or max(sel) >= len(y1)
                or len(set(sel)) != len(sel)
                or len(sel) > int(item["allocation"])
                or len(sel) != int(item["selected"])
            ):
                raise ValueError("invalid selection")
            used += len(sel)
            allocated += int(item["allocation"])
            for j in range(3):
                err, n = bound_residual(y0[:, j], y1[:, j], sel, hi)
                if not np.isfinite(err) or err > 1.0e-11:
                    raise AssertionError((item, j, err))
                high = max(high, err)
                intervals += n
        if seen != cases or not used <= K < need or allocated != K:
            raise AssertionError((K, need, allocated, used, len(seen)))
        results.append(
            dict(
                budget=K,
                lower_pct=lo * 100,
                upper_pct=hi * 100,
                minimum_at_least=need,
                actual_frames=used,
                checked_intervals=intervals,
                max_normalized_residual=high,
            )
        )
        print(results[-1], flush=True)
    with (d / "allocation_verified.csv").open("w", encoding="utf8", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=ROOT / "results")
    main(p.parse_args().result_dir)
