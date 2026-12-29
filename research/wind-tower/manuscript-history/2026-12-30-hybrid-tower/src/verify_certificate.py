"""Independent 1% certificates via original vector components; no import of envelope.

For each case, the lower bound contains K mutually disjoint sets of frames that
are admissible at K individual (section,share) pairs. No K-1 rows can hit all of
them.  The upper check partitions the selected envelope by all of its pairwise
intersections using NumPy's polynomial solver. On each cell, it checks every
competitor analytically, without assuming the full envelope from the study.
"""

import argparse
import csv
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read(name, d):
    with (d / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=ROOT / "results")
    r = p.parse_args().result_dir
    chosen = {
        x["case"]: sorted(int(i) for i in x["frames"].split())
        for x in read("sampling", r)
        if x["method"] == "min1"
    }
    certs = defaultdict(list)
    for x in read("witnesses", r):
        if x["budget_pct"] == "1" and x["disjoint"] == "1":
            certs[x["case"]].append((int(x["cut"]), float(x["s"])))
    if len(chosen) != 630 or set(certs) != set(chosen):
        raise ValueError("missing case")
    with np.load(ROOT / "inputs/moments.npz", allow_pickle=False) as z:
        vectors = {k: z[k] for k in z.files}
    log = []
    for case, selection in chosen.items():
        w, rid, deg, t = case.split("_")
        i0 = 4 * (int(t) - 30)
        E = vectors[rid] * (1 if int(deg) == 0 else -1)
        W = vectors[w][i0 : i0 + len(E)]
        if len(selection) != len(certs[case]):
            raise AssertionError((case, "gap"))
        if len(set(selection)) != len(selection) or not 0 <= min(selection) <= max(selection) < len(
            E
        ):
            raise AssertionError("invalid list")
        assigned = set()
        margin = math.inf
        for cut, s in certs[case]:
            j = [123, 125, 127].index(cut)
            norm = np.hypot(*((1 - s) * W[:, j] + s * E[:, j]).T)
            true = norm.max()
            acceptable = set(np.flatnonzero(norm >= (0.99 - 1.0e-10) * true))
            if not acceptable or assigned & acceptable:
                raise AssertionError((case, "overlap"))
            if len(acceptable & set(selection)) != 1:
                raise AssertionError("no distinct hit")
            assigned |= acceptable
            excluded = norm[norm < (0.99 - 1.0e-10) * true]
            if len(excluded):
                margin = min(margin, 0.99 - excluded.max() / true)
        check = -math.inf
        ncells = 0
        for j in range(3):
            x = W[:, j]
            y = E[:, j]
            A = x[:, 0] ** 2 + x[:, 1] ** 2
            B = x[:, 0] * y[:, 0] + x[:, 1] * y[:, 1]
            C = y[:, 0] ** 2 + y[:, 1] ** 2
            # Bernstein coefficients (A,B,C), converted to descending powers.
            P = np.array([A - 2 * B + C, 2 * (B - A), A]).T
            pts = {0.0, 1.0}
            for i, h in combinations(selection, 2):
                for v in np.roots(P[i] - P[h]):
                    if abs(v.imag) < 1e-9 and 0 < v.real < 1:
                        pts.add(v.real)
            pts = sorted(pts)
            for l, u in zip(pts, pts[1:]):
                ncells += 1
                s = (l + u) * 0.5
                v = (1 - s) * x[selection] + s * y[selection]
                h = selection[int(np.argmax(np.hypot(*v.T)))]
                # For every original frame f, require 0.99² * q_f - q_h <= 0.
                a, b, c = (0.99**2 * P - P[h]).T
                best = np.maximum(a * l * l + b * l + c, a * u * u + b * u + c)
                mask = a < 0
                right = np.clip(-b[mask] / (2 * a[mask]), l, u)
                best[mask] = np.maximum(best[mask], a[mask] * right**2 + b[mask] * right + c[mask])
                top = best.max() / max(A.max(), C.max())
                if top > 2.0e-10:
                    raise AssertionError((case, "upper bound", top))
                check = max(check, top)
        log.append([case, len(selection), len(certs[case]), len(assigned), margin, ncells, check])
    with (r / "verification.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            "case selected lower_bound eligible_rows min_lower_margin n_arcs max_normalized_residual".split()
        )
        w.writerows(log)
    print(
        "Cases:",
        len(log),
        "optimal total:",
        sum(x[1] for x in log),
        "lower margin:",
        min(x[4] for x in log),
        "upper residual:",
        max(x[6] for x in log),
    )


if __name__ == "__main__":
    main()
