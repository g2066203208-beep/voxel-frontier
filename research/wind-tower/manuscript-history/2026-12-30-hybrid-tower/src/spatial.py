"""Robust whole-flange peak retention given two scalar endpoints per frame.

With no admissibility assumptions beyond the measured point histories and two
endpoint maxima, the missing full-field values can be bounded sharply. The
bounds are uniform in the interpolation weight, but discrete in physical time.
The purpose is to select existing field snapshots for subsequent retrieval.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from envelope import envelope, hitting_set, max_arc, reduce_constraints, value
from study import INPUT, OUT, idx_txt, write_to

F = 0.99**2
TOL = 2.0e-11


def measurements(root):
    ans = []
    with np.load(INPUT / "site_support.npz", allow_pickle=False) as z:
        for name in sorted(z.files):
            d = z[name]
            if d.shape[1] == 4:
                v = d[:, 1]
                m = d[:, 2:].max(1)
                category = "earthquake" if name.startswith("R") else "wind"
            else:
                v = d[:, 1:3].max(1)
                m = d[:, 3:5].max(1)
                category = "combination"
            if np.max(m - v) > 1e-7:
                raise AssertionError("inconsistent support")
            i, j = v.argmax(), m.argmax()
            ans.append(
                dict(
                    case=name,
                    load=category,
                    n=len(v),
                    first_s=d[0, 0],
                    last_s=d[-1, 0],
                    full_MPa=v[i],
                    monitored_MPa=m[j],
                    full_at_monitor_MPa=v[j],
                    site_at_full_MPa=m[i],
                    full_t=d[i, 0],
                    monitor_t=d[j, 0],
                    gap_s=d[j, 0] - d[i, 0],
                    monitor_miss_pct=max(0, 100 * (1 - m[j] / v[i])),
                    time_miss_pct=max(0, 100 * (1 - v[j] / v[i])),
                    site_miss_pct=max(0, 100 * (1 - m[j] / v[j])),
                    same_time_deficit_pct=max(0, 100 * (1 - m[i] / v[i])),
                )
            )
    write_to(root, "site_support", ans)
    return ans


def change(q, l):
    c, b, a = np.moveaxis(q, -1, 0)
    return np.stack((c + l * (b + a * l), (1 - l) * (b + 2 * a * l), (1 - l) ** 2 * a), axis=-1)


def square(c, d):
    return np.column_stack((c * c, 2 * c * d, d * d))


def bounds(data, sites, start):
    t, x, y = data.T
    unit = max(x.max(), y.max()) ** 2
    if ((sites[:, :, 0].max(1) > x * x + 1.0e-6) | (sites.sum(2).max(1) > y * y + 1.0e-6)).any():
        raise ValueError("inconsistent endpoints")
    lower = change(square(x, -y - x) / unit, start)
    upper = change(square(x, y - x) / unit, start)
    m = change(sites / unit, start)
    return upper, lower[:, None, :], m


def worst_differences(top, bottom, subset=None):
    """For each majorant evaluate max_s F*upper_i² - max_j lower_j²."""
    n, k, _ = bottom.shape
    if subset is None:
        subset = range(n)
    sel = sorted(subset)
    if not sel:
        return np.full(n, np.inf), np.full(n, 0.5), 0
    q = bottom[sel].reshape(len(sel) * k, 3)
    arcs = envelope(q)
    error = np.full(n, -np.inf)
    weights = np.zeros(n)
    for l, r, j in arcs:
        diff = F * top - q[j]
        y = max_arc(diff, l, r)
        ix = np.flatnonzero(y > error)
        if not len(ix):
            continue
        error[ix] = y[ix]
        best = np.where(value(diff[ix], l) > value(diff[ix], r), l, r)
        a = diff[ix, 2]
        b = diff[ix, 1]
        peak = (a < 0) & (b + 2 * a * l > 0) & (b + 2 * a * r < 0)
        best[peak] = -b[peak] / (2 * a[peak])
        weights[ix] = best
    return error, weights, len(arcs)


def robust_selection(top, bottom):
    """A one-row constraint forces retention if no rival lower bound suffices."""
    n = len(top)
    residual, theta, _ = worst_differences(top, bottom)
    required = set(map(int, np.flatnonzero(residual > TOL)))
    must = {1 << i: (i, theta[i]) for i in sorted(required)}
    pool = {}
    rounds = 0
    selected = sorted(required)
    while True:
        rounds += 1
        err, s, _ = worst_differences(top, bottom, selected)
        remaining = sorted(set(range(n)) - set(selected))
        if not remaining or err[remaining].max() < -TOL:
            break
        count = len(pool)
        for i in remaining:
            if err[i] < -TOL:
                continue
            target = F * value(top[i], s[i])
            good = value(bottom, s[i]).max(1) >= target - 1.0e-12
            good[i] = True
            mask = int.from_bytes(np.packbits(good, bitorder="little").tobytes(), "little")
            pool.setdefault(mask, (i, s[i]))
        if len(pool) == count:
            raise ArithmeticError("stalled or near tie")
        small = reduce_constraints(pool)
        free, _, match = hitting_set(small)
        selected = sorted(required.union(free))
    proof = list(must.values())
    if pool:
        proof.extend(list(small.values())[i] for i in match)
    if len(proof) != len(selected):
        raise AssertionError("independent lower proof still needed")
    return selected, proof, len(required), rounds, err[remaining].max() if remaining else -1.0


def main(out):
    observations = measurements(out)
    summary = []
    witness = []
    with np.load(INPUT / "endpoint.npz", allow_pickle=False) as z:
        for key in sorted(k for k in z.files if not k.endswith("_ends")):
            q = z[key]
            T = z[key + "_ends"]
            for start in (0.3125, 0.55):
                top, lo, mon = bounds(T, q, start)
                both = np.concatenate((lo, mon), axis=1)
                for tag, bot in [("bounds", both), ("sites", mon), ("scalar", lo)]:
                    indices, proof, nforced, nr, worst = robust_selection(top, bot)
                    print(key, start, tag, len(T), len(indices), nforced, nr, flush=True)
                    summary.append(
                        dict(
                            case=key,
                            r_min=start,
                            method=tag,
                            n=len(T),
                            n_mandatory=nforced,
                            n_selected=len(indices),
                            n_disjoint=len(proof),
                            rounds=nr,
                            max_outside_residual=worst if len(indices) < len(T) else "",
                            selected=idx_txt(indices),
                        )
                    )
                    for i, s in proof:
                        witness.append(
                            dict(
                                case=key, r_min=start, method=tag, frame=i, r=start + s * (1 - start)
                            )
                        )
    write_to(out, "whole_plate", summary)
    write_to(out, "whole_plate_witness", witness)
    for group in ["wind", "earthquake", "combination"]:
        sub = [r for r in observations if r["load"] == group]
        for k in ["monitor_miss_pct", "time_miss_pct"]:
            y = np.array([e[k] for e in sub])
            print(group, k, len(y), np.median(y), y.max(), int((y > 1).sum()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
