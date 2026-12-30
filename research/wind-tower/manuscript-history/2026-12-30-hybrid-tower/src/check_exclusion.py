"""Independent pair verification using only reference projections.

For a trial pair a,b, max(|x|+|y|)=max(|x+y|,|x-y|) over the two
interpolation coefficients. Enumerate pairs and evaluate the two signed
forms on the vertices of the original (not symmetrised) query polygon.
"""

import argparse
import csv
from itertools import product
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from study import INPUT, OUT, write_to

WINDS = ("S01_YM8", "S01_YP8", "S02_YM8")
N = 600


def export(src, path):
    from calibration import coordinates, get_three

    with np.load(src, allow_pickle=False) as z:
        x = {k: get_three(z, k)[0] for k in WINDS + ("EQ05",)}
        result = {}
        for k, b in product(x, ("static", "POD")):
            w = np.vstack([x[n][:N] for n in WINDS if n != k])
            c, v = coordinates(b, w, x[k], z["ua"])
            result[k + "_" + b + "_train"] = c
            result[k + "_" + b + "_query"] = v
        np.savez_compressed(path, **result)


def brute(c, v):
    u = v[ConvexHull(v).vertices]
    score = np.inf
    a, b = np.triu_indices(len(c), 1)
    count = 0
    peak = 0.0
    for start in range(0, len(a), 8000):
        chunk = slice(start, start + 8000)
        x, y = c[a[chunk]], c[b[chunk]]
        det = np.abs(x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0])
        peak = max(peak, det.max())
        ok = det > 0
        count += int(ok.sum())

        def support(p, ok=ok):
            z = p[ok] @ np.stack((u[:, 1], -u[:, 0]))
            return abs(z).max(1)

        if ok.any():
            cost = np.maximum(support(x + y), support(x - y)) / det[ok]
            score = min(score, float(cost.min()))
    return peak, score, count


def run(out, path, comparison):
    with open(comparison, encoding="utf-8-sig") as f:
        ids = {
            (r["load"], r["basis"], r["method"]): r for r in csv.DictReader(f) if r["zone"] == "inner"
        }
    result = []
    with np.load(path, allow_pickle=False) as z:
        for k, b in product(WINDS + ("EQ05",), ("static", "POD")):
            names = [w for w in WINDS if w != k]
            C = z[k + "_" + b + "_train"]
            V = z[k + "_" + b + "_query"]
            assert C.shape == (N * len(names), 2) and V.shape == (1700 if k == "EQ05" else 12000, 2)
            area, self_best, count = brute(C, C)
            area1, visible, count1 = brute(C, V)
            assert area1 == area and count == count1
            for method, opt in [("area", area), ("candidate", self_best), ("target", visible)]:
                row = ids[k, b, method]
                assert row["train"].split() == names
                chosen = []
                for i in ("a", "b"):
                    trial = int(row[i + "_index"])
                    if row["pilot_" + i] == k or not 0 <= trial < N:
                        raise ValueError("test information leaked")
                    chosen.append(names.index(row["pilot_" + i]) * N + trial)
                a = C[chosen]
                gain = lambda q, a=a: np.abs(np.linalg.solve(a.T, q.T)).sum(0).max()
                train_gain = gain(C)
                test_gain = gain(V)
                val = (
                    abs(np.linalg.det(a))
                    if method == "area"
                    else train_gain
                    if method == "candidate"
                    else test_gain
                )
                np.testing.assert_allclose(
                    [val, train_gain, test_gain],
                    [opt, float(row["own_gain"]), float(row["gain"])],
                    atol=1e-9,
                    rtol=1e-10,
                )
                result.append(
                    dict(
                        load=k,
                        basis=b,
                        method=method,
                        candidates=len(C),
                        trials=len(C) * (len(C) - 1) // 2,
                        invertible=count,
                        criterion=val,
                        best=opt,
                        train_gain=train_gain,
                        test_gain=test_gain,
                        known_target=int(method == "target"),
                    )
                )
    write_to(out, "excluded_verified", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--export", type=Path)
    p.add_argument("--extra", type=Path)
    a = p.parse_args()
    path = INPUT / "excluded_coordinates.npz"
    if a.export:
        if not a.extra:
            p.error("--extra required for export")
        path = a.export
        export(a.extra, path)
    elif a.extra:
        tmp = a.result_dir / "coordinates_check.npz"
        export(a.extra, tmp)
        with np.load(tmp) as new, np.load(path) as old:
            for k in old:
                np.testing.assert_allclose(new[k], old[k], atol=1e-8, rtol=1e-9)
    results = a.result_dir / "excluded_load.csv" if a.extra else OUT / "excluded_load.csv"
    run(a.result_dir, path, results)
