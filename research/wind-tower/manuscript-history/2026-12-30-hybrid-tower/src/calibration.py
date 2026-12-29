"""Finite-horizon design in two stress coordinates. All held-out stresses are
kept outside the design and interpolation-weight routines.
"""

import argparse
from pathlib import Path

import numpy as np

from design import minimax_pair
from halfcycle import Coverage, interpolate
from pilot import WT, coords, principal
from stress_operator import local_stresses, vm
from study import INPUT, OUT, write_to

FACTORS = (1.0, 1.01, 1.05, 1.10)
N = 600


def get_six(key):
    with np.load(INPUT / f"pilot_{key}.npz", allow_pickle=False) as z:
        g, ua, ang, mask = [z[s] for s in ("g", "u", "theta", "inside")]
        a = local_stresses(z["ds"].astype(float) / 1e6, ang)
        return g, ua, mask, a


def get_three(z, name):
    return local_stresses(z[name].astype(float) / 1e6, z["ang"])


def coordinates(basis, A, B, ua):
    if basis == "static":
        return coords(ua, A), coords(ua, B)
    V = principal(A)
    V *= np.sign(V[np.abs(V).argmax(0), np.arange(2)])
    return (A * WT).reshape(len(A), -1) @ V, (B * WT).reshape(len(B), -1) @ V


def clouds(extra):
    _, u, _, a = get_six("GRADE400")
    for basis in ("static", "POD"):
        yield "six", basis, *coordinates(basis, a[:N], a[N:], u)
    if extra:
        with np.load(extra, allow_pickle=False) as z:
            a = get_three(z, "S01_YM8")[0, :N]
            x = np.vstack([get_three(z, n)[0] for n in ("S01_YP8", "S02_YM8", "EQ05")])
            for basis in ("static", "POD"):
                yield "three", basis, *coordinates(basis, a, x, z["ua"])
    else:
        with np.load(INPUT / "three_coordinates.npz", allow_pickle=False) as z:
            for basis in ("static", "POD"):
                yield "three", basis, z[basis + "_C"], z[basis + "_V"]


def nested(C, V, pair, lb):
    """Augment two locked frames, for the case of a unique exposed edge.

    For an extreme target lying strictly between the two exposed rows,
    *both* are mandatory at the lower bound. Verify this case explicitly
    and check all possible one-row augmentations on the full target hull.
    """
    from scipy.spatial import ConvexHull

    from design import gauge_lower

    h = np.array([lb["dual_1"], lb["dual_2"]])
    support = np.abs(C @ h)
    required = np.flatnonzero(support >= 1.0 - 1.0e-10)
    left = np.flatnonzero(support < 1.0 - 1.0e-10)
    if len(required) != 2 or len(left) == 0:
        raise ValueError("not a uniquely exposed pair")
    exposed = C[required] * np.sign(C[required] @ h)[:, None]
    bc = np.linalg.solve(exposed.T, V[lb["extreme_index"]] / lb["gauge"])
    assert min(bc) > 1e-10 and abs(bc.sum() - 1) < 1.0e-9
    locked = np.union1d(required, pair)
    vs = ConvexHull(np.vstack([V, -V])).vertices
    phi = V[np.unique(vs % len(V))]
    by_one = []
    for k in np.setdiff1d(np.arange(len(C)), pair):
        raw = C[np.r_[pair, k]]
        hull = ConvexHull(np.vstack([raw, -raw]))
        planes = hull.equations
        gain = (phi @ (planes[:, :2] / -planes[:, 2:]).T).max()
        by_one.append((gain, k))
    best, idx = min(by_one)
    new = gauge_lower(C[locked], V)["gauge"]
    if abs(new - lb["gauge"]) > 1.0e-9:
        raise ValueError("mandatory extra rows do not suffice")
    if (best <= new + 1.0e-10) != (len(locked) <= 3):
        raise ArithmeticError("single augmentation did not match face argument")
    proof = dict(
        initial_a=pair[0],
        initial_b=pair[1],
        exposed_a=required[0],
        exposed_b=required[1],
        weight_a=bc[0],
        weight_b=bc[1],
        next_support=support[left].max(),
        added=len(locked) - 2,
        after_count=len(locked),
        alternatives=len(by_one),
        best_one_index=idx,
        best_one_gain=best,
        after_gain=new,
        locked_ids=" ".join(map(str, locked)),
    )
    return locked, np.r_[pair, idx], proof


