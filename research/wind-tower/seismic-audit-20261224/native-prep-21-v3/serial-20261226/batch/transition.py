"""Report all joint control frames separately. Every cut in one event is simultaneous."""
from pathlib import Path
import csv
import json
import math
import re
import sys

if not __debug__:
    raise RuntimeError("Run without -O; assertions are required.")
v = Path("verified")


def rows(name):
    with (v/(name+".csv")).open(newline="") as f:
        yield from csv.DictReader(f)


def summarize():
    res = json.loads(Path("pilot_results.json").read_text())
    assert res["case"]==Path.cwd().name and re.fullmatch(r"NEW21_I8R_R0[1-7]_A100",res["case"])
    cid = res["case"].removesuffix("_A100")
    [src] = [r for r in csv.DictReader(Path("../package/input_manifest63.csv").read_text(encoding="utf-8-sig").splitlines()) if r["case_id"]==cid]
    n, dt = int(src["npts"]), float(src["dt_s"])
    nf = (n-1+49)//50+1
    assert dt==.005 and nf==res["field_frames"] and len(res["critical_fields"])==5
    pt = list(rows("PT_stress_frames"))
    assert len(pt)==nf
    t = [float(r["t_s"]) for r in pt]
    assert all(int(r["frame"])==i and abs(t[i]-min(50*i,n-1)*dt)<1e-5 for i,r in enumerate(pt))
    axial = [float(r["sum_axial_force_MN"]) for r in pt]
    events = {}
    for region,metric,frame,tm,element,ip,value,angle in res["critical_fields"]:
        assert 0<=frame<nf and abs(tm-t[frame])<1e-6
        event = events.setdefault(frame,dict(frame=frame,time_s=tm,controls=[],cuts=[],PT_total_MN=axial[frame],rotation_differences_rad={}))
        event["controls"].append(dict(region=region,metric=metric,element=element,ip=ip,value_MPa=value,angle_deg=angle))
    for r in rows("section_resultants"):
        i = int(r["frame"])
        if i not in events or r["part"] not in ["SSEG_01","CSEG_31","FLANGE_SOLID"]:
            continue
        assert abs(float(r["t_s"])-t[i])<1e-6
        x,z = [float(r["delta_"+k+"_Nm"])*1e-6 for k in ("Mx","Mz")]
        events[i]["cuts"].append(dict(cut=r["cut"],part=r["part"],height_m=float(r["height_m"]),dMx_MNm=x,dMz_MNm=z,dM_horizontal_MNm=math.hypot(x,z)))
    rot = {}
    for r in rows("joint_ring_differences"):
        i, k = int(r["frame"]), r["pair"]
        assert abs(float(r["t_s"])-t[i])<1e-6
        a = math.hypot(float(r["dtheta_X_rad"]),float(r["dtheta_Z_rad"]))
        if k not in rot or a>rot[k]["rad"]:
            rot[k] = dict(rad=a,t_s=t[i])
        if i in events:
            events[i]["rotation_differences_rad"][k] = a
    assert len(rot)==2
    groups = [events[i] for i in sorted(events)]
    for group in groups:
        cuts = group["cuts"]
        assert len(cuts)==len({c["cut"] for c in cuts})==11
        assert {c["part"] for c in cuts}=={"CSEG_31","FLANGE_SOLID","SSEG_01"}
        assert group["rotation_differences_rad"].keys()==rot.keys()
        cuts.sort(key=lambda c:c["height_m"])
    # Retain the R05 single-event summary only where a common frame actually exists.
    out = dict(case=res["case"],frame_count=len(groups),frames=groups,
               PT_envelope_MN=[min(axial),max(axial)],ring_rotation_differences=rot,
               scope="Each event contains concurrent bending increments at distinct heights using approximate section integration with intersecting tendons. Independent peaks are not combined. Fitted rotations between tied sampling rings do not measure slip or opening.")
    if len(groups)==1:
        out.update({k:groups[0][k] for k in ("frame","time_s","cuts")})
    return out


if __name__=="__main__":
    result = summarize()
    encoded = (json.dumps(result,indent=2,allow_nan=False)+"\n").encode("ascii")
    if "--check-only" not in sys.argv[1:]:
        dest = Path("transition.json")
        if dest.exists():
            assert dest.read_bytes()==encoded, "Conflicting transition.json retained"
        else:
            with dest.open("xb") as f:
                f.write(encoded)
    print(result["case"], "joint frames", [e["frame"] for e in result["frames"]])

