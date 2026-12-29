"""Evaluate lower/upper bands against true field envelopes in 44 archived snapshots."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from envelope import envelope, max_arc, value
from study import INPUT, OUT, write_to


def inspect(folder, raw=None):
    rows = []
    counts = []
    with (
        np.load(INPUT / "fieldspot.npz", allow_pickle=False) as f,
        np.load(INPUT / "endpoint.npz", allow_pickle=False) as z,
    ):
        data = np.load(raw, allow_pickle=False) if raw else None
        for item in sorted(f.files):
            record, i = item.split("_f")
            frame = int(i)
            qa = f[item][:, 2:]
            m = z[record][frame]
            t, a, b = z[record + "_ends"][frame]
            scale = max(a, b) ** 2
            upper = np.array([a * a, 2 * a * (b - a), (b - a) ** 2])
            lo = np.array([a * a, -2 * a * (a + b), (a + b) ** 2])
            low = np.vstack([lo, m])
            pieces = envelope(qa / scale)
            largest_low = -np.inf
            largest_high = -np.inf
            if data is not None:
                full = data[item]
                if full.shape != (55296, 3):
                    raise ValueError("unexpected IP count")
            for l, r, j in pieces:
                largest_low = max(largest_low, max_arc((low - qa[j]) / scale, l, r).max())
                largest_high = max(largest_high, max_arc(((qa[j] - upper) / scale)[None], l, r).max())
                if data is not None:
                    if max_arc((full - qa[j]) / scale, l, r).max() > 1.0e-11:
                        raise ArithmeticError("hidden full-field winner")
            if max(largest_low, largest_high) > 1.0e-11:
                raise ArithmeticError("field outside bounds")
            counts.append(
                dict(
                    record=record,
                    frame=frame,
                    arcs=len(pieces),
                    lower_residual=largest_low,
                    upper_residual=largest_high,
                )
            )
            for r in (0.3125, 0.55, 0.75, 1.0):
                true = np.sqrt(value(qa, r).max())
                predicted = np.sqrt(value(m, r).max())
                lb = max(predicted, abs((1 - r) * a - r * b))
                ub = (1 - r) * a + r * b
                rows.append(
                    dict(
                        record=record,
                        frame=frame,
                        t_s=t,
                        r=r,
                        true_MPa=true,
                        monitored_MPa=predicted,
                        lower_MPa=lb,
                        upper_MPa=ub,
                        spatial_pct=100 * (1 - predicted / true),
                        gap_pct=100 * (ub - lb) / true,
                        upper_excess_pct=100 * (ub / true - 1),
                    )
                )
        if data is not None:
            data.close()
    if len(counts) != 44:
        raise ArithmeticError("archive incomplete")
    write_to(folder, "fieldspot", rows)
    write_to(folder, "fieldspot_proof", counts)
    print(
        "Full-field intervals verified",
        len(counts),
        "snapshots",
        sum(q["arcs"] for q in counts),
        "arcs.",
    )
    for r in [0.3125, 0.55, 0.75, 1.0]:
        x = [b for b in rows if b["r"] == r]
        print(
            r,
            *[
                (k, np.median([j[k] for j in x]), max(j[k] for j in x))
                for k in ["spatial_pct", "upper_excess_pct", "gap_pct"]
            ],
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--full", type=Path)
    args = p.parse_args()
    inspect(args.result_dir, args.full)