def designs(extra):
    out, schemes, cert, extensions = [], {}, [], []
    for group, basis, C, V in clouds(extra):
        if group == "three" and extra:
            with np.load(INPUT / "three_coordinates.npz", allow_pickle=False) as z:
                np.testing.assert_allclose(C, z[basis + "_C"], atol=2.0e-11, rtol=1.0e-10)
                np.testing.assert_allclose(V, z[basis + "_V"], atol=2.0e-11, rtol=1.0e-10)
        G = Coverage(C, V)
        pair, bounds = minimax_pair(C, V)
        assert abs(G.lb["gauge"] - bounds["gauge"]) < 1.0e-10
        keep = []
        for f in FACTORS:
            d = G.choose(f)
            D = C[d.rows]
            M = interpolate(D, V)
            achieved = abs(M).sum(1)
            if not np.isclose(achieved.max(), d.worst, rtol=1e-9, atol=1e-10):
                raise ArithmeticError("coefficient sum check")
            # Independent proof of the counts two and three by all pairs.
            limit = f * G.lb["gauge"]
            if (bounds["minimax_gain"] <= limit * (1 + 1.0e-10)) != (len(D) == 2):
                raise ArithmeticError("all-pairs proof failed")
            out.append(
                dict(
                    group=group,
                    basis=basis,
                    factor=f,
                    rows=len(D),
                    limit=limit,
                    worst=d.worst,
                    opt_pair=bounds["minimax_gain"],
                    search_starts=d.tested_starts,
                    hull_area=d.area,
                    peak_row=int(achieved.argmax()),
                    median=np.median(achieved),
                    original_indices=" ".join(map(str, sorted(d.rows))),
                    seconds=" ".join(f"{i * 0.05:.2f}" for i in sorted(d.rows)),
                    **d.lower,
                )
            )
            for j, idx in enumerate(d.rows):
                r = C[idx] * d.signs[j]
                k = (j + 1) % len(D)
                p = D[k] * d.signs[k] * (1 if k else -1)
                v = np.array([p[1] - r[1], r[0] - p[0]])
                v = v / (v @ r)
                h = abs(V @ v)
                assert h.max() <= limit * (1.0 + 1.0e-9)
                cert.append(
                    dict(
                        group=group,
                        basis=basis,
                        factor=f,
                        edge=j,
                        index=int(idx),
                        time_s=0.05 * idx,
                        sign=int(d.signs[j]),
                        x=r[0],
                        y=r[1],
                        next_x=p[0],
                        next_y=p[1],
                        n1=v[0],
                        n2=v[1],
                        held_out=int(h.argmax()),
                        required=h.max(),
                        slack=limit - h.max(),
                        nonzero_uses=int((abs(M[:, j]) > 1.0e-10).sum()),
                    )
                )
            if f == 1:
                keep = [("minimum", d.rows, M)]
        keep.append(("best_pair", pair, interpolate(C[pair], V)))
        locked, aug, proof = nested(C, V, pair, G.lb)
        extensions.append(dict(group=group, basis=basis, **proof))
        keep.append(("locked_optimal", locked, interpolate(C[locked], V)))
        if len(locked) > 3:
            keep.append(("locked_one", aug, interpolate(C[aug], V)))
        schemes[(group, basis)] = keep
    return out, cert, schemes, extensions


def evaluate(schemes, targets):
    scores = []
    for group, key, load, ga, gb, mask, cal_a, cal_b, test_a, test_b, start in targets:
        for basis in ("static", "POD"):
            for method, ix, M in schemes[(group, basis)]:
                ds = (cal_b[ix] - cal_a[ix]).reshape(len(ix), -1)
                W = M[start : start + len(test_a)]
                pred = test_a + gb + (W @ ds).reshape(len(test_a), len(mask), 6)
                exact = test_b + gb
                for name, j in (("inner", mask), ("outer", ~mask)):
                    A = vm(pred[:, j])
                    B = vm(exact[:, j])
                    E = abs(A - B)
                    peak = abs(A.max(1) - B.max(1))
                    p = np.unravel_index(A.argmax(), A.shape)
                    loss = B.max() - B[p]
                    if loss > 2 * E.max() + 1.0e-9:
                        raise ArithmeticError("peak bound")
                    scores.append(
                        dict(
                            group=group,
                            target=key,
                            load=load,
                            basis=basis,
                            method=method,
                            n=len(ix),
                            zone=name,
                            n_time=len(A),
                            point_mae=E.mean(),
                            point_max=E.max(),
                            peak_mae=peak.mean(),
                            peak_max=peak.max(),
                            peak_bias=A.max() - B.max(),
                            true_peak=B.max(),
                            pred_peak=A.max(),
                            selection_loss=loss,
                            rms_frobenius=np.sqrt(
                                (((pred[:, j] - exact[:, j]) * WT) ** 2).sum(2).mean()
                            ),
                        )
                    )
    return scores


def six():
    ga, _, mask, a = get_six("GRADE400")
    for key in ("F103844", "C31C70", "CONC10", "STEEL40"):
        gb, _, _, b = get_six(key)
        yield "six", key, "NTM_114_D05", ga, gb, mask, a[:N], b[:N], a[N:], b[N:], 0


def three(extra):
    with np.load(extra, allow_pickle=False) as z:
        a, b = get_three(z, "S01_YM8")
        start = 0
        for name in ("S01_YP8", "S02_YM8", "EQ05"):
            u, v = get_three(z, name)
            yield "three", "IR120", name, z["ga"], z["gb"], z["inside"], a[:N], b[:N], u, v, start
            start += len(u)


def main(folder, extra):
    out, cert, schemes, extensions = designs(extra)
    write_to(folder, "calibration_locked", extensions)
    write_to(folder, "calibration_counts", out)
    write_to(folder, "calibration_edges", cert)
    write_to(folder, "calibration_six", evaluate(schemes, six()))
    if extra:
        write_to(folder, "calibration_three", evaluate(schemes, three(extra)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--extra", type=Path)
    opt = p.parse_args()
    main(opt.result_dir, opt.extra)
