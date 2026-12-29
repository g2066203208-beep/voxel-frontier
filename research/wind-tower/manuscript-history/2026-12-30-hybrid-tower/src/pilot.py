"""Paired transfer with zero / one / two / window-wide dynamic observations.

This deliberately separates basis and snapshot selection (reference only),
fitting (prefix only), and evaluation on other frames or other loads.
"""

import argparse
from pathlib import Path

import numpy as np

from design import minimax_pair
from stress_operator import local_stresses, projection, vm
from study import INPUT, OUT, write_to

WT = np.sqrt([1.0, 1.0, 1.0, 2.0, 2.0, 2.0])


def max_area(Q, block=256):
    """Exhaustively maximize |det(q_i,q_j)|. Resolve ties lexicographically."""
    q = np.asarray(Q, float)
    if q.ndim != 2 or q.shape[1] != 2 or len(q) < 2 or not np.isfinite(q).all():
        raise ValueError("finite paired coordinates required")
    best = 0.0
    pair = None
    for start in range(0, len(q), block):
        x = q[start : start + block]
        a = np.abs(x[:, 0, None] * q[None, :, 1] - x[:, 1, None] * q[None, :, 0])
        i, j = np.unravel_index(a.argmax(), a.shape)
        if a[i, j] > best:
            best = a[i, j]
            pair = np.asarray([i + start, j])
    if pair is None or np.linalg.matrix_rank(q[pair]) < 2:
        raise ValueError("need two independent directions")
    return pair


def mix(q, selected):
    """Coordinates of each row in the ordered basis selected."""
    return np.linalg.solve(selected.T, q.T).T


def coords(u, da):
    z, _ = projection(u, da)
    return np.column_stack([z.real, z.imag])


def principal(samples):
    """Uncentred POD. Input is a stack of displacement-free stress increments."""
    Ft = (samples * WT).reshape(len(samples), -1)
    ev, V = np.linalg.eigh(Ft.T @ Ft)
    if ev[-2] <= 0:
        raise ValueError("insufficient rank")
    # Only the span matters to the selection or reconstruction, not vector signs.
    return V[:, [-1, -2]]


def weights(q0, q1, prefix, common=None):
    cloud = q1 if common is None else common
    low, bounds = minimax_pair(q0, cloud)
    ids = low if prefix.startswith("minimax") else max_area(q0)
    L = mix(q0, q0[ids])
    M = mix(q1, q0[ids])
    if not prefix.startswith("minimax") and abs(L).max() > 1 + 1.0e-9:
        raise ArithmeticError("max volume inequality failed")
    c = np.linalg.cond(q0[ids])
    return (
        ids,
        M,
        dict(
            basis=prefix,
            **bounds,
            design_gain=np.abs(mix(cloud, q0[ids])).sum(1).max(),
            frame_a=int(ids[0]),
            frame_b=int(ids[1]),
            condition=c,
            determinant=abs(np.linalg.det(q0[ids])),
            cal_max_l1=abs(L).sum(1).max(),
            cal_max_coeff=abs(L).max(),
            test_max_l1=abs(M).sum(1).max(),
            test_max_coeff=abs(M).max(),
            extrapolated_fraction=(abs(M).max(1) > 1 + 1.0e-9).mean(),
        ),
    )


def prepare(ua, ub, A0, A1, broader=None):
    """Prepare all coordinates and indices without any modified dynamic data."""
    Q = coords(ua, A0)
    q = coords(ua, A1)
    V = principal(A0)
    P = (A0 * WT).reshape(len(A0), -1) @ V
    p = (A1 * WT).reshape(len(A1), -1) @ V
    # Only the target domain of the reference model is known for minimax.
    fullQ, fullP = (
        (q, p)
        if broader is None
        else (coords(ua, broader), (broader * WT).reshape(len(broader), -1) @ V)
    )
    pairs = [
        weights(Q, q, "static", fullQ),
        weights(P, p, "POD", fullP),
        weights(Q, q, "minimax_static", fullQ),
        weights(P, p, "minimax_POD", fullP),
    ]
    G = np.stack([(ub - ua).real, -(ub - ua).imag])
    k = np.linalg.norm(Q, axis=1).argmax()
    return Q, q, pairs, G, int(k)


def predictions(settings, calibration):
    """Mapping from original increments to the predicted CHANGE of increments."""
    Q, q, pairs, G, k = settings
    n = len(Q)

    def times(a, b):
        return (a @ b.reshape(len(a.T), -1)).reshape(len(a), *G.shape[1:])

    direct = times(q, G)
    yield "reuse", 0, np.zeros_like(direct)
    yield "static", 0, direct
    # Minimum-norm change to the static map from a single dynamic observation.
    c = (q @ Q[k]) / (Q[k] @ Q[k])
    yield "one", 1, direct + c[:, None, None] * (calibration([k]) - times(Q[[k]], G))[0]
    for ids, M, info in pairs:
        yield "pair_" + info["basis"], 2, times(M, calibration(ids))
    full = calibration(np.arange(n)).reshape(n, -1)
    yield "all", n, times(q, np.linalg.lstsq(Q, full, rcond=None)[0])


