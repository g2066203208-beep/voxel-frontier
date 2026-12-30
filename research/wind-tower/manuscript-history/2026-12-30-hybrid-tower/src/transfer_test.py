"""Leave one complete load out of paired calibration, then diagnose the error terms.

All stress arrays are symmetric-tensor components in MPa. The withheld original
history is explicitly supplied only for the target-aware (third) selection.
Full-window changes enter ONLY the 'all' comparator and post-hoc diagnostic.
"""

import argparse
from pathlib import Path

import numpy as np

from calibration import N, coordinates, get_three, nested
from design import minimax_pair
from halfcycle import Coverage, interpolate
from pilot import WT, max_area, mix
from stress_operator import vm
from study import OUT, write_to

WINDS = ("S01_YM8", "S01_YP8", "S02_YM8")
TEST = WINDS + ("EQ05",)


def split(t):
    names = tuple(n for n in WINDS if n != t)
    if t not in TEST or t in names or len(names) not in (2, 3):
        raise ValueError(t)
    return names


def candidate_only(C):
    """No amplitude or coordinates of any evaluation row enter this function."""
    area = max_area(C)
    own, j = minimax_pair(C, C)
    if j["minimax_gain"] > np.max(abs(mix(C, C[area])).sum(1)) + 1e-9:
        raise ArithmeticError
    return [("area", area), ("candidate", own)]


def score(A, B, G, estimate, mask):
    true = vm(B + G)
    pred = vm(A + G + estimate)
    for zone, idx in (("inner", mask), ("outer", ~mask)):
        SS = true[:, idx]
        QQ = pred[:, idx]
        E = abs(QQ - SS)
        peak = abs(QQ.max(1) - SS.max(1))
        pos = np.unravel_index(QQ.argmax(), QQ.shape)
        loss = SS.max() - SS[pos]
        if not (0 <= loss <= 2 * E.max() + 1e-8):
            raise ArithmeticError("argmax")
        yield dict(
            zone=zone,
            steps=len(SS),
            sites=SS.shape[1],
            mae=E.mean(),
            peak_mae=peak.mean(),
            max_abs=E.max(),
            max_peak_error=peak.max(),
            selection_gap=loss,
            true_peak=SS.max(),
            estimated_peak=QQ.max(),
            bias=QQ.max() - SS.max(),
        )


