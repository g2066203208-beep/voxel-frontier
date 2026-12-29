"""Cross-mesh diagnostic. Three-layer resultant moments drive six-layer templates.

The two grids share the loading history but no equality of local strains is
assumed. No time shift, fitted scalar, or new-model dynamics enter the estimates.
"""

import argparse
from pathlib import Path

import numpy as np

from circumference import RepeatedSectors, responses, templates
from plate_study import STAGES, ZONES, score
from study import INPUT, OUT, write_to


def moment_ratio(table):
    D = table["x"] - 1j * table["z"]
    G = table["gx"] - 1j * table["gz"]
    if np.min(abs(G)) < 1.0e-3:
        raise ValueError("no static bending excitation")
    return D / G


def main(out):
    src = np.genfromtxt(INPUT / "moment_driver.csv", delimiter=",", names=True)
    gamma = moment_ratio(src)
    ts = np.genfromtxt(INPUT / "line5018.csv", delimiter=",", names=True)
    if np.max(abs(src["t_s"] - ts["time_s"])) > 1.0e-5:
        raise ValueError("different clocks")
    with np.load(INPUT / "sections9216.npz", allow_pickle=False) as v:
        A = v["A100"]
        B = v["F103844"]
        area = v["area"]
        zone = v["zone"]
        L = RepeatedSectors(v["r"], v["angle"], area, zone, 12)
        others = {n: v[n] for n in ["F103844", "C31C70", "STEEL40", "CONC10", "GRADE400"]}
    ga, gb = templates(A[:2], B[:2], L)
    u, y = np.where(L.idx == 5018)
    j = u.item()
    phase = L.phase[y.item()]
    records = []
    detail = []
    performance = []
    for k, key in enumerate(["membrane", "bending"]):
        if k == 0:
            aa = ts["A_N"]
            bb = ts["B_N"]
        else:
            aa = 6000 * ts["A_m"] / ts["A_t_mm"] ** 2
            bb = 6000 * ts["B_m"] / ts["B_t_mm"] ** 2
        da = aa - aa[0]
        preds = {
            "G_reuse": bb[0] + da,
            "G_driven": bb[0] + da + (gamma * phase * (gb[j, k] - ga[j, k])).real,
            "direct_G": bb[0] + (gamma * phase * gb[j, k]).real,
        }
        for win, ind in [
            ("design", ts["frame"] == 237),
            ("other420", (ts["frame"] >= 120) & (ts["frame"] != 237)),
            ("outside3", (ts["frame"] >= 120) & ~np.isin(ts["frame"], [237, 242, 374])),
            ("all", ts["frame"] >= 120),
        ]:
            for name, p in preds.items():
                entry = score(bb[ind], aa[ind], p[ind], np.ones(ind.sum()))
                records.append(dict(window=win, measure=key, method=name, n=ind.sum(), **entry))
        for i in range(120, len(aa)):
            detail.append(
                dict(
                    time_s=ts["time_s"][i],
                    measure=key,
                    A=aa[i],
                    B=bb[i],
                    q_real=gamma[i].real,
                    q_imag=gamma[i].imag,
                    **{name: p[i] for name, p in preds.items()},
                )
            )
    for case, v in others.items():
        X, Y = templates(A[:2], v[:2], L)
        for h, f in enumerate([237, 242, 374], 2):
            old = responses(A[h])
            new = responses(v[h])
            d = old - responses(A[1])
            first = L.restore(gamma[f] * (Y - X))
            estimates = {
                "reuse": responses(v[1]) + d,
                "driven": responses(v[1]) + d + first,
                "direct": responses(v[1]) + L.restore(gamma[f] * Y),
            }
            for j, zn in enumerate(ZONES):
                ind = zone == j
                for name, p in estimates.items():
                    for measure, k in [("membrane", 0), ("bending", 1)]:
                        s = score(new[ind, k], old[ind, k], p[ind, k], area[ind])
                        performance.append(
                            dict(
                                case=case, stage=STAGES[h], zone=zn, method=name, measure=measure, **s
                            )
                        )
    for name, li in [
        ("driven_line_scores", records),
        ("driven_series", detail),
        ("driven_sector_scores", performance),
    ]:
        write_to(out, name, li)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
