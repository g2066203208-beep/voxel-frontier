# -*- coding: utf-8 -*-
"""Replay the common-window A100 height profiles. Python 3.9+ standard library only."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = {
    # source directory, native step, frame count, first aligned frame
    "W": ("operating_20261226/W_114", "W_114", 541, 120),
    "E05": ("operating_20261226/E_D05", "E_D05", 421, 0),
    "WE05": ("operating_20261226/WE_114_D05", "WE_114_D05", 541, 120),
    "E07": ("NEW21_I7D_D07_A100/verified", "E_NEW21_I7D_D07", 361, 0),
    "WE07": ("WE_114_D07_A100/verified", "WE_114_D07", 481, 120),
}
TABLES = (
    ("ring_history.csv", "ring", 72, (("U", "U1_rel_m", "U3_rel_m", 1.),
                                      ("A", "A1_abs", "A3_abs", 1.))),
    ("section_resultants.csv", "cut", 143, (("M", "delta_Mx_Nm", "delta_Mz_Nm", 1e-6),)),
)
UNITS = {"U": "m", "A": "m/s^2", "M": "MN*m"}
N = 360


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def csv_bytes(records):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return stream.getvalue().encode("utf-8")


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def replay(root):
    hashes = {}
    def source(name):
        data = (root / name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        check(hashes.setdefault(name, digest) == digest, name)
        return data

    def rows(name):
        return csv.DictReader(io.TextIOWrapper(io.BytesIO(source(name)), encoding="utf-8-sig", newline=""))

    op = json.loads(source("operating_20261226/input_review.json"))
    we7 = json.loads(source("WE_114_D07_A100/job.json"))
    e7 = json.loads(source("NEW21_I7D_D07_A100/job.json"))
    for k in ("wind_sha256", "model_sha256", "dt_s"):
        check(op[k] == we7[k], k)
    check(op["output_sha256"] == we7["source_output_sha256"], "field protocol")
    check(op["shift_s"] == we7["event_onset_s"] == 30, "onset")
    check(we7["d07_deck_sha256"] == e7["deck_sha256"], "D07 parent")
    for name, expected in [("operating_20261226", op["run_sha256"]),
                           ("NEW21_I7D_D07_A100", e7["deck_sha256"]),
                           ("WE_114_D07_A100", we7["deck_sha256"])]:
        fn = name + "/run.inp"
        deck = source(fn)
        check(hashes[fn] == expected, fn)
        check(all(key in deck for key in (b"PT_BALANCE", b"Gravity", b"MODAL_30",
                                          b"*Output, field, op=NEW, frequency=50")), fn)

    spectra = {v["record"]: v for v in rows("review_d07_20261227/I7D_screening_context.csv")}
    check(len(spectra) == 7, "design set")
    target = op["target_Tminus1"]
    for k, v in spectra.items():
        check(float(v["project_screen_target_mps2"]) == target and
              float(v["RotD50_mps2"]) == op["RotD50_I7D"][k], k)
    check(min(spectra, key=lambda k: abs(float(spectra[k]["RotD50_mps2"])-target)) == "D05",
          "closest first-period spectral ordinate")
    check(max(spectra, key=lambda k: float(spectra[k]["RotD50_mps2"])) == "D07", "highest ordinate")
    band = {v["record"]: v for v in rows("advisory_audit_20261227/frequency_band.csv")}
    events = {v["event"]: v["record_station"] for v in
              rows("phase1_final_20261227/hazard_metrics/audit1/events.csv")}
    records = []
    for tag, network, dt_size, expected in [("D05", "TK.5807", 21000, op["ground_sha256"]),
                                            ("D07", "A.C026", 17980, we7["seismic_sha256"])]:
        case = "NEW21_I7D_" + tag
        info = band[tag]
        check(tag+" "+network in events[info["event"]] and network in info["source"], tag)
        inc = "package/inputs/" + case + ".inc"
        motion = source(inc)
        check(hashes[inc] == expected, inc)
        axis, peak = [], 0.
        for line in motion.decode("ascii").splitlines():
            if line.startswith("*Amplitude"):
                axis.append([line.split("name=")[1].split(",")[0], 0])
            elif line.strip():
                t, a = map(float, line.split(","))
                check(abs(t-axis[-1][1]*.005) < 1e-7 and math.isfinite(a), inc)
                peak = max(peak, abs(a))
                axis[-1][1] += 1
        check(axis == [["PE_X", dt_size], ["PE_Z", dt_size]] and abs(peak-.980665) < 1e-8, inc)
        s = spectra[tag]
        records.append(dict(record=tag, case_id=case, event=info["event"], station=network,
                            source=info["source"], samples_per_axis=dt_size, dt_s=.005,
                            duration_s=(dt_size-1)*.005, max_component_mps2=peak, D10_s=s["D10_s"],
                            T1_grid_s=s["T1_grid_s"], RotD50_mps2=s["RotD50_mps2"],
                            project_target_mps2=target, ratio=s["ratio"], release=s["release"],
                            input_sha256=expected))

    profiles, counts, series = {}, {}, {}
    for label, (directory, step, nf, offset) in GROUPS.items():
        meta = json.loads(source(directory + "/summary.json"))
        check((meta["model"], meta["status"], meta["step"], meta["field_frames"],
               meta["expected_field_interval_s"], meta["ring_count"], meta["reference_cut_count"])
              == ("A100", "EXTRACTED", step, nf, .25, 72, 143), step)
        best, last, heights, station = {}, {}, {}, {}
        for filename, site, nsites, fields in TABLES:
            seen = set()
            for row in rows(directory + "/" + filename):
                j = int(row["frame"]) - offset
                if not 0 <= j < N:
                    continue
                point, h = row[site], float(row["height_m"])
                check(math.isfinite(h) and heights.setdefault(point, h) == h, point)
                check(last.get(point, -1) + 1 == j, f"{step} {point} frame {j}")
                last[point] = j
                seen.add(point)
                check(abs(float(row["t_s"]) - (j+offset)/4) < 1e-5, point + " clock")
                for metric, cx, cz, factor in fields:
                    key = metric, point, h
                    x, z = float(row[cx])*factor, float(row[cz])*factor
                    value = math.hypot(x, z)
                    check(math.isfinite(value), point)
                    if key not in best or value > best[key][0]:
                        best[key] = (value, j, x, z)
                    if point == "CUT125":
                        station[j] = (x, z)
            check(len(seen) == nsites, f"{step} {filename}")
        check(len(best) == 287 and len(last) == 215 and set(last.values()) == {N-1}, step)
        check(not profiles or profiles["W"].keys() == best.keys(), "height/site mismatch")
        profiles[label], counts[label], series[label] = best, len(best)*N, station

    profiles_wide, detailed, controls = [], [], []
    for key in sorted(profiles["W"], key=lambda k: ("UAM".index(k[0]), k[2], k[1])):
        measure, site, h = key
        base = dict(measure=measure, site=site, height_m=h, unit=UNITS[measure])
        wide = dict(base)
        for label in GROUPS:
            _, step, _, offset = GROUPS[label]
            val, j, x, z = profiles[label][key]
            wide[label] = val
            detailed.append(dict(**base, load=label, step=step, peak=val, global_s=30+j/4,
                                 event_s=j/4, local_s=(offset+j)/4, frame=offset+j, X=x, Z=z))
        profiles_wide.append(wide)

    def one(label, metric, site):
        return next(v for v in detailed if (v["load"], v["measure"], v["site"]) == (label, metric, site))

    legacy = {(x["step"], x["key"]): x for x in rows("operating_20261226/native_events.csv")}
    other = {x["metric"]: x for x in rows("review_we07_20261227/matched_peaks.csv")}
    nc = 0
    for metric, site, old, new in [("U", "R46_36_U", "T158_U", "ring_U_R46_36_U"),
                                   ("A", "R46_36_U", "T158_A", "ring_A_R46_36_U"),
                                   ("M", "CUT123", "C31_dM", "cut_delta_bending_CUT123"),
                                   ("M", "CUT125", "FL_dM", "cut_delta_bending_CUT125"),
                                   ("M", "CUT127", "S01_dM", "cut_delta_bending_CUT127")]:
        for tag in ("W", "E", "WE"):
            item = legacy[tag, old]
            for suffix, peak, when in [("05", item["value"], item["global_s"]),
                                       ("07", other[new][tag], other[new][tag+"_global_s"])]:
                r = one("W" if tag == "W" else tag + suffix, metric, site)
                check(abs(r["peak"]-float(peak)) < 2e-7 and r["global_s"] == float(when), str(r))
                nc += 1

    for label in GROUPS:
        for metric in "UAM":
            record = max((r for r in detailed if r["load"] == label and r["measure"] == metric),
                         key=lambda r: r["peak"])
            controls.append(record)

    sync = []
    for suffix in ("05", "07"):
        e, we = "E"+suffix, "WE"+suffix
        j = int(one(we, "M", "CUT125")["event_s"]*4)
        wv, ev, cv = (series[k][j] for k in ("W", e, we))
        w, u, y = map(lambda v: math.hypot(*v), (wv, ev, cv))
        dot = sum(a*b for a, b in zip(wv, ev))
        residual = math.hypot(*(a+b-c for a, b, c in zip(wv, ev, cv)))
        check(residual < 1e-4, "aligned moment residual")
        single = max(one("W", "M", "CUT125")["peak"], one(e, "M", "CUT125")["peak"])
        sync.append(dict(case=we, global_s=30+j/4, event_s=j/4, W_MNm=w, E_MNm=u,
                         WE_MNm=y, angle_deg=math.degrees(math.acos(max(-1., min(1., dot/(w*u))))),
                         vector_residual_MNm=residual, larger_single_peak_MNm=single,
                         WE_gain_over_larger_single_pct=100*(y/single-1)))
    summary = dict(model="A100", field_dt_s=.25, points_per_series=N,
                   event_window_s=[0., 89.75], global_window_s=[30., 119.75], per_group=counts,
                   total_scalar_values=sum(counts.values()), checked_reference_pairs=nc,
                   records=records, maxima_by_height=controls, at_peak_moment_CUT125=sync)
    return {"profiles.csv": csv_bytes(profiles_wide), "peaks.csv": csv_bytes(detailed),
            "records.csv": csv_bytes(records), "same_time.csv": csv_bytes(sync),
            "summary.json": encode(summary), "sources.sha256.json": encode(dict(sorted(hashes.items())))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[1])
    parser.add_argument("--out", type=Path, default=HERE)
    arg = parser.parse_args()
    products = replay(arg.root)
    arg.out.mkdir(exist_ok=True, parents=True)
    for filename, content in products.items():
        path = arg.out / filename
        if path.exists():
            check(path.read_bytes() == content, "existing output differs: " + filename)
        else:
            with path.open("xb") as f:
                f.write(content)
    print("PASS", json.loads(products["summary.json"])["total_scalar_values"], "aligned scalar observations")
    print(products["same_time.csv"].decode("utf-8"))
