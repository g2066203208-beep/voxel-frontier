"""Read-only A100/D05 briefing audit. Python >=3.10, NumPy, SciPy. No solver."""
import argparse
import csv
import hashlib
import io
import json
import math
import struct
import zipfile
from pathlib import Path

import numpy as np
from scipy.signal import butter, detrend, find_peaks, sosfiltfilt

# GitHub Actions 51061401275 artifact 17550116701 and the two reviewed Viewer receipts.
ZIP_SHA = "41c39ad673144ed7b65c185632dd2a6aa43ad43430f2b59dbc7dcb3450f2e91b"
OLD_SHA = "2b2ea2f7943ad991cb474608f98cbe32348da24d2771e4e502d8f9f829734fce"
NEW_SHA = "6373b2ecbab086f12292dbfd32d90b25f72bfaef5bdd29916e89e0fc43b8b75a"
STEPS = {"W": ("W_114", 541, 0), "E": ("E_D05", 421, 30), "WE": ("WE_114_D05", 541, 0)}
PARTS = {
    "SSEG_01": (("steel_MPa",), "Mises", 768),
    "FLANGE_SOLID": (("inner_MPa", "outer_MPa"), "Mises", 55296),
    "CSEG_31": (("C31_t_MPa",), "Max. Principal", 384),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def close(x, y, tol, label):
    require(math.isclose(float(x), float(y), abs_tol=tol, rel_tol=0), f"{label}: {x} != {y}")


def checked(path, sha):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == sha, f"SHA-256 mismatch: {path}")
    return data


def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def decode_outb(blob):
    # This archive uses packed FileFmtID 4, 3 channels and 9-byte names.
    header = struct.Struct("<hhii2d6fi")
    fmt, width, channels, n, start, dt, *params = header.unpack_from(blob)
    require((fmt, width, channels, n, start, dt) == (4, 9, 3, 12001, 0., .05), "outb header")
    begin = header.size + params[-1]
    end = begin + 2 * width * (channels + 1)
    names = [blob[k:k+width].strip() for k in range(begin, end, width)]
    require(names == [b"Time", b"YawBrTDxt", b"YawBrTDyt", b"RotSpeed",
                      b"(s)", b"(m)", b"(m)", b"(rpm)"], "outb channels/units")
    packed = np.frombuffer(blob, dtype="<i2", offset=end).reshape(n, channels)
    raw = (packed - np.array(params[3:6])) / np.array(params[:3])
    require(np.isfinite(raw).all() and not np.any(raw[:, 2]), "outb response or rotor speed")
    return start + dt * np.arange(n), raw[:, 0]


def decay(t, y, table, report):
    require(len(t) == len(y) == 12001 and np.isfinite(y).all(), "free-decay samples")
    require(np.allclose(t, np.arange(12001) * .05, atol=1e-10, rtol=0), "free-decay clock")
    dt = float(np.median(np.diff(t)))
    clean = detrend(y)
    freq = np.fft.rfftfreq(len(y), dt)
    amp = np.abs(np.fft.rfft(clean * np.hanning(len(y))))
    band = np.flatnonzero((freq >= .07) & (freq <= .25))
    fft = float(freq[band[np.argmax(amp[band])]])
    sos = butter(3, [.07, .25], btype="bandpass", fs=1 / dt, output="sos")
    filtered = sosfiltfilt(sos, clean)
    ii = find_peaks(filtered, distance=int(3 / dt), prominence=np.max(abs(filtered)) * .01)[0]
    ii = ii[(t[ii] > 10) & (t[ii] < t[-1] - 10)]
    computed = np.column_stack([t[ii], filtered[ii]])
    require(computed.shape == table.shape == (36, 2), "free-decay peak count")
    require(np.allclose(computed, table, atol=1e-9, rtol=0), "free-decay peak times/amplitudes")
    intervals = np.diff(t[ii])
    require(np.all((intervals > 4) & (intervals < 14)), "peak intervals")
    period = float(np.median(intervals))
    pf = 1 / period
    close(period, 7.55, 1e-10, "period")
    close(pf, fft, .005, "FFT/peak consistency")
    stats = dict(samples=len(t), last_time_s=float(t[-1]), dt_s=dt, fft_Hz=fft,
                 fft_bin_Hz=float(freq[1]), peak_period_frequency_Hz=pf,
                 valid_peak_intervals=len(intervals), He_OpenFAST_Hz=.1289,
                 difference_pct=100 * (pf / .1289 - 1), initial_response_m=float(y[0]))
    for key, value in stats.items():
        close(report[key], value, 1e-9, key)
    require(np.allclose(report["response_range_m"], [y.min(), y.max()], atol=1e-9, rtol=0),
            "displacement range")
    return dict(stats, median_period_s=period, peaks=len(ii), model="static-calibrated OpenFAST candidate")


