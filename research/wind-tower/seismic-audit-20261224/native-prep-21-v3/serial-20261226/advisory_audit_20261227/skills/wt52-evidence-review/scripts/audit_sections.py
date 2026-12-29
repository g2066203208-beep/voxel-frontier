"""Read-only cross-check of seven 112 m tied models, actual image files and 59.25 s results."""
import argparse
import collections
import copy
import csv
import hashlib
import json
import math
import re
import zipfile
from pathlib import Path

PAIRS = {"steel_E": ("ES01_99", "ES01_101"), "concrete_E": ("EC31_99", "EC31_101"), "PT_init": ("P99", "P101")}
BASE = "P100"
STEPS = ("PT_BALANCE", "Gravity")
DYN = "WE_114_D05"
INSTANCES = {"FLANGE_SOLID-1": 18144, "CSEG_31-1": 720, "SSEG_01-1": 480, "PT_36X15P2-1": 72}
EXPECTED = {"P100": [206., 36.5, 1280.]}
for col, pair in enumerate(PAIRS.values()):
    for name, f in zip(pair, (0.99, 1.01)):
        EXPECTED[name] = EXPECTED[BASE][:]
        EXPECTED[name][col] *= f


def require(ok, where):
    if not ok:
        raise ValueError(where)


def same(a, b, where, tol=1e-6):
    require(math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol), where)


def canonical(name):
    return BASE if name == "A100" else name


def csv_rows(f):
    with f.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def by(rows, keys, name):
    index = {tuple(r[k] for k in keys): r for r in rows}
    require(len(rows) == len(index), "duplicate " + name)
    return index


def load(root, numeric):
    data = {n: csv_rows(root / (n + ".csv")) for n in ("section_values", "field_coverage")}
    data.update({n: csv_rows(numeric / (n + ".csv")) for n in (
        "model_inputs", "section_arms", "section_xz0_U2", "monitor48", "sensitivity",
        "slide_at_59p25", "viewer_check", "checks")})
    data["history"] = [v for v in csv_rows(numeric / "fixed_histories.csv") if float(v["time_s"]) == 59.25]
    png = {}
    zpath = root / "section7_native_15maps.zip"
    if zpath.exists():
        with zipfile.ZipFile(zpath) as z:
            require(z.testzip() is None, "native images ZIP")
            for k in z.namelist():
                if k.lower().endswith(".png"):
                    n = Path(k).name
                    require(n not in png, "duplicate image")
                    png[n] = z.read(k)
    for r in data["section_values"]:
        n = r["image"]
        require(Path(n).name == n and n.endswith(".png"), "image file name")
        if (root / n).exists():
            val = (root / n).read_bytes()
            require(val == png.get(n, val), "standalone PNG and ZIP disagree")
            png[n] = val
    data["images"] = {n: hashlib.sha256(v).hexdigest() for n, v in png.items() if v.startswith(b"\x89PNG\r\n\x1a\n")}
    return data


