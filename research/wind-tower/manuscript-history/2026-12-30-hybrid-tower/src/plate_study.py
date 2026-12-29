"""Signed bending, membrane stress and structural redistribution in a thickened flange.

Input: stresses are in MPa, thickness in m except in the explicit line-history
CSV (mm), sectional moment per unit width in kN·m/m. All area proportions refer
to the reference material plane, excluding holes, not to a failure probability.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from study import INPUT, OUT, write_to

ZONES = ["uniform", "ramp", "rest_inner", "outer"]
STAGES = ["PT", "G", "59.25", "60.50", "93.50"]


def surrogate(a0, b0, a, k):
    """No new dynamic responses enter these estimates. Values are signed bending."""
    d = a - a0
    return {
        "fixed_m": a / k**2,
        "fixed_kappa": a * k,
        "G_fixed_dm": b0 + d / k**2,
        "G_fixed_dsigma": b0 + d,
        "G_fixed_dkappa": b0 + d * k,
        "G_proportional": b0 + (b0 / a0) * d,
    }


def wmean(a, w):
    return float(np.sum(a * w) / np.sum(w))


def score(obs, ref, pred, w):
    d = pred - obs
    flips = np.sign(abs(obs) - abs(ref)) != np.sign(abs(pred) - abs(ref))
    return dict(
        mae=wmean(abs(d), w),
        rmse=np.sqrt(wmean(d**2, w)),
        maximum=abs(d).max(),
        signed_bias=wmean(d, w),
        change_direction_errors=int(flips.sum()),
        error_weight_pct=100 * wmean(flips, w),
        actual_peak=abs(obs).max(),
        predicted_peak=abs(pred).max(),
        peak_bias=abs(pred).max() - abs(obs).max(),
        at_true_peak=pred[abs(obs).argmax()],
        max_pointwise_demand_error=abs(abs(obs) - abs(pred)).max(),
    )


def passive(a0, b0, a, b, k, w):
    """Check, rather than impose, a local passive rotational-strip hypothesis."""
    Rg = b0 * k**2 / a0
    active = (Rg >= 1.0) & (Rg <= k**3)
    dk = a - a0
    x = b0 + dk / k**2
    y = b0 + dk * k
    low = np.minimum(x, y)
    up = np.maximum(x, y)
    outside = (b < low - 1e-8) | (b > up + 1e-8)
    # Classify only when both endpoints are on the same side of the absolute
    # reference threshold. A bracket through zero has minimum magnitude zero.
    mx = np.maximum(abs(x), abs(y))
    mn = np.where(x * y <= 0, 0.0, np.minimum(abs(x), abs(y)))
    dec = mx < abs(a)
    inc = mn > abs(a)
    verdict = inc | dec
    wrong = (inc & (abs(b) <= abs(a))) | (dec & (abs(b) >= abs(a)))
    return dict(
        n=len(a),
        static_admissible=int(active.sum()),
        static_admissible_area_pct=wmean(active, w) * 100,
        outside=int(outside.sum()),
        outside_area_pct=100 * wmean(outside, w),
        determinate=int(verdict.sum()),
        false_verdict=int(wrong.sum()),
        nonadmissible_static_and_wrong=int((~active & wrong).sum()),
        admissible_and_determinate=int((active & verdict).sum()),
        admissible_but_wrong=int((active & wrong).sum()),
        admissible_but_outside=int((active & outside).sum()),
        worst_violation=max(0.0, (low - b).max(), (b - up).max()),
    )


def at_line(out):
    z = np.genfromtxt(INPUT / "line5018.csv", delimiter=",", names=True, encoding="utf-8")
    t = z["time_s"]
    k0 = z["B_t_mm"] / z["A_t_mm"]
    a = 6000 * z["A_m"] / z["A_t_mm"] ** 2
    b = 6000 * z["B_m"] / z["B_t_mm"] ** 2
    a0, b0 = a[0], b[0]
    R = z["B_m"] / z["A_m"]
    eta = np.log(abs(R)) / np.log(k0)
    lam = (k0**3 - R) / (k0**3 * (R - 1))
    geom = (1 / k0**2 - 1) * a
    stat = 6000 * (z["B_m"][0] - z["A_m"][0]) / z["B_t_mm"] ** 2
    dyn = 6000 * ((z["B_m"] - z["B_m"][0]) - (z["A_m"] - z["A_m"][0])) / z["B_t_mm"] ** 2
    if np.max(abs(geom + stat + dyn - (b - a))) > 5e-10:
        raise ArithmeticError("signed terms failed")
    predictions = surrogate(a0, b0, a, k0)
    sel = t >= 30.0
    if sel.sum() != 421 or t[237] != 59.25:
        raise ValueError("window mismatch")
    detail = []
    for i in np.flatnonzero(sel):
        detail.append(
            dict(
                time=t[i],
                A=a[i],
                B=b[i],
                ratio=R[i],
                eta=eta[i],
                lambda_eff=lam[i],
                peak_demand_change=abs(b[i]) - abs(a[i]),
                geometry=geom[i],
                gravity_shift=stat[i],
                dynamic_shift=dyn[i],
                cancel_pct=-100 * (stat[i] + dyn[i]) / geom[i],
                new_initial_abs_shift=abs(b0) - abs(a0),
                increment_mismatch=(b[i] - b0) - (a[i] - a0),
                predicted_G_delta=predictions["G_fixed_dsigma"][i],
            )
        )
    summary = []
    for window, ix in [("design", t == 59.25), ("other", sel & (t != 59.25)), ("all", sel)]:
        for method, p in predictions.items():
            entry = score(b[ix], a[ix], p[ix], np.ones(ix.sum()))
            summary.append(dict(window=window, n=ix.sum(), method=method, **entry))
    write_to(out, "line_terms", detail)
    write_to(out, "line_predictions", summary)
    h = passive(a0, b0, a[sel], b[sel], k0[sel], np.ones(sel.sum()))
    h.update(case="line5018", stage="all421")
    return h


def abscount(x, y, wt):
    diff = abs(y) - abs(x)
    ar = wmean(diff > 0, wt)
    return dict(
        n=len(x),
        n_increase=int((diff > 0.0).sum()),
        increase_area_pct=100 * ar,
        increase_gt_1MPa_area_pct=100 * wmean(diff > 1.0, wt),
        decrease_gt_1MPa_area_pct=100 * wmean(diff < -1.0, wt),
        A_max=abs(x).max(),
        B_max=abs(y).max(),
        A_rms=np.sqrt(wmean(x**2, wt)),
        B_rms=np.sqrt(wmean(y**2, wt)),
        average_abs_change=wmean(diff, wt),
        minimum_change=diff.min(),
        maximum_change=diff.max(),
    )


def main(out):
    passive_rows = [at_line(out)]
    with np.load(INPUT / "sections9216.npz", allow_pickle=False) as f:
        A = f["A100"]
        B = f["F103844"]
        zone = f["zone"]
        area = f["area"]
        r = f["r"]
        theta = f["angle"]
        H = f["t1"] / f["t0"]
        t0 = f["t0"]
        t1 = f["t1"]
        if f["frames"].tolist() != [237, 242, 374]:
            raise ValueError("control times")
    if not np.allclose(A[:, :, 2], 0.006 * A[:, :, 1] / t0**2, rtol=1e-10):
        raise ArithmeticError("A sign")
    if not np.allclose(B[:, :, 2], 0.006 * B[:, :, 1] / t1**2, rtol=1e-10):
        raise ArithmeticError("B sign")
    history = np.genfromtxt(INPUT / "line5018.csv", delimiter=",", names=True)
    for u, k in enumerate([0, 237, 242, 374], 1):
        for array, key in [(A, "A"), (B, "B")]:
            observed = np.r_[history[key + "_N"][k], history[key + "_m"][k], history[key + "_vm"][k]]
            if np.max(abs(array[u, 5018, [0, 1, 3]] - observed)) > 1.0e-4:
                raise ArithmeticError("line verification")
    overview = []
    performance = []
    margin = []
    locations = []
    geometry = []
    for n, name in enumerate(ZONES):
        ids = np.where(zone == n)[0]
        aa = A[:, ids, :]
        bb = B[:, ids, :]
        w = area[ids]
        k = H[ids]
        geometry.append(
            dict(
                zone=name,
                n=len(ids),
                min_r=r[ids].min(),
                max_r=r[ids].max(),
                area_m2=w.sum(),
                min_k=k.min(),
                max_k=k.max(),
                mass_kg=np.dot(w, t1[ids] - t0[ids]) * 7850,
            )
        )

        def observe(v):
            return dict(
                membrane=v[:, 0],
                bending=v[:, 2],
                upper=v[:, 0] + v[:, 2],
                lower=v[:, 0] - v[:, 2],
                max_ip_vm=v[:, 3],
            )

        for j, stage in enumerate(STAGES):
            raw = observe(aa[j])
            mod = observe(bb[j])
            for measure, x in raw.items():
                overview.append(
                    dict(zone=name, stage=stage, measure=measure, **abscount(x, mod[measure], w))
                )
        a0 = aa[1, :, 2]
        b0 = bb[1, :, 2]
        d0 = abs(b0) - abs(a0)
        for j, stage in enumerate(STAGES[2:], 2):
            a = aa[j, :, 2]
            b = bb[j, :, 2]
            d = abs(b) - abs(a)
            change = (b - b0) - (a - a0)
            pred = b0 + (a - a0)
            dp = abs(pred) - abs(a)
            if (abs(d - dp) > abs(change) + 1e-10).any():
                raise ArithmeticError("triangle inequality")
            consistent = (
                (np.sign(a) == np.sign(a0)) & (np.sign(b) == np.sign(b0)) & (np.sign(a) == np.sign(b))
            )
            if (
                np.max(
                    abs(d[consistent] - d0[consistent] - np.sign(a[consistent]) * change[consistent]),
                    initial=0.0,
                )
                > 1.0e-10
            ):
                raise ArithmeticError("sign stability")
            valid = abs(dp) > abs(change)
            margin.append(
                dict(
                    zone=name,
                    stage=stage,
                    n=len(w),
                    same_sign=consistent.sum(),
                    G_prediction_errors=(np.sign(d) != np.sign(d0)).sum(),
                    G_signed_prediction_errors=(np.sign(dp) != np.sign(d)).sum(),
                    R_min=float((abs(dp) - abs(change)).min()),
                    max_increment_error=abs(change).max(),
                    certified_by_margin=int(valid.sum()),
                    margin_area_pct=wmean(valid, w) * 100,
                    largest_error_to_margin=float(np.max(abs(change) / np.maximum(abs(dp), 1e-12))),
                )
            )
            if n == 0:
                methods = surrogate(a0, b0, a, k)
                for label, p in methods.items():
                    performance.append(dict(stage=stage, method=label, **score(b, a, p, w)))
                h = passive(a0, b0, a, b, k, w)
                h.update(case="uniform", stage=stage)
                passive_rows.append(h)
        if n == 0:
            tol = 1e-8
            if (aa[:, :, 2] >= -tol).any() or (bb[:, :, 2] >= -tol).any():
                raise ArithmeticError("uniform sector sign differs")
            eff = bb[1, :, 1] / aa[1, :, 1]
            yes = (eff >= 1.0) & (eff <= k**3)
            for ip, i in enumerate(ids):
                q = dict(
                    line=i,
                    r_m=r[i],
                    theta_deg=theta[i],
                    anchor_offset_deg=abs((theta[i] + 5.0) % 10.0 - 5.0),
                    area_m2=w[ip],
                    d_PT=abs(bb[0, ip, 2]) - abs(aa[0, ip, 2]),
                    d_G=d0[ip],
                    R_G=eff[ip],
                    k=k[ip],
                    passive=int(yes[ip]),
                    eta_G=np.log(eff[ip]) / np.log(k[ip]),
                    lambda_G=(k[ip] ** 3 - eff[ip]) / (k[ip] ** 3 * (eff[ip] - 1)),
                )
                for j, label in enumerate(["t237", "t242", "t374"], 2):
                    x = aa[j, ip]
                    y = bb[j, ip]
                    q[label + "_d_bend"] = abs(y[2]) - abs(x[2])
                    q[label + "_d_upper"] = abs(y[0] + y[2]) - abs(x[0] + x[2])
                    q[label + "_d_VM"] = y[3] - x[3]
                locations.append(q)
    for name, data in [
        ("spatial_measures", overview),
        ("spatial_prediction", performance),
        ("plate_margin", margin),
        ("strip_diagnostic", passive_rows),
        ("uniform_lines", locations),
        ("plate_zones", geometry),
    ]:
        write_to(out, name, data)
    print(len(locations), "uniform lines;", len(overview), "field checks")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