def cv(arr, ua, G, mask):
    out = []
    for t in TEST:
        train = split(t)
        X = np.concatenate([arr[n][0, :N] for n in train])
        A = arr[t][0]
        assert len(A) == (1700 if t == "EQ05" else 12000)
        for basis in ("static", "POD"):
            C, V = coordinates(basis, X, A, ua)
            selections = candidate_only(C)
            pair, j = minimax_pair(C, V)
            selections.append(("target", pair))
            base = dict(load=t, train=" ".join(train), n_train=len(C), basis=basis)
            # Only the following scoring and readout stage can see the modified responses.
            B = arr[t][1]
            for method, sel in selections:
                r = [(train[int(k) // N], int(k) % N) for k in sel]
                assert len(set(r)) == 2 and all(n != t for n, _ in r)
                change = np.stack([arr[n][1, i] - arr[n][0, i] for n, i in r])
                W = mix(V, C[sel])
                np.testing.assert_allclose(W @ C[sel], V, rtol=1e-9, atol=1e-9)
                gain = np.max(np.abs(W).sum(1))
                if gain + 1e-8 < j["minimax_gain"]:
                    raise AssertionError("gain")
                if method == "target":
                    np.testing.assert_allclose(gain, j["minimax_gain"], rtol=1e-10)
                own = abs(mix(C, C[sel])).sum(1).max()
                estimate = np.einsum("ij,jpk->ipk", W, change)
                for scores in score(A, B, G, estimate, mask):
                    out.append(
                        dict(
                            **base,
                            method=method,
                            n=2,
                            pilot_a=r[0][0],
                            a_index=r[0][1],
                            a_s=r[0][1] * 0.05,
                            pilot_b=r[1][0],
                            b_index=r[1][1],
                            b_s=r[1][1] * 0.05,
                            gain=gain,
                            own_gain=own,
                            **scores,
                        )
                    )
            Y = np.concatenate([arr[n][1, :N] for n in train])
            H = np.linalg.lstsq(C, (Y - X).reshape(len(C), -1), rcond=None)[0]
            for method, count, estimate in [
                ("all", len(C), (V @ H).reshape(A.shape)),
                ("reuse", 0, 0),
            ]:
                for scores in score(A, B, G, estimate, mask):
                    out.append(
                        dict(
                            **base,
                            method=method,
                            n=count,
                            pilot_a="",
                            a_index="",
                            a_s="",
                            pilot_b="",
                            b_index="",
                            b_s="",
                            gain="",
                            own_gain="",
                            **scores,
                        )
                    )
    assert len(out) == 80
    return out


def inner(a, b):
    return np.mean(np.sum((a * WT) * (b * WT), axis=-1))


def decompose(C, V, D, Y, ix, W, mask):
    """D,Y are the actual changes in calibration and target histories."""
    H = np.linalg.lstsq(C, D.reshape(len(C), -1), rcond=None)[0]
    pilot = D[ix] - (C[ix] @ H).reshape(D[ix].shape)
    mapped = np.einsum("ij,jpk->ipk", W, pilot)
    R = Y - (V @ H).reshape(Y.shape)
    direct = np.einsum("ij,jpk->ipk", W, D[ix]) - Y
    np.testing.assert_allclose(mapped - R, direct, rtol=1e-9, atol=1e-9)
    out = {}
    for zone, idx in (("inner", mask), ("outer", ~mask)):
        m, r = mapped[:, idx], R[:, idx]
        v = inner(m, m)
        u = inner(r, r)
        p = -2 * inner(m, r)
        e = inner(direct[:, idx], direct[:, idx])
        if abs(v + u + p - e) > 1.0e-10 * max(1, e):
            raise ArithmeticError("energy")
        out[zone] = dict(
            target_energy=u,
            pilot_energy=v,
            interaction=p,
            total=e,
            rms=np.sqrt(e),
            closure=abs(u + v + p - e),
        )
    return out


def breakdown(arr, ua, G, mask):
    out = []
    A0, B0 = arr[WINDS[0]][:, :N]
    A = np.concatenate([arr[n][0] for n in TEST[1:]])
    C, V = coordinates("static", A0, A, ua)
    graph = Coverage(C, V)
    pair, _ = minimax_pair(C, V)
    locked, aug, _ = nested(C, V, pair, graph.lb)
    selected = [
        ("best_pair", pair),
        ("locked_one", aug),
        ("locked_optimal", locked),
        ("minimum", graph.choose(1.0).rows),
    ]
    for method, ix in selected:
        W = interpolate(C[ix], V)
        gain = abs(W).sum(1).max()
        start = 0
        for t in TEST[1:]:
            x, y = arr[t]
            rg = slice(start, start + len(x))
            start += len(x)
            d = B0 - A0
            energies = decompose(C, V[rg], d, y - x, ix, W[rg], mask)
            pred = np.einsum("ij,jpk->ipk", W[rg], d[ix])
            for row in score(x, y, G, pred, mask):
                out.append(
                    dict(
                        load=t,
                        method=method,
                        n=len(ix),
                        ids=" ".join(map(str, ix)),
                        gain=gain,
                        eval_gain=abs(W[rg]).sum(1).max(),
                        **row,
                        **energies[row["zone"]],
                    )
                )
    return out


def main(src, folder):
    with np.load(src, allow_pickle=False) as z:
        arr = {k: get_three(z, k) for k in TEST}
        args = (arr, z["ua"], z["gb"], z["inside"])
    write_to(folder, "excluded_load", cv(*args))
    write_to(folder, "residual_terms", breakdown(*args))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--result-dir", default=OUT, type=Path)
    ap.add_argument("--extra", required=True, type=Path)
    a = ap.parse_args()
    main(a.extra, a.result_dir)
