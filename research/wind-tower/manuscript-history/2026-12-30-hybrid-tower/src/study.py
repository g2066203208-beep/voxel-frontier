"""Regenerate continuous-share frame selection results for two operating and 630 parked cases."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from envelope import coefficients, envelope, pareto, select_grid, solve_shared, worst

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "inputs"
OUT = ROOT / "results"
CUTS = (123, 125, 127)


def names(k):
    return f"{k[0]}_{k[1]}_{k[2]:03d}_{k[3]:02d}"


def write_to(directory, name, rows):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def idx_txt(x):
    return " ".join(map(str, sorted(x)))


def rows():
    with np.load(INPUT / "moments.npz", allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    for key in product(
        sorted(k for k in d if k[0] == "W"),
        sorted(k for k in d if k[0] == "R"),
        (0, 180),
        (30, 40, 50),
    ):
        w, e, deg, t = key
        eq = d[e] * (1 if deg == 0 else -1)
        start = (t - 30) * 4
        wind = d[w][start : start + len(eq)]
        if wind.shape != eq.shape:
            raise ValueError("incomplete wind history")
        yield key, wind, eq


def analyze(arg):
    key, w, e = arg
    ident = names(key)
    t0 = key[3]
    qs = []
    aa = []
    scales = []
    segments = []
    for j in range(3):
        q, scale = coefficients(w[:, j], e[:, j])
        ar = envelope(q)
        qs.append(q)
        aa.append(ar)
        scales.append(scale)
        for l, r, i in ar:
            segments.append(
                dict(case=ident, cut=CUTS[j], s0=l, s1=r, frame=i, t_global=t0 + i * 0.25)
            )
    exact = set(k for a in aa for l, r, k in a)
    c05 = np.linalg.norm(w + e, axis=2)
    ic = np.argmax(c05, axis=0)
    a0 = np.linalg.norm(w, axis=2).argmax(0)
    a1 = np.linalg.norm(e, axis=2).argmax(0)
    selected = []

    def compare(label, pick, goal=None):
        err, s, i, h, j = max((*worst(q, a, pick), j) for j, (q, a) in enumerate(zip(qs, aa)))
        peak = lambda z: float(np.linalg.norm((1 - s) * w[z, j] + s * e[z, j]))
        full = peak(i)
        saved = peak(h)
        # A near-zero retained vector may lose precision in polynomial form.
        if abs((1 - err) ** 2 - (saved / full) ** 2) > 1.0e-11:
            raise ArithmeticError(str((ident, label, err, 1 - saved / full, s, i, h, j)))
        err = max(0.0, 1.0 - saved / full)
        selected.append(
            dict(
                case=ident,
                method=label,
                n_pick=len(pick),
                worst_pct=100 * err,
                s_crit=s,
                cut=CUTS[j],
                t_full=t0 + i * 0.25,
                t_pick=t0 + h * 0.25,
                full_unit_sum_MNm=full,
                pick_unit_sum_MNm=saved,
                frames=idx_txt(pick),
            )
        )
        return err

    sol = {}
    for n in (1, 2, 3, 5, 9):
        compare("grid" + str(n), set.union(*(select_grid(q, n) for q in qs)))
    for flag in (False, True):
        p = set.union(*(pareto(w[:, j], e[:, j], flag) for j in range(3)))
        err = compare("pareto3" if flag else "pareto2", p)
        if flag and err > 2.0e-10:
            raise ArithmeticError("lost Bernstein winner")
    compare("exact", exact)
    compare("FL_exact", {i for _, _, i in aa[1]})
    compare("FL_grid1", {int(ic[1])})
    witness = []
    for budget in (1, 2, 5):
        eps = budget / 100
        m = solve_shared(qs, aa, eps)
        sel = m["chosen"]
        n = len(sel)
        compare("min" + str(budget), sel)
        single = [solve_shared([q], [a], eps)["chosen"] for q, a in zip(qs, aa)]
        pick = set.union(*(set(a) for a in single))
        compare("separate" + str(budget), pick)
        if len(pick) < n:
            raise ArithmeticError("shared lower bound failed")
        if budget == 1:
            compare("FL_min1", single[1])
            # Same *number of frames* for CUT125, then test all sections.
            compare("FL_equal_grid", select_grid(qs[1], n))
            # This one spends the same number of weight values at all sections;
            # there may be several different frames per weight, or repeated frames.
            compare("grid_n", set.union(*(select_grid(q, n) for q in qs)))
            compare("halftime", range(0, len(w), 2))
            compare("halftime_odd", range(1, len(w), 2))
        sol["k" + str(budget)] = n
        sol["disjoint" + str(budget)] = len(m["disjoint"])
        sol["residual" + str(budget)] = 100 * m["worst"][0]
        sol["outside" + str(budget)] = len(set(sel) - exact)
        sol["kp" + str(budget)] = len(pick)
        sol["states" + str(budget)] = m["states"]
        for u, (mask, (j, s)) in enumerate(m["witness"].items()):
            witness.append(
                dict(
                    case=ident,
                    budget_pct=budget,
                    cut=CUTS[j],
                    s=s,
                    rank=u,
                    disjoint=int(u in m["disjoint"]),
                    acceptable=idx_txt(k for k in range(mask.bit_length()) if mask & (1 << k)),
                )
            )
    cv = c05.max(axis=0)
    cw = np.linalg.norm(w, axis=2).max(axis=0)
    ce = np.linalg.norm(e, axis=2).max(axis=0)
    c1 = np.linalg.norm(0.98 * w + 1.30 * e, axis=2)
    ix = c1.argmax(0)
    one = dict(
        case=ident,
        wind=key[0],
        speed=int(key[0][1:3]),
        seed=int(key[0][4:6]),
        yaw_sign=key[0][-1],
        record=key[1],
        degree=key[2],
        onset=t0,
        n_frames=len(w),
        n_exact=len(exact),
        n_arcs_fl=len(aa[1]),
        n_frames_fl=len(set(k for l, r, k in aa[1])),
        discrepancy_eq=int(len(set(ic)) > 1),
        t_eq_fl=t0 + 0.25 * ic[1],
        t_w_fl=t0 + 0.25 * a0[1],
        t_e_fl=t0 + 0.25 * a1[1],
        W_peak=cw[1],
        E_peak=ce[1],
        WE_peak=cv[1],
        sum_bias_pct=100 * ((cw[1] + ce[1]) / cv[1] - 1),
        srss_bias_pct=100 * (np.hypot(cw[1], ce[1]) / cv[1] - 1),
        t_code_fl=t0 + 0.25 * ix[1],
        WE_code=c1[ix[1], 1],
        change_eq_code=int(ix[1] != ic[1]),
        miss_eq_code_pct=100 * (1 - c1[ic[1], 1] / c1[ix[1], 1]),
        elapsed_end_s=(len(w) - 1) * 0.25,
        **sol,
    )
    return one, selected, segments, witness


def operating(out):
    arr = np.genfromtxt(INPUT / "D05_D07.csv", delimiter=",", names=True, encoding="utf-8")
    at = arr["t_global_s"]

    def vec(key):
        return np.column_stack([arr[key + "_Mx"], arr[key + "_Mz"]])

    trials = []
    reports = []
    segments = []
    for name in ["05", "07"]:
        w = vec("W")
        e = vec("E" + name)
        z = vec("WE" + name)
        q, scale = coefficients(w, e)
        a = envelope(q)
        for l, r, k in a:
            segments.append(
                dict(
                    record="D" + name,
                    s0=l,
                    s1=r,
                    time_s=at[k],
                    wx=w[k, 0],
                    wz=w[k, 1],
                    ex=e[k, 0],
                    ez=e[k, 1],
                )
            )
        d = z - w - e
        de = np.linalg.norm(d, axis=1).max()
        tn = np.linalg.norm(z, axis=1)
        tc = np.linalg.norm(w + e, axis=1)
        j = tc.argmax()
        aw = np.linalg.norm(0.98 * w + 1.30 * e, axis=1)
        ix = aw.argmax()
        groups = {
            "grid1": select_grid(q, 1),
            "grid2": select_grid(q, 2),
            "grid3": select_grid(q, 3),
            "pareto2": pareto(w, e),
            "pareto3": pareto(w, e, True),
            "exact": {k for l, r, k in a},
        }
        for b in [1, 2, 5]:
            m = solve_shared([q], [a], b / 100.0)
            groups["min" + str(b)] = m["chosen"]
        for label, subset in groups.items():
            err, s, k, i = worst(q, a, subset)
            reports.append(
                dict(
                    record="D" + name,
                    method=label,
                    n_pick=len(subset),
                    worst_pct=100 * err,
                    s_crit=s,
                    true_time=at[k],
                    approx_time=at[i],
                    selected_times_s=idx_txt(at[list(subset)]),
                )
            )
        trials.append(
            dict(
                record="D" + name,
                n=len(w),
                max_residual_MNm=de,
                rel_residual_pct=de / tn.max() * 100,
                native=tn.max(),
                tn=at[tn.argmax()],
                sum_eq=tc.max(),
                t_eq=at[j],
                factored=aw.max(),
                t_factored=at[ix],
                reuse_eq_for_factored=aw[j],
                miss_pct=(1 - aw[j] / aw[ix]) * 100,
                n_segments=len(a),
            )
        )
    for path, data in [
        ("operating", trials),
        ("operating_frame_sets", reports),
        ("operating_segments", segments),
    ]:
        write_to(out, path, data)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--limit", type=int, default=0)
    opt = p.parse_args()
    operating(opt.result_dir)
    data = list(rows())
    if opt.limit:
        data = data[: opt.limit]
    summary = []
    methods = []
    pieces = []
    witness = []
    with ProcessPoolExecutor(opt.workers) as ex:
        for k, (one, picks, segs, w) in enumerate(ex.map(analyze, data, chunksize=2), 1):
            summary.append(one)
            methods.extend(picks)
            pieces.extend(segs)
            witness.extend(w)
            if k % 50 == 0:
                print("cases", k, flush=True)
    for name, items in [
        ("scenarios", summary),
        ("sampling", methods),
        ("arcs", pieces),
        ("witnesses", witness),
    ]:
        write_to(opt.result_dir, name, items)
    print(len(data), "cases,", len(pieces), "arcs,", len(witness), "certifying constraints")


if __name__ == "__main__":
    main()
