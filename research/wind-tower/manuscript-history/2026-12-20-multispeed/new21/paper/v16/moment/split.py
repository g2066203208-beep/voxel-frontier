"""Postprocess saved section vectors. Python 3.9+, no solver or third-party package."""
from pathlib import Path
import csv
import hashlib
import json
from math import hypot, isfinite
from collections import defaultdict

out = Path(__file__).resolve().parent
root = out.parents[2]
files, err = {}, defaultdict(float)
groups, prior = defaultdict(list), {}
parts = ("C", "T", "CT", "S")


def path(name):
    p = root / name
    files[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(name):
    with path(name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(key, diff, tol=2e-7):
    if not isfinite(diff) or abs(diff) > tol:
        raise ValueError((key, diff))
    err[key] = max(err[key], abs(diff))


def sub(a, b):
    return (a[0]-b[0], a[1]-b[1])


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]


initial = {}
for code in ("A", "A120", "B", "B120"):
    raw = json.loads(path("sections/"+code+"_check.json").read_bytes())["initial_MN_MNm"]
    initial[code] = {k: (raw[k][3], raw[k][5]) for k in parts}

for stem in ("sections/A_", "sections/B_", "rated/results/"):
    for r in read(stem+"transfer.csv"):
        if stem.startswith("rated") and r["case"] == "E07":
            continue
        prior[r["case"], int(r["thickness_mm"])] = r

for code in ("A", "A120", "B", "B120", "R"):
    rated = code == "R"
    name = "rated/results/sections.csv" if rated else "sections/"+code+"_frames.csv"
    for r in read(name):
        case = r["case"]
        mm = int(r["mm"]) if rated else (120 if code.endswith("120") else 100)
        init = initial[("A120" if mm == 120 else "A") if rated else code]

        def vec(p, k):
            return tuple(float(r[p+k+"_M"+ax+"_MNm"]) for ax in "xz")

        p = "" if rated else "s"
        s = {k: vec(p, k) for k in parts}
        d = {k: sub(s[k], init[k]) if rated else vec("d", k) for k in parts}
        for k in parts:
            check("total_minus_initial_minus_increment_MNm", hypot(*sub(sub(s[k], init[k]), d[k])))
        for v in (init, d, s):
            check("CT_minus_C_minus_T_MNm", hypot(*sub(sub(v["CT"], v["C"]), v["T"])))
        for k in ("CT", "S"):
            check("norm_MNm", hypot(*s[k])-float(r[p+k+"_M_MNm"]))
        t = float(r["t_s"])
        if rated and case == "E07":
            other = groups[case, mm][int(round(t))]
            assert t == other[0]
            for k in parts:
                check("E07_duplicate_MNm", hypot(*sub(s[k], other[2][k])))
            continue
        groups[case, mm].append((t, float(r["plate_MPa"]), s, init, d))

assert len(groups) == 24 and groups.keys() == prior.keys()
rows = []
for (case, mm), data in sorted(groups.items()):
    assert len(data) == len(set(z[0] for z in data)) == 250
    ref = prior[case, mm]
    for event, key in (("plate", lambda z: z[1]), ("CT", lambda z: hypot(*z[2]["CT"]))):
        t, stress, s, init, d = max(data, key=key)
        M = hypot(*s["CT"])
        u = tuple(x/M for x in s["CT"])
        row = dict(case=case, mm=mm, event=event, t_s=t, plate_MPa=stress,
                   CT_M_MNm=M, S_M_MNm=hypot(*s["S"]), ux=u[0], uz=u[1])
        for suffix, v in (("initial", init), ("increment", d), ("total", s)):
            for k in ("C", "T", "CT"):
                row[f"{k}_{suffix}_MNm"] = dot(v[k], u)
            check("projection_sum_MNm", dot(v["CT"], u)-dot(v["C"], u)-dot(v["T"], u))
        # Independent cosine-law identity applied to the triangle of moment vectors.
        proj = row["T_total_MNm"]
        check("cosine_identity_MNm", proj-(M*M+dot(s["T"], s["T"])-dot(s["C"], s["C"]))/(2*M))
        row["T_pct"] = 100*proj/M
        row["C_pct"] = 100*row["C_total_MNm"]/M
        check("share_sum_pp", row["T_pct"]+row["C_pct"]-100, 1e-6)
        if event == "plate":
            check("legacy_T_projection_MNm", proj-float(ref["T_projection_on_CT_MNm"]))
            check("legacy_plate_time_s", t-float(ref["plate_t_s"]))
            check("legacy_plate_MPa", stress-float(ref["plate_max_MPa"]))
        else:
            check("legacy_CT_MNm", M-float(ref["CT_M_max_MNm"]))
            check("legacy_CT_time_s", t-float(ref["CT_M_t_s"]))
        rows.append(row)

summary = {}
for event in ("plate", "CT"):
    shares = {(r["case"], r["mm"]): r["T_pct"] for r in rows if r["event"] == event}
    delta = {c: shares[c, 120]-shares[c, 100] for c, m in shares if m == 100}
    summary[event] = dict(change_pp=delta, max_abs_change_pp=max(map(abs, delta.values())))
    for m in (100, 120):
        x = [v for (k, i), v in shares.items() if i == m]
        summary[event][str(m)+"_T_pct"] = [min(x), max(x)]
with (out/"split.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
audit = dict(input_sha256=files, unique_frames=sum(map(len, groups.values())),
             selected_rows=len(rows), unique_selected_frames=len({(r["case"],r["mm"],r["t_s"]) for r in rows}),
             max_abs_errors=err, summary=summary)
(out/"split_check.json").write_bytes((json.dumps(audit, indent=2, sort_keys=True)+"\n").encode())
print(summary)
