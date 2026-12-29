"""Compare field estimators on the six-layer study and a three-layer transfer test.

The historical EQ05 is not a member of the NEW21 family. No relocation of its
eight pre-existing common field frames is made. IR120 changes geometry and material
parameters together. Radial bands are fixed for comparison; they do not describe
the extent of the new taper in that case.
"""

import argparse
from pathlib import Path

import numpy as np

from circumference import RepeatedSectors, predict, responses
from plate_study import score, wmean
from study import INPUT, OUT, write_to


def linear_rmse(error, area):
    return float(np.sqrt(wmean(error[:, 0] ** 2 + error[:, 1] ** 2 / 3.0, area)))


def estimate(aa, v0, old, k, L):
    four, fit = predict(aa, v0, old, L)
    u = responses(old)
    g0 = responses(aa[1])
    gb = responses(v0[1])
    d = u - g0
    K = np.column_stack([k, k**2])
    scale = np.column_stack([np.ones(len(k)), k])
    return {
        **four,
        "fixed_resultants": u / K,
        "fixed_strains": u * scale,
        "G_resultants": gb + d / K,
        "G_strains": gb + d * scale,
    }, fit


def main(out):
    rows = []
    series = []
    evaluations = []
    for source, targets, dt in [
        ("sections9216", ["F103844", "CONC10", "C31C70", "STEEL40", "GRADE400"], 0.25),
        ("legacy_sections", ["IR120"], 0.05),
    ]:
        with np.load(INPUT / (source + ".npz"), allow_pickle=False) as z:
            A = z["A100"]
            area = z["area"]
            R = z["r"]
            zone = z["zone"]
            theta = z["angle"]
            layout = RepeatedSectors(R, theta, area, zone, 12)
            for target in targets:
                B = z[target]
                k = z["t1"] / z["t0"] if target in ["F103844", "IR120"] else np.ones(len(R))
                for h, frame in enumerate(z["frames"], 2):
                    estimates, fit = estimate(A[:2], B[:2], A[h], k, layout)
                    old = responses(A[h])
                    new = responses(B[h])
                    for which, mask in [
                        ("whole", R > 0),
                        ("R1", zone == 0),
                        ("R2", zone == 1),
                        ("R3", zone == 2),
                        ("R4", zone == 3),
                    ]:
                        when = dict(source=source, target=target, time_s=frame * dt, band=which)
                        wt = area[mask]
                        dA = responses(A[h]) - responses(A[1])
                        hA = layout.restore(fit["x"])
                        y = responses(B[h]) - responses(B[1]) - dA
                        # Values are thickness-averaged squared linearized hoop stress.
                        eta = 1 - (linear_rmse((dA - hA)[mask], wt) / linear_rmse(dA[mask], wt)) ** 2
                        frac_inc = (abs(new[mask, 1]) > abs(old[mask, 1])).astype(int)
                        series.append(
                            {
                                **when,
                                "first_harmonic_fraction": eta,
                                "transfer_actual_rmse": linear_rmse(y[mask], wt),
                                "increase_area_pct": wmean(frac_inc, wt) * 100,
                                "registration_m": layout.err,
                                "min_thickness_ratio": k[mask].min(),
                                "max_thickness_ratio": k[mask].max(),
                            }
                        )
                        for label, p in estimates.items():
                            ee = p - new
                            err = linear_rmse(ee[mask], wt)
                            j = dict(**when, method=label)
                            rows.append(
                                {
                                    **j,
                                    "linear_RMSE_MPa": err,
                                    "linear_error_max_MPa": float(
                                        (abs(ee[mask, 0]) + abs(ee[mask, 1])).max()
                                    ),
                                    "membrane_mae": wmean(abs(ee[mask, 0]), wt),
                                    "bend_mae": wmean(abs(ee[mask, 1]), wt),
                                    "bend_max_pt_error": abs(ee[mask, 1]).max(),
                                }
                            )
                            for measure, base, truth, pred in [
                                ("membrane", old[:, 0], new[:, 0], p[:, 0]),
                                ("bending", old[:, 1], new[:, 1], p[:, 1]),
                                ("upper", old.sum(1), new.sum(1), p.sum(1)),
                                (
                                    "lower",
                                    old[:, 0] - old[:, 1],
                                    new[:, 0] - new[:, 1],
                                    p[:, 0] - p[:, 1],
                                ),
                            ]:
                                evaluations.append(
                                    {
                                        **j,
                                        "measure": measure,
                                        **score(truth[mask], base[mask], pred[mask], wt),
                                    }
                                )
    write_to(out, "field_transfer", rows)
    write_to(out, "transfer_descriptors", series)
    write_to(out, "transfer_details", evaluations)
    print(len(series), "contexts,", len(rows), "estimates")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
