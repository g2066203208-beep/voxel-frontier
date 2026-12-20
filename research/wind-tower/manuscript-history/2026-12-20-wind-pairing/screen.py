"""Read-only inputs. Rebuild an EQ04 increment and compare two R4 wind histories.
From this directory run 'python screen.py'. Requires Python 3 and NumPy.
"""
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

out = Path(__file__).resolve().parent
runs = out.parent / "2026-12-18-native-i9"
prior = out.parent / "2026-12-19-advisor-scope" / "global" / "data"
dt = 0.005
cols = {"U_m": (1, 1.), "Aabs_ms2": (7, 1.), "RF_MN": (9, 1e6), "M_MNm": (11, 1e6)}


def read_json(path):
    return json.loads(path.read_bytes())


def read_table(file):
    with (prior / file).open(encoding="utf-8-sig", newline="") as f:
        return {r["tag"]: r for r in csv.DictReader(f)}


def norm(x):
    return np.hypot(x[:, 0], x[:, 1])


def check(condition, message):
    if not condition:
        raise ValueError(message)


def write_rows(path, rows):
    with (out / path).open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def run():
    evidence = read_table("native_check.csv")
    reference = read_table("table_4_14.csv")
    h, meta, hashes = {}, {}, {}
    for tag in ("W100", "C100", "H22"):
        path = runs / "data" / (tag + ".csv.gz")
        hashes[tag] = hashlib.sha256(path.read_bytes()).hexdigest()
        m = meta[tag] = read_json(path.with_name(tag + ".json"))
        info = read_json(path.with_name(tag + "_history.json"))
        check(hashes[tag] == evidence[tag]["history_sha256"], tag + " history hash")
        for k in ("inp", "odb"):
            check(m[k] == evidence[tag][k + "_sha256"], tag + " provenance")
        check(info["nodes"] == 180 and info["samples"] == 22001, tag + " channels")
        with gzip.open(path, "rt", encoding="ascii") as f:
            check(f.readline().strip() == "time,U1,U3,A1,A3,agX,agZ,absA1,absA3,RF1,RF3,M1,M3", tag)
            a = h[tag] = np.loadtxt(f, delimiter=",")
        check(a.shape == (22001, 13) and np.isfinite(a).all(), tag + " shape")
        check(np.max(np.abs(a[:, 0] - np.arange(len(a))*dt)) < 1e-5, tag + " time")
        check(np.array_equal(a[:, 0], h["W100"][:, 0]), tag + " alignment")
        check(np.max(abs(a[:, 7:9] - a[:, 3:5] - a[:, 5:7])) < 1e-8, tag + " ground")
        if tag != "C100":
            check(not a[:, 5:7].any(), tag + " nonzero ground")
        for name in ("sum_PT_MN", "static_PEEQ", "freq"):
            check(m[name] == meta["W100"][name], tag + " " + name)
    source = read_json(runs / "H22" / "source.json")
    check(len(m["freq"]) == 30 and source["base"] == meta["W100"]["inp"], "parent")
    check(source["input_sha256"] == meta["H22"]["inp"], "wind source")
    w, c, hw = h["W100"], h["C100"], h["H22"]
    # The final 110.000 s sample is outside the 79.995 s record at t0=30 s.
    cut = slice(6000, 22000)
    eq = c[cut] - w[cut]
    pre = c[:6000] - w[:6000]
    # IR120 is an independent test of the subtraction procedure only.
    wi, ei, ci = [np.loadtxt(prior / (key + "_matched.csv.gz"), delimiter=",",
                             skiprows=1) for key in ("W", "E", "C")]
    for data, start in [(wi, 30.), (ci, 30.), (ei, 0.)]:
        check(len(data) == 16000 and np.max(abs(data[:, 0] - start -
              np.arange(16000)*dt)) < 1e-5, "IR120 time")
    ground_diff = np.max(abs(ei[:, 5:7] - eq[:, 5:7]))
    check(ground_diff < 1e-9 and not pre[:, 5:7].any(), "EQ04 phase")
    audit = dict(R4_history_sha256=hashes, EQ04_ag_abs_diff_ms2=float(ground_diff),
                 R4_PT_MN=m["sum_PT_MN"], R4_frequencies_matched=len(m["freq"]),
                 R4_static_PEEQ=m["static_PEEQ"], independent_H22_EQ04=False,
                 solver_invoked=False, prior_table_4_14={}, metrics={})
    first, shifts, by_window = [], [], []
    for key, (j, scale) in cols.items():
        comp = slice(j, j+2)
        check(not (j < 7 and j != 1), "use absolute acceleration only")
        diff = norm(ci[:, comp]-wi[:, comp]-ei[:, comp]).max()/norm(ci[:, comp]).max()
        ratio = norm(pre[:, comp]).max()/norm(eq[:, comp]).max()
        check(diff < 1e-6 and ratio < 1e-5, key + " residual")
        audit["metrics"][key] = dict(IR120_closure_over_C=float(diff),
                                      R4_pre_event_over_inferred_E=float(ratio))
        for tag, a in [("W100", w), ("C100", c)]:
            delta = norm(a[cut, comp]).max()/scale - float(reference[tag][key])
            check(abs(delta) < 1e-9, tag + " peak " + key)
            audit["prior_table_4_14"][tag + "_" + key] = float(delta)
        for tick in range(3000, 6001, 100):
            wind_window = slice(tick, tick+16000)
            for speed, wind in [(11.4, w), (22.0, hw)]:
                x = wind[wind_window, comp]/scale
                y = eq[:, comp]/scale
                actual = speed == 11.4 and tick == 6000
                b = c[cut, comp]/scale if actual else x + y
                # Full matched window and intersection across all shifts.
                for name, lo, hi in (("event", 0, 16000),
                                     ("common", 6000-tick, 19000-tick)):
                    amp, combined = norm(x), norm(b)
                    i = lo+int(amp[lo:hi].argmax())
                    k = lo+int(combined[lo:hi].argmax())
                    amax, bmax = amp[i], combined[k]
                    row = dict(window=name, metric=key, onset_s=tick/200,
                               reference_speed_mps=speed, start_s=(tick+lo)/200,
                               last_s=(tick+hi-1)/200, points=hi-lo,
                               source="native_C100" if actual else "linear_reconstruction",
                               wind_peak=float(amax), wind_time_s=(tick+i)/200,
                               combined_peak=float(bmax), combined_time_s=(tick+k)/200,
                               change=float(bmax-amax), change_pct=float(100*(bmax/amax-1)),
                               wind_X_at_peak=float(x[k, 0]), wind_Z_at_peak=float(x[k, 1]),
                               delta_X_at_peak=float(y[k, 0]), delta_Z_at_peak=float(y[k, 1]))
                    shifts.append(row)
                    if name == "event" and tick == 6000:
                        first.append(row)
        for window in ("event", "common"):
            rates = {}
            for speed in (11.4, 22.):
                rates[speed] = [z["combined_peak"] for z in shifts if z["metric"] == key
                                and z["window"] == window and z["reference_speed_mps"] == speed]
            gap = np.array(rates[22.])-np.array(rates[11.4])
            check(len(gap) == 31, "shift count")
            by_window.append(dict(window=window, metric=key,
                                  higher_11p4=int(sum(gap < 0)), higher_22=int(sum(gap > 0)),
                                  ties=int(sum(gap == 0)), min_abs_gap=float(min(abs(gap))),
                                  min_22_minus_11p4=float(min(gap)), max_22_minus_11p4=float(max(gap))))
    write_rows("onset30.csv", first)
    write_rows("shifts.csv", shifts)
    write_rows("rank.csv", by_window)
    (out / "checks.json").write_bytes((json.dumps(audit, indent=2) + "\n").encode())
    print("Checked", len(first), "reference rows and", len(shifts), "matched rows.")


if __name__ == "__main__":
    run()
