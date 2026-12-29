"""Why the static correction helps or fails: weighted secant and orthogonal error split.

This evaluates a *previously fixed* one-harmonic update, with full target data only
in the diagnostic stage. Family-mean areas preserve harmonic orthogonality exactly.
"""

import argparse
from pathlib import Path

import numpy as np

from circumference import RepeatedSectors, predict, responses
from study import INPUT, OUT, write_to


def minimum_change(a, b):
    """Return a stack of complex rank-one updates in whitened coordinates."""
    a = np.asarray(a, complex)
    b = np.asarray(b, complex)
    d = (abs(a) ** 2).sum(-1)
    if np.min(d) <= 0:
        raise ValueError("silent reference")
    return (b - a)[:, :, None] * a[:, None, :].conj() / d[:, None, None]


def test_projection(layout, A_static, B_static, A_dyn):
    """Forecast without access to any dynamic response of B."""
    est, fit = predict(A_static, B_static, A_dyn, layout)
    D = np.sqrt([1, 1 / 3])
    a = fit["ga"] * D
    b = fit["gb"] * D
    x = fit["x"] * D
    T = minimum_change(a, b)
    diff = (T @ x[:, :, None]).squeeze(-1)
    if abs((T @ a[:, :, None]).squeeze(-1) - (b - a)).max() > 1e-10:
        raise ArithmeticError("secant condition")
    if np.max(abs(layout.restore(diff / D) - (est["pair"] - est["reuse"]))) > 1e-9:
        raise ArithmeticError("formula mismatch")
    amp = np.linalg.norm(T, axis=(-2, -1))
    ratio = np.divide(abs(b - a), abs(a), out=np.zeros_like(abs(a)), where=abs(a) > 0)
    split = ratio.max(1)
    return a, b, x, diff, amp, split


def decomp(layout, P, truth):
    """Partition true adjustment into subspace error and coefficient error."""
    a, b, x, p, amp, split = P
    D = np.sqrt([1, 1 / 3])
    dg = b - a
    y = layout.harmonic(truth) * D
    target = (truth * D)[layout.idx]
    # mean over a family's sectors, not over modes
    rms = lambda F: np.sum(abs(F) ** 2, axis=-1)
    mag = np.sum(abs(dg) ** 2, axis=1)
    oracle = np.divide(
        np.sum(dg.conj() * y, axis=1), mag, out=np.zeros(len(dg), complex), where=mag > 0.0
    )
    within = oracle[:, None] * dg
    off = target - (layout.phase[None, :, None] * y[:, None, :]).real
    residual = target - (layout.phase[None, :, None] * p[:, None, :]).real
    mismatch = rms(off).mean(1)
    transverse = 0.5 * rms(y - within)
    along = 0.5 * rms(within - p)
    all_error = rms(residual).mean(1)
    if not np.allclose(mismatch + transverse + along, all_error, rtol=1e-8, atol=1e-15):
        raise ArithmeticError("nonorthogonal components")
    return dict(
        total=all_error,
        other_harmonics=mismatch,
        other_component=transverse,
        coefficient=along,
        baseline=rms(target).mean(1),
        gain_pair=amp,
        gain_scalar=split,
    )


def main(folder):
    rows = []
    for archive, keys, dt in [
        ("sections9216", ["F103844", "C31C70", "CONC10", "STEEL40", "GRADE400"], 0.25),
        ("legacy_sections", ["IR120"], 0.05),
    ]:
        with np.load(INPUT / (archive + ".npz"), allow_pickle=False) as z:
            a = z["A100"]
            area = z["area"]
            g = RepeatedSectors(z["r"], z["angle"], area, z["zone"], 12)
            spread = np.max(abs(area[g.idx] / g.area[:, None] - 1))
            for k in keys:
                b = z[k]
                for j, frame in enumerate(z["frames"], 2):
                    result = test_projection(g, a[:2], b[:2], a[j])
                    true = (responses(b[j]) - responses(b[1])) - (responses(a[j]) - responses(a[1]))
                    val = decomp(g, result, true)
                    for group in [-1, 0, 1, 2, 3]:
                        mask = g.zone == group if group >= 0 else g.zone >= 0
                        avg = lambda s, val=val, mask=mask, g=g: np.average(
                            val[s][mask], weights=g.area[mask]
                        )
                        all_err = avg("total")
                        row = dict(
                            target=k,
                            time_s=frame * dt,
                            band="whole" if group < 0 else "R%d" % (1 + group),
                            max_sector_weight_relative_spread=spread,
                            max_pair_gain=val["gain_pair"][mask].max(),
                            max_scalar_gain=val["gain_scalar"][mask].max(),
                            mean_pair_gain=avg("gain_pair"),
                            min_ref_norm=np.linalg.norm(result[0][mask], axis=1).min(),
                            residual_rms=np.sqrt(all_err),
                            reuse_rms=np.sqrt(avg("baseline")),
                        )
                        for key in ["other_harmonics", "other_component", "coefficient"]:
                            row[key + "_rms"] = np.sqrt(avg(key))
                            row[key + "_share"] = avg(key) / all_err if all_err > 1e-14 else ""
                        rows.append(row)
    write_to(folder, "secant_error", rows)
    print(len(rows), "spatial error partitions checked")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
