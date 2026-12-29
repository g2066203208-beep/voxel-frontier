"""Confirm 109.2 m contact values against independent archived output. Never call Abaqus."""
from pathlib import Path as P
import csv, io, json, math, struct, hashlib
from collections import defaultdict

base = P(__file__).resolve().parent
src = base.parent/'stage2_joint_20261227'/'seam_screen'/'single_joint'
checks = {}
def require(condition, message):
    if not condition:
        raise ValueError(message)
def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1<<20), b""):
            h.update(b)
    key = ("native/"+str(path.relative_to(src)).replace("\\","/")) if src in path.parents else path.name
    checks[key] = h.hexdigest()
    return checks[key]
def rows(path):
    sha(path)
    return list(csv.DictReader(io.StringIO(path.read_text("utf-8-sig"))))
def save(filename, data):
    path = base / filename
    if not path.exists():
        with path.open("xb") as f:
            f.write(data.encode("utf8"))
    require(path.read_bytes() == data.encode("utf8"), filename)
    sha(path)

summary = {r["case"]:r for r in rows(src/"pair_results/contact_summary.csv")}
history = {(r["case"], r["step"], int(r["frame"])):r for r in rows(src/"pair_results/contact_history.csv")}
digest = json.loads((src/"pair_results/extracted_sha.json").read_text("utf8"))
steps = json.loads((base/"viewer_native.json").read_text("utf8"))
run = json.loads((base/"viewer_run.json").read_text("utf-8-sig"))
require(run["exitCode"] == 0 and len(steps) == 2, "Viewer completion")
rpy = base / "abaqus.rpy"
if rpy.exists():
    text = rpy.read_text("utf8",errors="replace")
    require("#*" not in text and "Traceback" not in text, "replay errors")
    save("viewer_receipt.txt", "\n".join(s for s in text.splitlines() if s.startswith(
        ("# Abaqus/Viewer Release", "#: VARIABLE", "#: DISPLAY", "#: PRINT_OK",
         "#: PASS_NATIVE_CONTACT", "#: RT script done")))+"\n")
log = (base/"viewer_receipt.txt").read_text("utf8")
require(log.count("PRINT_OK") == 4 and "PASS_NATIVE_CONTACT 2" in log and "RT script done" in log,
        "replay count")
report, full = [], []
for load in steps:
    tag = load["job"]
    step = load["step"]
    require(tag in ("GAP56","GAP70") and step == "S"+tag[-2:]+"_F_CONTROL", tag)
    require(load["frame"] == 22 and load["load_fraction"] == 1., tag)
    for typ in ("odb", "inp"):
        require(sha(src/tag/("run."+typ)) == load[typ+"_sha256"], typ)
    records = tag+"/ramp/contact_nodes.csv"
    require(sha(src/records) == digest[records], records)
    data = rows(src/records)
    require(len(data) == 9504, "node rows")
    nodes = {v["node"]:v for v in load["nodes"]}
    require(len(nodes) == 144, "node count")
    by_frame = defaultdict(dict)
    for r in data:
        node = int(r["node31"])
        table = by_frame[(tag, r["step"], int(r["frame"]))]
        require(node not in table, "duplicate node")
        table[node] = r
    require(len(by_frame) == 66, "contact frames")
    onset = []
    for key, table in by_frame.items():
        check = history[key]
        require(set(nodes) == set(table), str(key))
        pairs = [(float(r["COPEN_mm"]),float(r["CPRESS_MPa"])) for r in table.values()]
        require(all(math.isfinite(g) and math.isfinite(p) and p>=0 for g,p in pairs), str(key))
        n = sum(g>0 and p==0 for g,p in pairs)
        require(n == int(check["positive_gap_zero_pressure_n"]), str(key))
        require(sum(g>0 for g,p in pairs) == int(check["positive_gap_n"]), str(key))
        if n:
            require(key[1] == step, "initial separation")
            onset.append([key[2], float(check["load_fraction"]), n])
    final = by_frame[(tag,step,22)]
    for i, record in sorted(nodes.items()):
        r = final[i]
        g,p = record["COPEN_m"]*1000.,record["CPRESS_Pa"]*1e-6
        require(abs(g-float(r["COPEN_mm"]))<1e-10 and abs(p-float(r["CPRESS_MPa"]))<1e-10,
                f"{tag} {i} values")
        require(all(record[k]==float(r[k]) for k in ("X_m","Z_m")) and abs(record["Y_m"]-109.2)<2e-5,
                f"{tag} {i} coordinates")
        full.append(dict(job=tag,step=step,frame=22,load_fraction=1.,node31=i,node30=r["node30"],
                         theta_deg=r["theta_deg"],radius_m=r["radius_m"],COPEN_mm=g,CPRESS_MPa=p,
                         positive_gap=int(g>0),positive_gap_zero_pressure=int(g>0 and p==0)))
    actual = sum(r["positive_gap_zero_pressure"] for r in full if r["job"]==tag)
    require(actual == int(summary[tag]["positive_gap_zero_pressure_n"]) == load["open_zero_pressure"],
            "same-node criterion")
    for item in load["fields"]:
        path = base/item["file"]
        require(item["method"].startswith("Consolidated native field") and
                item["count"] == 144 and "PRINT_OK "+path.stem in log, path.name)
        require(item["limits"] == ([-.003,.033] if item["unit"]=="m" else [0.,45e6]), path.name)
        require(struct.unpack(">II",path.read_bytes()[16:24])==(1800,1400), path.name)
        sha(path)
    maximum = max((r for r in full if r["job"]==tag),key=lambda r:r["COPEN_mm"])
    require(abs(maximum["COPEN_mm"]-float(summary[tag]["open_max_mm"])) < 1e-8, tag)
    report.append(dict(job=tag, step=step, frame=22, load_fraction=1., history_rows=len(data),
                       peak=maximum, positive_gap=sum(r["positive_gap"] for r in full if r["job"]==tag),
                       positive_gap_zero_pressure=actual, onset_frame_fraction_count=onset[:1]))
require(sorted(r["job"] for r in report)==["GAP56","GAP70"],"jobs")
buff = io.StringIO(newline="")
out = csv.DictWriter(buff, fieldnames=list(full[0]), lineterminator="\n")
out.writeheader()
out.writerows(full)
save("full_load_nodes.csv",buff.getvalue())
for filename in ("viewer_native.json","viewer_run.json","viewer_receipt.txt","viewer_109.py",
                 "run_viewer.ps1","verify_contact.py"):
    sha(base/filename)
save("proof.json",json.dumps(dict(result=report,sha256=checks),allow_nan=False,indent=2)+"\n")
print("Verified 19,008 node entries, 288 native full-load entries, 4 PNGs.")
for row in report:
    print(row["job"],row["positive_gap_zero_pressure"],row["onset_frame_fraction_count"])