def evaluate(cal_A, cal_B, test_A, test_B, ga, gb, ua, ub, inside, tstamp, base, broader=None):
    # No ground truth of the target window is passed to prepare or predictions.
    settings = prepare(ua, ub, cal_A, test_A, broader)
    results = []
    position = []
    trace = []
    for ix, _, item in settings[2]:
        position.append(
            dict(**base, **item, t_a=0.05 * ix[0], t_b=0.05 * ix[1], one_time=0.05 * settings[-1])
        )

    def get(ids):
        return cal_B[ids] - cal_A[ids]

    for name, n, change in predictions(settings, get):
        for area, m in [("inner", inside), ("outer", ~inside)]:
            ref = test_B[:, m] + gb[m]
            est = test_A[:, m] + gb[m] + change[:, m]
            S = vm(ref)
            P = vm(est)
            if (abs(S - P) - vm(est - ref)).max() > 1.0e-8:
                raise ArithmeticError("Mises reverse triangle")
            observed = S.max(1)
            estimated = P.max(1)
            i, j = np.unravel_index(P.argmax(), P.shape)
            diff = abs(estimated - observed)
            loss = observed.max() - S[i, j]
            if loss > 2.0 * abs(P - S).max() + 1.0e-9:
                raise ArithmeticError("selection regret")
            results.append(
                dict(
                    **base,
                    zone=area,
                    method=name,
                    n_read=n,
                    n_test=len(S),
                    peak_series_MAE=diff.mean(),
                    peak_series_max=diff.max(),
                    point_MAE=abs(P - S).mean(),
                    point_max=abs(P - S).max(),
                    error_frobenius=np.sqrt((((est - ref) * WT) ** 2).sum(2).mean()),
                    observed_peak=observed.max(),
                    estimated_peak=P[i, j],
                    peak_bias=P[i, j] - observed.max(),
                    time_true=tstamp[observed.argmax()],
                    time_est=tstamp[i],
                    location_coincidence=(S.argmax(1) == P.argmax(1)).mean(),
                    true_at_estimated=S[i, j],
                    selection_MPa=loss,
                    selection_pct=100.0 * loss / observed.max(),
                )
            )
            for k in range(0, len(S), 10):
                trace.append(
                    dict(
                        **base,
                        zone=area,
                        method=name,
                        time_s=tstamp[k],
                        estimated=estimated[k],
                        observed=observed[k],
                    )
                )
    return results, position, trace


def six():
    def get(key):
        with np.load(INPUT / f"pilot_{key}.npz", allow_pickle=False) as z:
            data = [z[s] for s in ("g", "u", "theta", "inside", "ip")]
            return (*data, local_stresses(z["ds"].astype(float) / 1.0e6, data[2]))

    ga, ua, ang, inn, ids, a = get("GRADE400")
    n = 600
    for name in ("F103844", "C31C70", "CONC10", "STEEL40"):
        gb, ub, t, m, ix, b = get(name)
        assert np.array_equal(ang, t) and np.array_equal(m, inn) and np.array_equal(ids, ix)
        assert len(a) == len(b) == 2700
        base = dict(
            target=name, ref="GRADE400", cal="NTM_114_pre", evaluate="NTM_114_D05_post", train=n
        )
        yield evaluate(
            a[:n], b[:n], a[n:], b[n:], ga, gb, ua, ub, inn, np.arange(n, len(a)) * 0.05, base
        )


def three(archive):
    with np.load(archive, allow_pickle=False) as z:
        ga, gb, ua, ub, t, m = [z[s] for s in ("ga", "gb", "ua", "ub", "ang", "inside")]

        def get(name):
            return local_stresses(z[name].astype(float) / 1.0e6, t)

        a, b = get("S01_YM8")
        # Only 30 s of S01 at -8 degrees can supply the calibration.
        n = 600
        # One common design for all three loads, from their reference coordinates only.
        names = ("S01_YP8", "S02_YM8", "EQ05")
        xref = np.vstack([get(name)[0] for name in names])
        for name in names:
            u, v = get(name)
            base = dict(target="IR120", ref="A100", cal="S01_YM8_pre", evaluate=name, train=n)
            yield evaluate(
                a[:n], b[:n], u, v, ga, gb, ua, ub, m, np.arange(len(u)) * 0.05, base, xref
            )


def main(folder, extra):
    for stem, data in [("six", six()), ("three", three(extra) if extra else None)]:
        if data is None:
            continue
        entries = list(data)
        for i, k in enumerate(["scores", "basis", "series"]):
            write_to(folder, "pilot_" + stem + "_" + k, [r for m in entries for r in m[i]])
        print(stem, len(entries), "condition checks")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--extra", type=Path)
    opts = p.parse_args()
    main(opts.result_dir, opts.extra)
