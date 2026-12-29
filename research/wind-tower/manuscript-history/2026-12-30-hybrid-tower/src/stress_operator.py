"""Supplementary tensor-template test. Fits two real coordinates to the baseline
increments at 48 monitored points. Candidate dynamic stresses are evaluation data
only. No inference about points outside the monitored set is made by this module.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from study import INPUT, OUT, write_to


def local_stresses(S, alpha):
    """X,Y,Z with Y vertical -> radial,Y,circumferential; tensor shear."""
    a, b, d, x, y, z = np.moveaxis(S, -1, 0)
    c = np.cos(alpha)
    s = np.sin(alpha)
    return np.stack(
        (
            c * c * a + s * s * d + 2 * c * s * y,
            b,
            s * s * a + c * c * d - 2 * c * s * y,
            c * x + s * z,
            c * s * (d - a) + (c * c - s * s) * y,
            -s * x + c * z,
        ),
        -1,
    )


def vm(s):
    x, y, z, h, k, l = np.moveaxis(s, -1, 0)
    return np.sqrt(((x - y) ** 2 + (x - z) ** 2 + (y - z) ** 2) / 2 + 3 * (h * h + k * k + l * l))


def projection(template, da, mask=None):
    # Minimise the squared Frobenius norm of a symmetric tensor residual.
    if mask is None:
        mask = np.ones(template.shape[0], bool)
    wt = np.sqrt([1.0, 1.0, 1.0, 2.0, 2.0, 2.0])
    d = (da[:, mask] * wt).reshape(len(da), -1)
    g = (template[mask] * wt).reshape(-1)
    M = np.column_stack((g.real, -g.imag))
    q, _, rank, s = np.linalg.lstsq(M, d.T, rcond=None)
    if rank != 2:
        raise ValueError("insufficient static excitation")
    return q[0] + 1j * q[1], float(s[0] / s[1])


def estimates(ga, gb, ua, ub, da):
    q, cond = projection(ua, da)
    return (
        {
            "unchanged": ga + da,
            "G_reuse": gb + da,
            "projected": gb + da + (q[:, None, None] * (ub - ua)).real,
            "direct": gb + (q[:, None, None] * ub).real,
        },
        cond,
        q,
    )


def stats(label, case, basis, load, stat, A, B, t, step=500):
    ga, gb, ua, ub, ang, inner = stat
    keep = []
    summaries = []
    traces = []
    # Work in pieces to limit memory use.
    for start in range(0, len(t), step):
        a = local_stresses(A[start : start + step], ang)
        b = local_stresses(B[start : start + step], ang)
        predicted, cond, q = estimates(ga, gb, ua, ub, a)
        true = b + gb
        for region, mask in [("inner", inner), ("outer", ~inner)]:
            v = vm(true[:, mask])
            ref = v.max(1)
            for method, S in predicted.items():
                M = vm(S[:, mask])
                top = M.max(1)
                diff = S[:, mask] - true[:, mask]
                bound = vm(diff).max(1)
                err = abs(M - v).max(1)
                if np.max(err - bound) > 1e-8:
                    raise ArithmeticError("VM reverse triangle")
                worst = abs(top - ref)
                pos = np.argmax(M, axis=1)
                actual_at_pred = v[np.arange(len(v)), pos]
                keep.append(
                    (
                        region,
                        method,
                        np.column_stack(
                            [ref, top, worst, abs(M - v).mean(1), err, bound, actual_at_pred, abs(q)]
                        ),
                    )
                )
    for region in ["inner", "outer"]:
        for method in ["unchanged", "G_reuse", "projected", "direct"]:
            data = np.vstack([d for j, i, d in keep if region == j and method == i])
            if len(data) != len(t):
                raise ValueError("time alignment")
            v, w, d, mae, e, bound, a, q = data.T
            ix = v.argmax()
            ip = w.argmax()
            report = dict(
                case=case,
                load=load,
                window=basis,
                zone=region,
                method=method,
                n=len(t),
                condition_number=cond,
                true_peak=v[ix],
                predicted_peak=w[ip],
                peak_bias=w[ip] - v[ix],
                pct_bias=100 * (w[ip] / v[ix] - 1),
                time_true=t[ix],
                time_pred=t[ip],
                actual_at_selected_time_and_site=a[ip],
                selection_loss_pct=100 * (1 - a[ip] / v[ix]),
                mean_abs_peak_series=d.mean(),
                max_abs_peak_series=d.max(),
                mean_abs_all_points=mae.mean(),
                max_point_error=e.max(),
                VM_bound_max=bound.max(),
                projection_magnitude=q.max(),
            )
            summaries.append(report)
            if basis != "full":
                for k in range(0, len(t), 5):
                    traces.append(
                        dict(
                            case=case,
                            zone=region,
                            method=method,
                            time_s=t[k],
                            true_peak=v[k],
                            estimated=w[k],
                        )
                    )
    return summaries, traces


def records(path):
    with np.load(path, allow_pickle=False) as z:
        ga, gb, ua, ub, ang, inside = [z[k] for k in ("ga", "gb", "ua", "ub", "ang", "inside")]
        stat = (ga, gb, ua, ub, ang, inside)
        E = z["EQ05"].astype(float) / 1e6
        if E.shape != (2, 1700, 48, 6):
            raise ValueError("EQ shape")
        tick = 0.05 * np.arange(1700)
        yield "EQ05", "EQ05", "common", "E", stat, E[0], E[1], tick
        for j in ["S01_YM8", "S01_YP8", "S02_YM8"]:
            W = z[j].astype(float) / 1e6
            if W.shape != (2, 12000, 48, 6):
                raise ValueError("wind shape")
            cut = W[:, 600:2300]
            yield j, j, "full", "W", stat, W[0], W[1], np.arange(12000) * 0.05
            yield j, j, "common", "W", stat, cut[0], cut[1], tick + 30.0
            yield j, j + "_EQ05", "common", "WE", stat, cut[0] + E[0], cut[1] + E[1], tick + 30.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=INPUT / "monitor_transfer.npz")
    parser.add_argument("--result-dir", type=Path, default=OUT)
    cfg = parser.parse_args()
    a = []
    b = []
    for x in records(cfg.input):
        u, v = stats(*x)
        a += u
        b += v
    write_to(cfg.result_dir, "tensor_transfer", a)
    write_to(cfg.result_dir, "tensor_traces", b)
    print(len(a), "monitored application checks")


if __name__ == "__main__":
    main()
