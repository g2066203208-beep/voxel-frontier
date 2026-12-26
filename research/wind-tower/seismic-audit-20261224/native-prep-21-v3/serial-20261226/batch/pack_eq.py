"""Archive one completed NEW21 I8R A100 case. Keep the ODB and all prior files."""
import hashlib
import json
import os
from pathlib import Path as P
import re
import uuid
import zipfile

ROOT = P("D:/WT52/I8R/NEW21_pilot_20261226")
LIMIT = 24_000_000
RECEIPT = P("local_archives.json")


def check(flag, message):
    if not flag:
        raise RuntimeError(message)


def file(path):
    p = P(path)
    check(p.is_file() and not p.is_symlink() and p.resolve() == P.cwd() / p,
          "missing or redirected file: " + str(p))
    check(p.resolve().is_relative_to(P.cwd()), "outside case: " + str(p))
    return p


def digest(stream):
    h = hashlib.sha256()
    for data in iter(lambda: stream.read(4 << 20), b""):
        h.update(data)
    return h.hexdigest()


def sha(path):
    with file(path).open("rb") as f:
        return digest(f)


def read(path):
    return json.loads(file(path).read_text(encoding="utf-8-sig"))


def stage(path):
    return path.with_name("." + path.name + "." + uuid.uuid4().hex + ".partial")


def publish(tmp, path):
    # Windows rename atomically fails on an existing target. Never replace.
    check(os.name == "nt" and path.parent == P(".") and not path.exists(), str(path))
    tmp.rename(path)


def put(path, data):
    if path.exists():
        check(file(path).read_bytes() == data, "existing content differs: " + path.name)
        return
    tmp = stage(path)
    with tmp.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    check(file(tmp).read_bytes() == data, "incomplete write: " + tmp.name)
    publish(tmp, path)


def verify_zip(src, expected, manifest=False):
    with zipfile.ZipFile(file(src)) as z:
        names = set(expected)
        if manifest:
            names.add("manifest.json")
            check(json.loads(z.read("manifest.json")) == expected, "manifest differs")
        check(len(z.namelist()) == len(names) and set(z.namelist()) == names,
              "archive entry list differs: " + src.name)
        for name, h in expected.items():
            with z.open(name) as f:
                check(digest(f) == h, "bad member: " + name)


def package(src):
    size = file(src).stat().st_size
    h = sha(src)
    parts = []
    if size <= LIMIT:
        parts.append(dict(name=src.name, sha256=h, bytes=size))
    else:
        joined = hashlib.sha256()
        with src.open("rb") as f:
            for i, data in enumerate(iter(lambda: f.read(LIMIT), b""), 1):
                p = P(src.name + ".%03d" % i)
                put(p, data)
                saved = file(p).read_bytes()
                joined.update(saved)
                parts.append(dict(name=p.name, sha256=hashlib.sha256(saved).hexdigest(),
                                  bytes=len(saved)))
        check(joined.hexdigest() == h and sum(v["bytes"] for v in parts) == size,
              "split verification failed: " + src.name)
    return dict(name=src.name, sha256=h, bytes=size, parts=parts)


def main():
    key = P.cwd().name
    check(os.name == "nt" and re.fullmatch(r"NEW21_I8R_R0[1-7]_A100", key)
          and P.cwd().resolve() == ROOT / key, "unexpected working directory")
    check(not P("run.lck").exists(), "active analysis")
    regular, joint = P(key + "_pilot.zip"), P(key + "_joint.zip")
    if RECEIPT.exists():
        # A committed receipt is immutable, including its part names and hashes.
        prior = read(RECEIPT)
        check([x["name"] for x in prior] == [regular.name, joint.name], "receipt identity")
        for p, row in zip([regular, joint], prior):
            check(sha(p) == row["sha256"], "archive changed: " + p.name)
            check(package(p) == row, "receipt mismatch: " + p.name)
        print(json.dumps(prior))
        return

    job, summary = read("job.json"), read("verified/summary.json")
    results, receipt = read("pilot_results.json"), read("joint_v1/receipt.json")
    check(key == job["case_id"] + "_" + job["model"] == results["case"] == receipt["key"],
          "case identity")
    check(sha("run.inp") == job["deck_sha256"] == summary["source_deck_sha256"]
          == receipt["deck"] == results["inp_sha256"], "deck hash")
    check(results["odb_retained"] and sha("run.odb") == results["odb_sha256"], "ODB hash")
    check("THE ANALYSIS HAS COMPLETED SUCCESSFULLY" in file("run.sta").read_bytes().decode("latin1")
          and b"Abaqus JOB run COMPLETED" in file("solve_console.log").read_bytes(),
          "missing native completion")
    check(summary["status"] == "EXTRACTED" and summary["missing_RF_frames"] == 0
          and summary["missing_strain_frames"] == 0, "incomplete native fields")
    check(len(receipt["checks"]) == 5 and sha(joint) == results["joint_file_sha256"],
          "joint archive or peak verification mismatch")
    members = dict(receipt["files"])
    check(set(members) == {"joint.npz", "profiles.csv", "tendons.csv"}, "joint receipt")
    members["receipt.json"] = sha("joint_v1/receipt.json")
    for name in ("joint_read.py", "joint_check.py", "wind_read.py"):
        members[name] = sha(name)
    verify_zip(joint, members)

    files = """job.json verify_start.py pilot_start.json pilot_results.json pilot.log
               plate_sampling.csv datacheck_receipt.json datacheck_console.log solve_console.log
               extract_console.log run.sta run.msg run.dat run_dc.dat run_dc.msg wind_read.py
               run_batch.ps1 audit_eq.py pack_eq.py joint_read.py joint_check.py joint_read.log
               joint_check.log joint_v1/receipt.json base_motion.csv run.inp modal_checks.py
               modal_checks.json transition.py transition.json""".split()
    files.extend(s for s in ("precheck.json", "verify_case.py", "RUN_DC_ONLY.ps1") if P(s).exists())
    for folder in ("geometry", "verified"):
        d = P(folder)
        check(d.is_dir() and d.resolve() == P.cwd() / d, "invalid directory: " + folder)
        files.extend(sorted(p.as_posix() for p in d.rglob("*") if p.is_file()))
    required = {"geometry/geometry.json", "geometry/geometry.npz", "verified/summary.json",
                "verified/critical_stress_peaks.csv", "verified/extra.npz", "verified/initial.json",
                "verified/section_resultants.csv", "verified/region_stress_frames.csv",
                "verified/PT_stress_frames.csv", "verified/joint_ring_differences.csv",
                "verified/RNA_reference.csv", "verified/ring_history.csv", "verified/base_reactions.csv"}
    check(required.issubset(files), "missing native outputs: " + str(required.difference(files)))
    hashes = {name: sha(name) for name in files}
    if regular.exists():
        verify_zip(regular, hashes, manifest=True)
    else:
        tmp = stage(regular)
        with zipfile.ZipFile(tmp, "x", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
            for name in files:
                z.write(name, name)
            z.writestr("manifest.json", json.dumps(hashes, indent=2))
        verify_zip(tmp, hashes, manifest=True)
        publish(tmp, regular)
    receipts = [package(regular), package(joint)]
    check(not P("run.lck").exists(), "solver became active")
    put(RECEIPT, (json.dumps(receipts, indent=2) + "\n").encode("utf-8"))
    check(read(RECEIPT) == receipts, "local receipt readback")
    print(json.dumps(receipts))


if __name__ == "__main__":
    main()

