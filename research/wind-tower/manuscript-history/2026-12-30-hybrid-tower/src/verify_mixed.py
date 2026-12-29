"""Independent proof of the 1% mixed-block results.

Uses no selection routines. For an interval, choose the highest retained curve
at its midpoint. It suffices to bound every raw competitor by that one curve on
the ENTIRE interval. If this test is inconclusive, bisect. The lower bound is
a matching of disjoint candidate-block sets at individual weights. Each case
has a strict numerical margin. --response also verifies discarded curves.
"""

import argparse
import csv
import math
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INP = ROOT / "inputs"
OUT = ROOT / "results"


def loadref(directory, tab):
    with (directory / (tab + ".csv")).open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def moment_coeff(w, e):
    x = w + 0.3125 * e
    d = e * 0.6875
    return np.column_stack(
        [np.einsum("ij,ij->i", x, x), 2 * np.einsum("ij,ij->i", x, d), np.einsum("ij,ij->i", d, d)]
    )


def VM_sq(s):
    a, b, c, d, e, f = np.moveaxis(s, -1, 0)
    return 0.5 * ((a - b) ** 2 + (b - c) ** 2 + (a - c) ** 2) + 3 * (d * d + e * e + f * f)


def verify_ch(q, block, keep, weights):
    q = q / np.maximum(q[:, 0], q.sum(axis=1)).max()
    subset = q[np.isin(block, keep)]
    occupied = []
    smallest = 1.0
    for r in weights:
        s = (r - 0.3125) / 0.6875
        allv = np.sqrt(np.maximum(0.0, q[:, 0] + q[:, 1] * s + q[:, 2] * (s * s)))
        good = allv >= (0.99 - 1.0e-10) * allv.max()
        obj = set(block[good].tolist())
        occupied.append(obj)
        if (~good).any():
            smallest = min(smallest, 0.99 - allv[~good].max() / allv.max())
    pending = [(0.0, 1.0)]
    checked = 0
    maximum = -np.inf
    if len(subset) == 0:
        raise AssertionError("selected block is empty")
    while pending:
        l, r = pending.pop()
        m = 0.5 * (l + r)
        h = np.argmax(subset[:, 0] + m * (subset[:, 1] + m * subset[:, 2]))
        # Difference polynomial, all original curves against one selected curve.
        u, v, w = (0.9801 * q - subset[h]).T
        peak = np.maximum(u + l * (v + l * w), u + r * (v + r * w)).max()
        ix = (w < 0) & (v + 2 * l * w > 0) & (v + 2 * r * w < 0)
        if ix.any():
            peak = max(peak, np.max(u[ix] - v[ix] ** 2 / (4 * w[ix])))
        if peak <= -1.0e-12:
            maximum = max(maximum, peak)
            checked += 1
        elif r - l > 1.0e-12:
            pending.extend([(l, m), (m, r)])
        else:
            raise AssertionError(("no strict proof", peak, l, r))
    return occupied, checked, maximum, smallest


def verify_case(arg):
    ident, w, e, local, pick, weights = arg
    names = ["C31", "FL", "S01", "inner", "outer"]
    defs = [(moment_coeff(w[:, j], e[:, j]), np.arange(len(w))) for j in range(3)]
    if isinstance(local, dict):
        for name in names[3:]:
            z = local[name]
            defs.append((z[:, 2:], z[:, 0].astype(int)))
    else:
        A, D, interior = local
        for region in (interior, ~interior):
            a = A[:, region].reshape(-1, 6)
            b = D[:, region].reshape(-1, 6)
            q0 = VM_sq(a + 0.3125 * b)
            q2 = VM_sq(0.6875 * b)
            q1 = VM_sq(a + b) - q0 - q2
            defs.append(
                (np.column_stack([q0, q1, q2]), np.repeat(np.arange(len(A)) // 5, int(region.sum())))
            )
    assigned = set()
    nmatch = 0
    ncell = 0
    upper = -math.inf
    lower = math.inf
    for name, (q, block) in zip(names, defs):
        witness, cells, top, slack = verify_ch(q, block, pick, weights.get(name, []))
        ncell += cells
        upper = max(upper, top)
        lower = min(lower, slack)
        for eligible in witness:
            if eligible & assigned or len(eligible & set(pick)) != 1:
                raise AssertionError((ident, "invalid matching"))
            assigned |= eligible
            nmatch += 1
    if nmatch != len(pick):
        raise AssertionError((ident, "nonmatching lower bound"))
    return [ident, len(pick), nmatch, ncell, lower, upper]


def gen(cfg):
    wt = defaultdict(lambda: defaultdict(list))
    for x in loadref(cfg.result_dir, "mixed_witness"):
        if int(x["disjoint"]):
            wt[x["case"]][x["channel"]].append(float(x["r"]))
    arr = loadref(cfg.result_dir, "mixed_blocks")
    if len(arr) != 630:
        raise AssertionError("expected 630 cases")
    with np.load(INP / "moments.npz", allow_pickle=False) as z:
        mom = {k: z[k] for k in z.files}
    with np.load(cfg.response or INP / "stress_frontier.npz", allow_pickle=False) as z:
        if cfg.response:
            data = {k: z[k] for k in z.files}
        for rec in arr:
            ident = rec["case"]
            wind, quake, p, t = ident.split("_")
            sign = 1 if int(p) == 0 else -1
            j = (int(t) - 30) * 4
            e = sign * mom[quake]
            w = mom[wind][j : j + len(e)]
            if cfg.response:
                d = data[quake].astype(float) * sign / 1e6
                a = data[wind][j * 5 : j * 5 + len(d)].astype(float) / 1e6 + data["g"]
                loc = (a, d, data["inside"])
            else:
                loc = {key: z[ident + "_" + key] for key in ["inner", "outer"]}
            yield ident, w, e, loc, list(map(int, rec["picked"].split())), dict(wt[ident])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--response", type=Path)
    cfg = p.parse_args()
    rows = []
    stream = gen(cfg)
    with ProcessPoolExecutor(cfg.workers) as ex:
        while True:
            part = list(islice(stream, 2 * cfg.workers))
            if not part:
                break
            rows.extend(ex.map(verify_case, part))
            if len(rows) % 150 == 0:
                print(len(rows), flush=True)
    name = "verified_mixed_raw.csv" if cfg.response else "verified_mixed.csv"
    with (cfg.result_dir / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "case n_selected lower_bound checked_intervals lower_margin max_normalized_residual".split()
        )
        w.writerows(rows)
    print(
        len(rows),
        "cases",
        sum(v[1] for v in rows),
        "blocks",
        min(v[-2] for v in rows),
        max(v[-1] for v in rows),
    )


if __name__ == "__main__":
    main()
