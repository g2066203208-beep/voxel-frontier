"""Exploratory candidate spectrum screen against the archived 7-degree rare target.

This is a preliminary comparison only, not a formal ground-motion selection.
It preserves the original v1 script and CSV.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


parser = argparse.ArgumentParser(description="Preliminary ground-motion spectrum screen; not formal record selection.")
parser.add_argument("--candidate-root", required=True, type=Path, help="Extracted T079_NINE_REAL_SOURCE_CANDIDATES directory")
parser.add_argument("--audit-root", required=True, type=Path, help="Directory containing R4_modes.csv and spectrum.csv")
parser.add_argument("--output", required=True, type=Path, help="Output CSV path")
args = parser.parse_args()
ROOT = args.candidate_root.resolve()
AUDIT = args.audit_root.resolve()
OUT = args.output.resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
MODE_SCENARIO = "I7F"
MODE_EQ = "EQ01"
TARGET_SCENARIO = "I7R"
TARGET_EQ = "EQ07"
TARGET_LABEL = "legacy GeoNet 2016p858000, NNZ; I7R target spectrum"
TARGET_DAMPING_PCT = 5.0
STATUS = "PRELIMINARY_SCREEN_ONLY_NOT_FORMAL_SELECTION"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def interp_loglog(xs, ys, x):
    if x < xs[0] or x > xs[-1]:
        raise ValueError(f"{x} outside [{xs[0]}, {xs[-1]}]")
    for i in range(1, len(xs)):
        if xs[i] >= x:
            x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
            if x == x0:
                return y0
            if x == x1:
                return y1
            if y0 <= 0 or y1 <= 0:
                raise ValueError("Log-log interpolation requires positive spectral ordinates")
            q = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return math.exp(math.log(y0) + q * (math.log(y1) - math.log(y0)))
    return ys[-1]


def candidate_pga_components(candidate, record_dir):
    """Return separate horizontal and vertical PGAs with source component labels."""
    receipt = json.loads((record_dir / "receipt.json").read_text(encoding="utf-8"))

    # ESM receipts identify the channels explicitly in their source headers.
    headers = receipt.get("headers")
    if headers:
        horizontal = []
        vertical = []
        for item in headers:
            stream = item.get("stream", "").upper()
            pga_cm_s2 = item.get("header", {}).get("PGA_CM/S^2")
            if pga_cm_s2 is None:
                continue
            value = abs(float(pga_cm_s2)) / 100.0
            if stream in {"HNE", "HNN", "HNW", "HNS"}:
                horizontal.append((stream, value))
            elif stream in {"HNZ", "HNZ1", "HNZ2", "HNZV"}:
                vertical.append((stream, value))
        if len(horizontal) != 2 or len(vertical) != 1:
            raise RuntimeError(
                f"Unexpected ESM PGA component inventory for {candidate['id']}: "
                f"horizontal={horizontal}, vertical={vertical}"
            )
        return horizontal, vertical

    # GeoNet's numeric QC sidecar contains component and PGA arrays in the same
    # documented order. The outer receipt only links to that sidecar.
    qc_path = record_dir / "DSLC_numeric_QC.json"
    if qc_path.exists():
        qc = json.loads(qc_path.read_text(encoding="utf-8"))
        labels = qc.get("component", [])
        pga = qc.get("PGA_m_s2", [])
    else:
        labels = receipt.get("component", [])
        pga = candidate.get("pga", [])
    if len(labels) != len(pga):
        raise RuntimeError(f"Component/PGA count mismatch for {candidate['id']}")
    horizontal, vertical = [], []
    for label, value in zip(labels, pga):
        item = (label, abs(float(value)))
        if label.upper() in {"UP", "DOWN", "VERTICAL", "Z"}:
            vertical.append(item)
        else:
            horizontal.append(item)
    if len(horizontal) != 2 or len(vertical) != 1:
        raise RuntimeError(
            f"Unexpected GeoNet PGA component inventory for {candidate['id']}: "
            f"horizontal={horizontal}, vertical={vertical}"
        )
    return horizontal, vertical


meta_path = ROOT / "NINE_SOURCE_CANDIDATES.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
mode_path = AUDIT / "R4_modes.csv"
target_path = AUDIT / "spectrum.csv"
modes = [
    r for r in read_csv(mode_path)
    if r["scenario"] == MODE_SCENARIO and r["eq"] == MODE_EQ
]
modes.sort(key=lambda r: int(r["mode"]))
if len(modes) != 30:
    raise RuntimeError(f"Expected 30 R4 modes, got {len(modes)}")
periods = [float(r["period_s"]) for r in modes]

target_curve = [
    r for r in read_csv(target_path)
    if r["scenario"] == TARGET_SCENARIO
    and r["eq"] == TARGET_EQ
    and float(r["T_s"]) > 0
]
target_curve.sort(key=lambda r: float(r["T_s"]))
curve_x = [float(r["T_s"]) for r in target_curve]
curve_y = [float(r["CD_target_ms2"]) for r in target_curve]
band = [r for r in target_curve if r["in_band"].lower() == "true"]
if len(band) != 38:
    raise RuntimeError(f"Expected 38 declared band points, got {len(band)}")
band_x = [float(r["T_s"]) for r in band]
expected_lo, expected_hi = 0.2 * periods[0], periods[0]
if not math.isclose(min(band_x), expected_lo, rel_tol=0, abs_tol=1e-9):
    raise RuntimeError("Declared band lower endpoint is not 0.2*T1")
if not math.isclose(max(band_x), expected_hi, rel_tol=0, abs_tol=1e-9):
    raise RuntimeError("Declared band upper endpoint is not T1")

results = []
for candidate in meta["rows"]:
    matches = list((ROOT / "records").glob(candidate["id"] + "_*"))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one record dir for {candidate['id']}, got {matches}")
    folder = matches[0]
    spectra_path = folder / "spectra_5pct.csv"
    spectra = read_csv(spectra_path)
    xs = [float(r["T_s"]) for r in spectra]
    ys = [float(r["RotD50_m_s2"]) for r in spectra]
    if len(xs) < 2 or any(x <= 0 for x in xs) or any(y <= 0 for y in ys):
        raise RuntimeError(f"Invalid spectrum data for {candidate['id']}")
    if any(a >= b for a, b in zip(xs, xs[1:])):
        raise RuntimeError(f"Candidate periods are not strictly increasing: {candidate['id']}")

    sa_modes = [interp_loglog(xs, ys, period) for period in periods]
    target_modes = [interp_loglog(curve_x, curve_y, period) for period in periods]
    scale = target_modes[0] / sa_modes[0]
    ratios = [scale * sa / target for sa, target in zip(sa_modes, target_modes)]
    band_ratios = [
        scale * interp_loglog(xs, ys, float(r["T_s"])) / float(r["CD_target_ms2"])
        for r in band
    ]
    rms = math.sqrt(sum((value - 1.0) ** 2 for value in band_ratios) / len(band_ratios)) * 100
    h_pga, v_pga = candidate_pga_components(candidate, folder)
    hmax = max(value for _, value in h_pga)
    vmax = max(value for _, value in v_pga) if v_pga else None
    results.append({
        "candidate_internal_id": candidate["id"],
        "candidate_role": candidate["role"],
        "candidate_event": candidate["event"],
        "candidate_station": candidate["station"],
        "candidate_network": candidate["network"],
        "candidate_Mw": candidate.get("mw"),
        "candidate_duration_s": candidate.get("duration"),
        "target_spectrum_label": TARGET_LABEL,
        "target_scenario": TARGET_SCENARIO,
        "target_eq_internal_label_legacy": TARGET_EQ,
        "target_damping_pct": TARGET_DAMPING_PCT,
        "R4_mode_source_scenario": MODE_SCENARIO,
        "R4_mode_source_eq_label": MODE_EQ,
        "R4_T1_s": periods[0],
        "R4_Sa_RotD50_T1_ms2": sa_modes[0],
        "target_Sa_T1_ms2": target_modes[0],
        "common_scale_to_R4_T1": scale,
        "scaled_PGA_horizontal_max_ms2": hmax * scale,
        "scaled_PGA_vertical_ms2": vmax * scale if vmax is not None else "",
        "horizontal_PGA_components": ";".join(f"{k}:{v:.9g}" for k, v in h_pga),
        "vertical_PGA_components": ";".join(f"{k}:{v:.9g}" for k, v in v_pga),
        "ratio_T1_after_scale": ratios[0],
        "ratio_T2_after_scale": ratios[1],
        "ratio_T3_after_scale": ratios[2],
        "ratio_T4_after_scale": ratios[3],
        "RMS_relative_error_0p2T1_to_T1_pct": rms,
        "band_period_min_s": min(band_x),
        "band_period_max_s": max(band_x),
        "band_points": len(band),
        "max_abs_relative_error_band_pct": max(abs(value - 1) for value in band_ratios) * 100,
        "ratio_T0p4_after_T1_scale": scale * interp_loglog(xs, ys, 0.4) / interp_loglog(curve_x, curve_y, 0.4),
        "candidate_original_sha256": candidate["original_sha256"],
        "candidate_spectrum_csv_sha256": sha256(spectra_path),
        "target_spectrum_csv_sha256": sha256(target_path),
        "R4_modes_csv_sha256": sha256(mode_path),
        "formal_design_status": STATUS,
    })

out_path = args.output.resolve()
with out_path.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)

print(f"target={TARGET_LABEL}; damping={TARGET_DAMPING_PCT:g}%")
print(f"T1={periods[0]:.12g} s; band={min(band_x):.12g}..{max(band_x):.12g} s; points={len(band)}")
print(f"output={out_path}")
for row in results:
    print(
        row["candidate_internal_id"],
        f"SF={row['common_scale_to_R4_T1']:.3f}",
        f"T1-4={row['ratio_T1_after_scale']:.3f},{row['ratio_T2_after_scale']:.3f},"
        f"{row['ratio_T3_after_scale']:.3f},{row['ratio_T4_after_scale']:.3f}",
        f"RMS={row['RMS_relative_error_0p2T1_to_T1_pct']:.1f}%",
        f"PGA_Hmax={row['scaled_PGA_horizontal_max_ms2']:.3f}",
        f"PGA_V={row['scaled_PGA_vertical_ms2']}",
    )




