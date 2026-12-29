"""Y-vertical tower. Separate observed rotation changes from displacement mismatch.

The discrete identity uses no constitutive law. The diagnostic integration
of signed bending moment uses E of each material, without fitting to any U.
Archive coordinates and rings use metres; signed moment increments use N m.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from study import INPUT, OUT, write_to

TERMS = ("C01_30", "C31", "plate", "S01", "S02_04", "jumps", "remainder", "base")
END_FACES = [0, 30, 31, 32, 33, 36]


def geometry(points=8):
    """Thin-slice quadrature for a gross annulus, with a polygon sensitivity."""
    g = pd.read_csv(INPUT / "tower_sections.csv")
    a = g.iloc[:-1].reset_index(drop=True)
    b = g.iloc[1:].reset_index(drop=True)
    keep = a.i == b.i
    a = a[keep].reset_index(drop=True)
    b = b[keep].reset_index(drop=True)
    assert len(a) == 143
    lo, hi = (x.height_m.to_numpy() for x in (a, b))
    assert np.all(hi > lo) and np.max(abs(hi[:-1] - lo[1:])) < 1.0e-6
    idx, wt = np.polynomial.legendre.leggauss(points)

    def interp(field):
        x, y = (z[field].to_numpy()[:, None] for z in (a, b))
        return (x + y) * 0.5 + (y - x) * 0.5 * idx

    ri, ro = interp("inner_m"), interp("outer_m")
    ei = (ro**4 - ri**4) * np.pi * 0.25 * a.E_GPa.to_numpy()[:, None] * 1.0e9
    z = interp("height_m")
    assert np.all(ei > 0)
    A = (hi - lo)[:, None] * wt * 0.5 / ei
    n = a.polygon.to_numpy()
    # Regular polygons at the same circumradii. Retain the annulus for the flange.
    phi = 2 * np.pi / np.where(n > 0, n, 48)
    corr = np.where(n > 0, np.sin(phi) * (2 + np.cos(phi)) / (3 * phi), 1.0)
    a["z1"] = hi
    a["z_mid"] = (lo + hi) / 2
    a["faceted"] = corr
    a["bending"] = (A * (158 - z)).sum(1)
    a["rotation"] = A.sum(1)
    for H in [158, 160]:
        a["flex" + str(H)] = (A * (H - z) ** 2 * 1.0e6).sum(1)
    return a


def static(a):
    rows = []
    for h in [158, 160]:
        for label, factor in [("annulus", np.ones(len(a))), ("polygon", a.faceted.to_numpy())]:
            u = a["flex" + str(h)].to_numpy() / factor
            ref = 1.144802 if h == 158 else 1.202774
            for n, cut in [("total", (0, 36)), *zip(TERMS[:5], zip(END_FACES, END_FACES[1:]))]:
                val = u[(a.i > cut[0]) & (a.i <= cut[1])].sum()
                rows.append(
                    dict(
                        level=h,
                        shape=label,
                        part=n,
                        mm_per_kN=val,
                        percent=100 * val / u.sum(),
                        total_kN_per_m=1000.0 / u.sum(),
                        R57_mm=ref,
                        total_difference_pct=100 * (u.sum() / ref - 1),
                    )
                )
    return rows


def horiz(pair):
    """X,Z components of theta cross e_Y, likewise for moment."""
    return np.stack([-pair[..., 1], pair[..., 0]], axis=-1)


def kinematic(z, u, s):
    """Exact telescoping identity on ordered end rings, including duplicate heights."""
    dz = np.diff(z)
    if dz.min() < -1.0e-9:
        raise ValueError("descending rings")
    v = np.diff(u, axis=1)
    dr = np.diff(s, axis=1)
    avg = 0.5 * (s[:, 1:] + s[:, :-1])
    H = z[-1]
    b = dr * (H - 0.5 * (z[1:] + z[:-1]))[None, :, None]
    e = v - avg * dz[None, :, None]
    base = u[:, 0] + (H - z[0]) * s[:, 0]
    if np.max(abs(u[:, -1] - base - (b + e).sum(axis=1))) > 2.0e-10:
        raise ArithmeticError("geometric sum failed")
    return b, e, base


def compact(z, zs, r, m, a):
    if np.max(np.abs(z[2::2] - z[1:-1:2])) > 1.0e-5:
        raise ValueError("noncoincident nominal ring elevations")
    z = np.round(z, 4)
    assert np.array_equal(z[2::2], z[1:-1:2])
    # Gross annulus; three plate cuts are specified at 20/50/80% rather
    # than at exact Gauss or third-layer midpoints. Use each on its own layer.
    assert np.max(abs(zs - a.z_mid)) < 0.0034
    assert (np.abs(zs - a.z_mid)[a.i != 32]).max() < 1.0e-5
    assert np.allclose(z[1::2], a.groupby("i").z1.last(), atol=2.0e-5, rtol=0.0)
    assert r.shape[1:] == (72, 4) and m.shape[1:] == (143, 2) and len(r) == len(m)
    U = r[:, :, :2]
    S = horiz(r[:, :, 2:])
    B, E, base = kinematic(z, U, S)
    cuts = np.stack(
        [B[:, 2 * i : 2 * j : 2].sum(1) for i, j in zip(END_FACES, END_FACES[1:])], axis=1
    )
    jumps = (B[:, 1::2] + E[:, 1::2]).sum(axis=1)
    remainder = E[:, ::2].sum(axis=1)
    out = np.concatenate([cuts, jumps[:, None], remainder[:, None], base[:, None]], axis=1)
    get = lambda w: np.einsum("tpc,p->tc", horiz(m), np.asarray(w))
    beam = get(a.bending)
    polygon = get(a.bending / a.faceted)
    rot = get(a.rotation)
    return np.concatenate(
        [
            U[:, -1, None],
            m[:, 125, None] / 1.0e6,
            out,
            beam[:, None],
            polygon[:, None],
            S[:, -1, None],
            rot[:, None],
        ],
        axis=1,
    )


def norm(a):
    return np.linalg.norm(a, axis=-1)


def analyze(key, t, all_data):
    a = all_data
    if np.any(np.diff(t) <= 0) or not np.all(np.isfinite(a)):
        raise ValueError("timing, values")
    U, M = a[:, 0], a[:, 1]
    v = a[:, 2:10]
    b, poly, s, rot = a[:, 10:].transpose(1, 0, 2)
    err = abs(v.sum(1) - U).max()
    assert err < 1.0e-10
    u, m = norm(U), norm(M)
    i = int(u.argmax())
    j = int(m.argmax())

    def proj(i):
        return (v[i] * U[i, None]).sum(-1) / u[i] ** 2 * 100.0

    part = 100 * (v * U[:, None]).sum((0, 2)) / (u**2).sum()
    assert max(abs(x.sum() - 100) for x in [part, proj(i), proj(j)]) < 1.0e-8

    def nrmse(k):
        return 100.0 * np.sqrt((k * k).sum() / (U * U).sum())

    der = dict(
        case=key,
        frames=len(t),
        t0=t[0],
        t1=t[-1],
        umax_m=u[i],
        t_u=t[i],
        mmax_MNm=m[j],
        t_m=t[j],
        u_at_m=u[j],
        m_at_u=m[i],
        miss_u=100 * (1 - u[j] / u[i]),
        miss_m=100 * (1 - m[i] / m[j]),
        same=int(i == j),
        identity_abs_m=err,
        annulus_nrmse=nrmse(b - U),
        faceted_nrmse=nrmse(poly - U),
        beam_peak_pct=100 * (norm(b).max() / u.max() - 1),
        beam_peak_time=t[norm(b).argmax()],
        rotation_nrmse=100 * np.sqrt(((rot - s) ** 2).sum() / (s * s).sum()),
        segments_nrmse=nrmse(v[:, :5].sum(1) - U),
        max_jump_pct=100 * norm(v[:, 5]).max() / u.max(),
        max_remainder_pct=100 * norm(v[:, 6]).max() / u.max(),
    )
    shares = [
        dict(case=key, category=cat, **dict(zip(TERMS, values, strict=True)))
        for cat, values in [("whole", part), ("atU", proj(i)), ("atM", proj(j))]
    ]
    return der, shares


def assemble(raw):
    a = geometry()
    assert np.abs(geometry(16).flex158 - a.flex158).max() < 1.0e-13
    result = {}
    with np.load(raw, allow_pickle=False) as z:
        names = sorted([k[:-2] for k in z.files if k.endswith("_t")])
        assert len(names) == 23
        for name in names:
            q = compact(z["height"], z["cuts"], z[name + "_r"], z[name + "_m"], a)
            result[name] = np.column_stack([z[name + "_t"], q.reshape(len(q), -1)])
    return result


def main(folder, raw=None):
    path = INPUT / "height_sums.npz"
    with np.load(path, allow_pickle=False) as z:
        all_data = {k: z[k] for k in z.files}
    if raw:
        fresh = assemble(raw)
        if sorted(fresh) != sorted(all_data):
            raise ValueError("inventory")
        for k, data in fresh.items():
            np.testing.assert_allclose(data, all_data[k], rtol=2.0e-10, atol=1.0e-10)
        all_data = fresh
    rows = []
    shares = []
    for k, p in sorted(all_data.items()):
        r, h = analyze(k, p[:, 0], p[:, 1:].reshape(-1, 14, 2))
        rows.append(r)
        shares.extend(h)
    assert sum(r["frames"] for r in rows) == 40209
    write_to(folder, "height_static", static(geometry()))
    write_to(folder, "height_diagnostic", rows)
    write_to(folder, "height_shares", shares)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--result-dir", type=Path, default=OUT)
    cli.add_argument("--extra", type=Path)
    opts = cli.parse_args()
    main(opts.result_dir, opts.extra)
