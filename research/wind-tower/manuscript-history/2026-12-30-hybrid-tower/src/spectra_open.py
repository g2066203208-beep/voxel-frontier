"""Compare a piecewise-linear oscillator solution, Newmark and pyRotd FFT.

Pass a private folder containing NEW21_I8R_R01_A100_pilot.zip ... R07; each
archive holds base_motion.csv, columns t_s,A_X_mps2,A_Z_mps2. Motion samples
are not redistributed. Oscillator PSA is not a tower acceleration.
"""

import argparse
import zipfile
from pathlib import Path

import numpy as np
import pyrotd
import scipy.signal as ss
from scipy.fft import next_fast_len

from study import INPUT, OUT, write_to

pyrotd.processes = 1
DT = 0.005
ZETA = 0.05


def ref(ag, T):
    w = 2 * np.pi / T
    A = np.array([[0.0, 1.0], [-w * w, -2 * ZETA * w]])
    B = np.array([[0.0], [-1.0]])
    C = np.array([[w * w, 0.0]])
    A1, B1, C1, D1, _ = ss.cont2discrete((A, B, C, [[0.0]]), DT, method="foh")
    b, a = ss.ss2tf(A1, B1, C1, D1)
    return ss.lfilter(b.ravel(), a, ag, axis=0)


def newmark(ag, T):
    # Average-acceleration Newmark equals the trapezoidal rule on this
    # linear displacement-velocity system; use the bilinear transfer operator.
    w = 2 * np.pi / T
    b, a = ss.bilinear([-w * w], [1.0, 2.0 * w * ZETA, w * w], fs=1.0 / DT)
    return ss.lfilter(b, a, ag, axis=0)


def rotd(v):
    xy = np.radians(np.arange(180))
    pq = np.stack((np.cos(xy), np.sin(xy)), 1)
    d = np.concatenate([np.abs(v @ u.T).max(0) for u in np.array_split(pq, 12)])
    return np.array([np.median(d), np.max(d), d[0], d[90]])


def run(folder, out):
    md = np.genfromtxt(
        INPUT / "spectral_columns.csv", delimiter=",", names=True, dtype=None, encoding="utf-8"
    )
    rows = []
    for rec in ["R%02d" % n for n in range(1, 8)]:
        p = folder / f"NEW21_I8R_{rec}_A100_pilot.zip"
        with zipfile.ZipFile(p) as z:
            series = np.loadtxt(z.open("base_motion.csv"), delimiter=",", skiprows=1)
        if (
            np.max(abs(series[:, 0] - np.arange(len(series)) * DT)) > 1.0e-6
            or np.max(abs(series[0, 1:])) > 1.0e-7
        ):
            raise ValueError("unexpected input alignment")
        # At least 410 s quiet after each record to attenuate circular wrap at T1.
        n = 2 * next_fast_len((len(series) + 82001) // 2)
        g = np.zeros((n, 2))
        g[: len(series)] = series[:, 1:3]
        spectrum = np.fft.rfft(g / 9.80665, axis=0)
        freq = np.fft.rfftfreq(n, DT)
        for m in md:
            T = float(m["period_s"])
            # First ten free periods suffice to evaluate the largest subsequent
            # unforced peak at 5% damping; compare to longer FFT response.
            stop = len(series) + int(10 * T / DT)
            d = ref(g[:stop], T)
            psa = rotd(d[: len(series)])
            more = rotd(d)
            tr = rotd(newmark(g[: len(series)], T))
            four = (
                np.stack(
                    [
                        pyrotd.calc_oscillator_resp(freq, xi, ZETA, 1.0 / T, osc_type="psa")
                        for xi in spectrum.T
                    ],
                    axis=1,
                )
                * 9.80665
            )
            v = pyrotd.calc_rotated_percentiles(
                four[: len(series)].T, np.arange(180), [50.0], method="rigorous"
            )
            val = float(v[0][1])
            complete = rotd(four[:stop])[0]
            rows.append(
                dict(
                    record=rec,
                    mode=m["A100_mode"],
                    T_s=T,
                    n_record=len(series),
                    n_fft=n,
                    damping=ZETA,
                    foh_50=psa[0],
                    foh_100=psa[1],
                    foh_X=psa[2],
                    foh_Z=psa[3],
                    newmark_50=tr[0],
                    pyrotd_50=val,
                    newmark_pct=100 * (tr[0] / psa[0] - 1),
                    pyrotd_pct=100 * (val / psa[0] - 1),
                    tail_50=more[0],
                    fft_tail_50=complete,
                    tail_pct=100 * (more[0] / psa[0] - 1),
                )
            )
        print(rec, "input steps", len(series), flush=True)
    write_to(out, "spectra_open", rows)
    for fld in ("newmark_pct", "pyrotd_pct", "tail_pct"):
        r = max(rows, key=lambda x: abs(x[fld]))
        print(fld, r["record"], r["mode"], r[fld])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--result-dir", type=Path, default=OUT)
    args = p.parse_args()
    run(args.folder, args.result_dir)