def openfast(path):
    with zipfile.ZipFile(io.BytesIO(checked(path, ZIP_SHA))) as z:
        require(z.testzip() is None, "OpenFAST ZIP CRC")
        log = z.read("solver.log")
        require(b"OpenFAST-v3.5.3" in log and b"OpenFAST terminated normally." in log, "solver log")
        fst = z.read("DTU_10MW_RWT.fst").decode()
        require(all(any(line.split()[:2] == ["0", name] for line in fst.splitlines())
                    for name in ("CompAero", "CompInflow")), "free-decay wind settings")
        t, y = decode_outb(z.read("DTU_10MW_RWT.outb"))
        peaks = np.loadtxt(z.open("peak_times.csv"), delimiter=",", skiprows=1)
        return decay(t, y, peaks, json.loads(z.read("frequency_report.json")))


def tensor_peak(arrays, part, load, clock):
    base = part + "_"
    s = (arrays[base+"G_S_Pa"].astype(float) +
         arrays[f"{base}{load}_{clock}_S_Pa"].astype(float)) / 1e6
    if part == "CSEG_31":
        full = s[..., [0, 3, 4, 3, 1, 5, 4, 5, 2]].reshape(*s.shape[:2], 3, 3)
        v = np.linalg.eigvalsh(full)[..., -1]
    else:
        x, y, z, xy, xz, yz = np.moveaxis(s, -1, 0)
        v = np.sqrt(((x-y)**2 + (y-z)**2 + (z-x)**2) / 2 + 3 * (xy**2 + xz**2 + yz**2))
    require(v.size == PARTS[part][2] and np.isfinite(v).all(), f"{part} integration points")
    i, j = np.unravel_index(np.argmax(v), v.shape)
    return float(v[i, j]), int(arrays[base+"elements"][i]), int(j+1)


def controls(history, locations, arrays):
    values = []
    require(len(history) == sum(c for _, c, _ in STEPS.values()), "full frame count")
    for tag, (step, count, shift) in STEPS.items():
        group = [row for row in history if row["load"] == tag]
        require([int(r["frame"]) for r in group] == list(range(count)), f"{tag} frame sequence")
        for j, row in enumerate(group):
            time = j / 4 - (.005 if j == count-1 else 0.)
            close(row["job_t_s"], time, 1e-5, f"{tag} local clock")
            close(row["common_t_s"], time+shift, 1e-5, f"{tag} shared clock")
        for part, (columns, invariant, size) in PARTS.items():
            data = np.array([[float(row[c]) for c in columns] for row in group])
            require(np.isfinite(data).all(), f"{tag} {part} history")
            j, col = np.unravel_index(np.argmax(data), data.shape)
            local = float(group[j]["job_t_s"])
            common = float(group[j]["common_t_s"])
            clock = round(4 * common)
            peak, element, ip = tensor_peak(arrays, part, tag, clock)
            close(peak, data[j, col], 1e-6, f"{tag} {part} full history MPa")
            target = [r for r in locations if r["load"] == tag and r["quantity"] == columns[col]]
            require(len(target) == 1, f"{tag} {part} location count")
            r = target[0]
            close(common, r["t_s"], 1e-6, f"{tag} {part} location time")
            close(peak, r["value_signed_MPa"], 1e-6, f"{tag} {part} location MPa")
            require((element, ip) == (int(r["element"]), int(r["ip"])), f"{tag} {part} location")
            prefix = "" if tag == "WE" and part != "FLANGE_SOLID" else tag + "_"
            values.append(dict(load=tag, part=part, step=step, frame=int(j), t_s=local,
                               common_s=common, common_frame=clock, invariant=invariant,
                               npz_MPa=peak, element=element, integration_point=ip, ip_count=size,
                               file=f"stress_{prefix}{part}_{j:03d}.png"))
    return values