def verify(data):
    inputs = data["model_inputs"]
    require(len(inputs) == 7 and {r["case"] for r in inputs} == set(EXPECTED), "cases")
    for k, count in (("WE_loading_sha256", 1), ("inp_sha256", 7)):
        hashes = {r[k] for r in inputs}
        require(len(hashes) == count and all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes), k)
    for r in inputs:
        require(int(r["errors"]) == 0, "solver errors")
        for key, val in zip(("steel_E_GPa", "concrete_E_GPa", "PT_input_MPa"), EXPECTED[r["case"]]):
            same(r[key], val, "one-factor design " + key)
    coverage = {}
    for r in data["field_coverage"]:
        step, obj = r["step"], r["instance"]
        name = canonical(r["case"])
        k = (name, step, obj)
        require(k not in coverage and obj in INSTANCES, "duplicated field")
        full = INSTANCES[obj]
        count = int(r["reported"])
        require(int(r["total"]) == full and 0 <= count <= full and r["complete"] == str(full == count), "U field count")
        same(r["step_time"], 59.25 if step == DYN else 1., "field time")
        require(int(r["frame"]) == {"PT_BALANCE": 2, "Gravity": 3, DYN: 237}[step], "field frame")
        coverage[k] = count == full
    require(set(coverage) == {(c, s, o) for c in EXPECTED for s in (*STEPS, DYN) for o in INSTANCES}, "missing field")
    full_frames = {(c, s) for c in EXPECTED for s in (*STEPS, DYN) if all(coverage[c, s, o] for o in INSTANCES)}
    require(full_frames == {(c, s) for c in EXPECTED for s in STEPS} | {(BASE, DYN)}, "full section availability")
    disps = by(data["section_xz0_U2"], ("case", "stage"), "displacements")
    arms = by(data["section_arms"], ("case", "stage"), "arms")
    require(len(arms) == 14 and len(disps) == 16, "section count")
    seen, files, heights = set(), set(), {}
    for r in data["section_values"]:
        c, s, filename = canonical(r["case"]), r["step"], r["image"]
        require((c, s) in full_frames and (c, s) not in seen and filename not in files, "excess/partial image")
        seen.add((c, s))
        files.add(filename)
        require(data["images"].get(filename) == r["sha256"] and filename.startswith(r["case"] + "_" + s + "_"), "PNG identity")
        same(r["scale"], 1., "scale")
        same(r["step_time"], 59.25 if s == DYN else 1., "snapshot time")
        require(int(r["frame"]) == {"PT_BALANCE": 2, "Gravity": 3, DYN: 237}[s], "snapshot frame")
        v = [float(r[k]) for k in ("Flange_r1600_mm", "Flange_r1985_mm", "Flange_r2485_mm")]
        raw = disps[c, "WE_DELTA_59.25" if s == DYN else s]
        for k, val in zip(("innerFree_U2_mm", "bearingInner_U2_mm", "outer_U2_mm"), v):
            same(raw[k], val, "node " + k)
            if s == DYN:
                same(disps[c, "WE_TOTAL_59.25"][k], float(disps[c, "Gravity"][k]) + val, "increment vs total")
        same(r["inner_down_relative_to_r1985_mm"], v[1] - v[0], "overhang")
        if s in STEPS:
            same(arms[c, s]["D_mm"], v[1] - v[0], "free edge to support")
            same(arms[c, s]["across_entire_plate_mm"], v[2] - v[0], "plate vs interface")
            heights[c, s] = v[2] - v[0]
    require(seen == full_frames and len(files) == 15, "missing images")
    m = data["monitor48"]
    require(len(by(m, ("element", "ip"), "monitors")) == 48 and
            collections.Counter(r["zone"] for r in m) == {"inner": 32, "outer": 16}, "monitor zones")
    tabs = {r["case"]: r for r in data["slide_at_59p25"]}
    require(set(tabs) == set(EXPECTED) and len(data["slide_at_59p25"]) == 7, "comparison table")
    history = by(data["history"], ("case", "metric"), "history")
    channels = ("S01_VM_MPa", "C31_P1_MPa", "inner_VM_MPa", "outer_VM_MPa", "PT_sum_MN")
    require(set(history) == {(c, m) for c in EXPECTED for m in channels}, "time point")
    for (c, metric), r in history.items():
        same(tabs[c][metric], r["value_at_base_location"], "same time same point " + metric)
    svals = by(data["sensitivity"], ("parameter", "scope", "response"), "sensitivity")
    require(len(svals) == 42, "sensitivity count")
    for (param, scope, metric), r in svals.items():
        minus, plus = PAIRS[param]
        require(scope in ("59.25_fixed", "window_extreme"), "time window")
        lo, ref, hi = [float(r[k]) for k in ("minus", "reference", "plus")]
        if scope == "59.25_fixed":
            for c, v in zip((minus, BASE, plus), (lo, ref, hi)):
                same(v, tabs[c][metric], "sensitivity source " + metric)
        require(abs(ref) > 1.e-10, "denominator")
        same((hi - lo) / (0.02 * ref), r["S"], "central difference")
    require(len(data["viewer_check"]) == 180 and len(data["checks"]) == 324, "audit rows")
    for r in data["viewer_check"]:
        same(r["from_archive_mm"], r["from_viewer_mm"], "Viewer")
        require(0 <= float(r["max_error_across_U123_mm"]) < 1e-6, "U123 error")
    for r in data["checks"]:
        same(r["calculated"], r["previous"], r["id"])
    return {"cases": 7, "common_static_sections": 14, "dynamic_increment_sections": 1,
            "dynamic_at_s": 59.25, "complete_dynamic_model": "A100",
            "flange_monitor_zones": [32, 16], "fixed_point_checks": len(history), "sensitivity_rows": len(svals),
            "plate_delta_U2_mm_PT": [heights[c, STEPS[0]] for c in ("P99", BASE, "P101")],
            "input_warnings": [int(i["input_warnings"]) for i in inputs],
            "analysis_warnings": [int(i["analysis_warnings"]) for i in inputs]}


def negative_tests(d):
    bad = [("section_values", "Flange_r2485_mm", "0"), ("section_values", "scale", "2"),
           ("section_values", "sha256", "0" * 64), ("field_coverage", "complete", "False"),
           ("model_inputs", "concrete_E_GPa", "70"), ("model_inputs", "WE_loading_sha256", "0" * 64),
           ("monitor48", "zone", "unknown"), ("section_arms", "D_mm", "8.128"),
           ("history", "value_at_base_location", "0"), ("sensitivity", "S", "123"),
           ("checks", "calculated", "9999999"), ("viewer_check", "max_error_across_U123_mm", "2")]
    for key, column, value in bad:
        sample = copy.deepcopy(d)
        sample[key][0][column] = value
        try:
            verify(sample)
        except ValueError:
            continue
        raise RuntimeError("counterexample accepted " + key + "/" + column)
    return len(bad)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("native", type=Path)
    ap.add_argument("numeric", type=Path, nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    dataset = load(args.native, args.numeric or args.native / "numeric")
    result = verify(dataset)
    if args.self_test:
        result["counterexamples_rejected"] = negative_tests(dataset)
    print(json.dumps(result, indent=2))