def audit_claims(expected, records):
    # Optional briefing data table follows the generated maps JSON schema.
    require(len(expected) == len(records), "claim count")
    for row in expected:
        match = [r for r in records if (r["load"], r["part"]) == (row["load"], row["part"])]
        require(len(match) == 1, f"claim key {row['load']} {row['part']}")
        for key, value in row.items():
            label = f"{row['load']} {row['part']} {key}"
            actual = match[0][key]
            if isinstance(value, str):
                require(value == actual, label)
            else:
                close(actual, value, 1e-6 if key == "npz_MPa" else 0, label)


def verify_maps(folder, proof, expected, count):
    hashes = proof["sha256"]
    meta = json.loads(checked(folder/"stress_view.json", hashes["stress_view.json"]))
    log = checked(folder/"viewer_receipt.txt", hashes["viewer_receipt.txt"]).decode().splitlines()
    require(f"#: PASS_NATIVE {count}" in log and len(meta) == count, "Viewer receipt")
    for row in expected:
        name = row["file"]
        png = checked(folder/name, hashes[name])
        require(png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (1800, 1400),
                f"PNG {name}")
        require(log.count("#: PRINT_OK " + Path(name).stem) == 1, f"PRINT_OK {name}")
        for source in (meta, proof["checks"]):
            match = [r for r in source if r["file"] == name]
            require(len(match) == 1, f"Viewer field {name}")
            record = match[0]
            require(record["field"] == "Gravity[-1].S + modal increment S", "stress tensor basis")
            for key in ("part", "step", "frame", "t_s", "invariant", "element", "integration_point", "ip_count"):
                require(row[key] == record[key], f"{name} {key}")
            close(record["ip_peak_Pa"], row["npz_MPa"] * 1e6, 40, name+" Viewer Pa")
            if source is proof["checks"]:
                close(record["npz_MPa"], row["npz_MPa"], 1e-6, name+" NPZ")
                close(record["history_MPa"], row["npz_MPa"], 1e-6, name+" history")


def audit(root, *, zip_path=None, old=None, new=None, transfer=None, frames=None, claims=None):
    transfer = transfer or root / "stage2_transfer_20261229"
    old = old or root / "paper_v18_20261227"
    new = new or root / "figures_single_20261229"
    frames = frames or root / "operating_20261226" / "whole_frames.npz"
    zip_path = zip_path or transfer / "meeting24" / "pptwork" / "OpenFAST_51061401275.zip"
    modal = openfast(zip_path)
    first = json.loads(checked(old/"viewer_proof.json", OLD_SHA))
    last = json.loads(checked(new/"viewer_proof.json", NEW_SHA))
    require(first["source"] == last["source"] == "Abaqus 2025" and last["model"] == "A100",
            "model identity")
    hashes = last["sha256"]
    for key in ("run.odb", "run.inp", "whole_frames.npz", "native_frames.csv"):
        require(hashes[key] == first["sha256"][key], f"different source {key}")
    history = rows(checked(transfer/"history3.csv", hashes["history3.csv"]))
    locations = rows(checked(transfer/"locations.csv", hashes["locations.csv"]))
    with np.load(io.BytesIO(checked(frames, hashes["whole_frames.npz"])), allow_pickle=False) as arrays:
        entries = controls(history, locations, arrays)
    pair = [r for r in entries if r["load"] == "WE" and r["part"] != "FLANGE_SOLID"]
    seven = [r for r in entries if r not in pair]
    audit_claims(seven, rows((new/"map_peaks.csv").read_bytes()))
    verify_maps(old, first, pair, 6)
    verify_maps(new, last, seven, 7)
    if claims:
        audit_claims(entries, json.loads(claims.read_text(encoding="utf-8-sig"))["maps"])
    return dict(openfast=modal, history_rows=len(history), model="A100", maps=entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="NEW21_pilot_20261226 evidence root")
    for option in ("zip-path", "old", "new", "transfer", "frames", "claims"):
        parser.add_argument("--"+option, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
