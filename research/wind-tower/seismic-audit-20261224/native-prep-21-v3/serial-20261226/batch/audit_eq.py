"""Native NEW21 rare I8 A100 screen audit. Run in a case directory after joint_check.py."""
from pathlib import Path as P
import csv, io, json, math, re, sys, zipfile
import numpy as np
from wind_read import fsha, vm

if not __debug__:
    raise RuntimeError("Run without -O; assertions are required.")
v = P("verified")
jdir = P("joint_v1")
pkg = P("../package")


def read(p):
    return json.loads(P(p).read_text(encoding="utf-8-sig"))


def csvrows(p):
    with P(p).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def persist(filename, data):
    if "--check-only" in sys.argv[1:]:
        return
    p = P(filename)
    if p.exists():
        assert p.read_bytes() == data, "Conflicting output retained: " + filename
    else:
        with p.open("xb") as f:
            f.write(data)


def saved_indices(n, stride):
    """Integer analysis steps including the true final increment exactly once."""
    indices = np.arange(0, n, stride, dtype=int)
    if indices[-1] != n-1:
        indices = np.append(indices, n-1)
    return indices


def check_time(values, reference, label):
    # The native ODB may store time as float32. Compare against the input grid
    # with half an ODB ULP plus output rounding, never a whole time increment.
    values, reference = np.asarray(values), np.asarray(reference)
    assert values.shape == reference.shape and np.all(np.diff(values) > 0), label
    tol = np.maximum(1.e-7, 0.51 * np.spacing(reference.astype(np.float32)) + 6.e-8)
    err = abs(values-reference)
    assert np.all(err <= tol), (label, float(err.max()))
    return float(err.max())


def load(p):
    return np.loadtxt(p, skiprows=1, delimiter=",")


def peak(values, times):
    i = int(np.argmax(values))
    return dict(value=float(values[i]), time_s=float(times[i]))


def audit():
    job, s = read("job.json"), read(v/"summary.json")
    cid = job["case_id"]
    key = cid + "_" + job["model"]
    assert re.fullmatch(r"NEW21_I8R_R0[1-7]_A100", key) and P.cwd().name == key
    assert job["kind"] == "eq" and job["profile"] == "screen"
    assert (s["case_id"], s["model"], s["step"]) == (cid, "A100", job["step"])
    [manifest] = [r for r in csvrows(pkg/"input_manifest63.csv") if r["case_id"] == cid]
    [deck] = [r for r in csvrows(pkg/"screen_receipts.csv") if r["case_id"] == cid and r["model"] == "A100"]
    assert job["source_input_sha256"] == manifest["input_sha256"] == deck["source_input_sha256"] == fsha(pkg/manifest["input_file"])
    assert s["source_deck_sha256"] == job["deck_sha256"] == deck["deck_sha256"] == fsha("run.inp")
    assert not P("run.lck").exists() and P("run.odb").stat().st_size > 0
    assert "THE ANALYSIS HAS COMPLETED SUCCESSFULLY" in P("run.sta").read_text(encoding="latin1")
    assert "Abaqus JOB run COMPLETED" in P("solve_console.log").read_text(encoding="utf-8-sig")
    msg = P("run.msg").read_text(encoding="latin1")
    for text in ("ERROR MESSAGES", "WARNING MESSAGES DURING ANALYSIS"):
        assert re.search(r"(?m)^\s*0\s+" + text, msg), text

    n, dt = int(manifest["npts"]), float(manifest["dt_s"])
    end = float(manifest["end_s"])
    assert dt == .005 and n > 1 and abs((n-1)*dt-end) < 1e-8
    assert end == job["duration_s"] == float(deck["duration_s"])
    assert job["field_interval_s"] == s["expected_field_interval_s"] == 50*dt
    fi, hi = saved_indices(n, 50), saved_indices(n, 10)
    nf = len(fi)
    assert nf == int(deck["expected_max_frames"]) == job["expected_max_frames"]
    assert s["status"] == "EXTRACTED" and s["missing_RF_frames"] == s["missing_strain_frames"] == 0
    assert (s["ring_count"], s["reference_cut_count"], s["region_count"], s["field_frames"], s["RNA"]["samples"]) == (72, 143, 37, nf, n)
    assert len(s["initial"]["modal_frequencies_Hz"]) == 30
    assert abs(s["field_last_s"]-end) < 1e-5 and abs(s["RNA"]["last_s"]-end) < 1e-5

    ag, rna = load("base_motion.csv"), load(v/"RNA_reference.csv")
    assert ag.shape == (n, 3) and np.isfinite(ag).all()
    assert np.allclose(ag[:, 0], np.arange(n)*dt, rtol=0, atol=1e-8)
    raw = (pkg/manifest["input_file"]).read_text(encoding="ascii")
    for col, axis in enumerate("XZ", 1):
        data = re.search(r"(?m)^\*Amplitude, name=PE_"+axis+r", time=STEP TIME\s*\n([^*]+)", raw)
        assert data and np.array_equal(np.loadtxt(io.StringIO(data[1]), delimiter=","), ag[:, [0, col]])
    assert rna.shape == (n, 11) and np.isfinite(rna).all()
    time_err = {"RNA": check_time(rna[:, 0], ag[:, 0], "RNA")}
    # Match the interpolator used by wind_read at unrounded native ODB times.
    stamps = rna[:, 0].astype(np.float32).astype(float)
    base = np.column_stack([np.interp(stamps, ag[:, 0], ag[:, k]) for k in (1, 2)])
    assert np.allclose(base, rna[:, 5:7], rtol=0, atol=2e-5), "ground acceleration"
    assert np.allclose(rna[:, 7:9], rna[:, 3:5]+rna[:, 5:7], rtol=1e-8, atol=5e-8)
    assert np.allclose(rna[:, 9], np.hypot(rna[:, 1], rna[:, 2]), rtol=1e-8)
    assert np.allclose(rna[:, 10], np.hypot(rna[:, 7], rna[:, 8]), rtol=1e-8)
    for col, metric, unit in [(9,"U","m"), (10,"A","mps2")]:
        max_val, at = s["RNA"][metric+"_peak_"+unit], s["RNA"][metric+"_peak_s"]
        near = int(np.argmin(abs(stamps-at)))
        assert abs(stamps[near]-at)<1e-5
        assert abs(rna[:, col].max()-max_val)<1e-6 and abs(rna[near,col]-max_val)<1e-6

    pt = load(v/"PT_stress_frames.csv")
    assert pt.shape == (nf,7) and np.isfinite(pt).all()
    t = pt[:, 1]
    time_err["field"] = check_time(t, ag[fi, 0], "field")
    counts = {}
    for name, m in dict(section_resultants=143, ring_history=72, joint_ring_differences=2, base_reactions=3, region_stress_frames=36, PT_stress_frames=1).items():
        with (v/(name+".csv")).open(newline="") as fh:
            h = csv.reader(fh)
            header, count = next(h), 0
            start = {"section_resultants":4,"PT_stress_frames":2}.get(name,3)
            for i, row in enumerate(h):
                k = int(row[0])
                assert len(row)==len(header) and k==i//m and k<nf and abs(float(row[1])-t[k])<1e-6, (name,i)
                if not i%m:
                    keys = set()
                if m > 1:
                    assert row[2] not in keys
                    keys.add(row[2])
                flange = name=="region_stress_frames" and row[2]=="FLANGE_SOLID"
                if flange:
                    assert row[-1]==""
                assert all(math.isfinite(float(x)) for x in row[start:-1 if flange else None]), (name,i)
                if (i+1)%m == 0:
                    if not k:
                        reference_keys = keys
                    assert keys==reference_keys, (name,k)
                count += 1
            assert count==nf*m, (name, count, nf*m)
            counts[name] = count

    reactions = list(csvrows(v/"base_reactions.csv"))
    assert [r["support_group"] for r in reactions]==["0","1","ALL"]*nf
    columns = ("Fx_N","Fy_N","Fz_N","Mx_Nm","My_Nm","Mz_Nm")
    def forces(prefix):
        a = np.array([[float(r[prefix+"_"+x]) for x in columns] for r in reactions]).reshape(nf,3,6)
        assert np.allclose(a[:,0]+a[:,1],a[:,2],rtol=1e-10,atol=1e-6)
        return a
    b, total = forces("delta"), forces("total")
    assert np.allclose(total[:,:2]-b[:,:2], s["initial"]["gravity_reactions_N_Nm"], rtol=1e-10, atol=1e-6)
    shear = peak(np.hypot(b[:,2,0],b[:,2,2])/1e6, t)
    moment = peak(np.hypot(b[:,2,3],b[:,2,5])/1e6, t)

    joint = read(jdir/"receipt.json")
    assert joint["key"]==key and joint["deck"]==job["deck_sha256"] and len(joint["checks"])==5
    assert set(joint["files"])=={"joint.npz","profiles.csv","tendons.csv"}
    for f,h in joint["files"].items():
        assert fsha(jdir/f)==h
    checks = {(r[0],r[1]):r for r in joint["checks"]}
    assert set(checks)=={("FLANGE_R_GE_2P35","VM_max_MPa"),("FLANGE_R_LT_2P35","VM_max_MPa"),
                         ("CSEG_31","S1_max_MPa"),("CSEG_31","S3_min_MPa"),("SSEG_01","VM_max_MPa")}
    peaks = {(r["region"],r["metric"]):r for r in csvrows(v/"critical_stress_peaks.csv")}
    for k, row in checks.items():
        r = peaks[k]
        assert (int(r["frame"]),int(r["element"]),int(r["ip"])) == (row[2],row[4],row[5])
        assert abs(row[3]-t[row[2]])<1e-6 and abs(float(r["t_s"])-row[3])<1e-6 and abs(float(r["value_MPa"])-row[6])<1e-5

    with np.load(v/"extra.npz",allow_pickle=False) as x, np.load(jdir/"joint.npz",allow_pickle=False) as y:
        assert x["total_kN"].shape == (nf,36) and np.allclose(pt[:,-1], x["total_kN"].sum(1)/1000)
        assert np.allclose(x["time_s"],t,atol=1e-6,rtol=0)
        assert np.allclose(x["total_kN"],(x["base_MPa"]+x["increment_MPa"])*1.12)
        assert np.array_equal(x["total_kN"],y["PT_total_kN"])
        assert np.array_equal(x["element"],y["PT_36X15P2_element"]) and len(set(x["element"]))==36
        hist = x["history_raw_Pa"]/1e6
        th = x["stress_time_s"]
        assert hist.shape==(48,len(hi),6) and np.isfinite(hist).all()
        time_err["plate_history"] = check_time(th,ag[hi,0],"plate history")
        assert list(x["components"])==["S11","S22","S33","S12","S13","S23"]
        loc = [tuple(map(int,re.search(r"FLANGE_SOLID-1\.(\d+).*?Point (\d+)", str(name), re.I).groups())) for name in x["history_region"]]
        assert len(loc)==len(set(loc))==48
        el = {int(e):i for i,e in enumerate(y["FLANGE_SOLID_element"])}
        ii = np.array([el[e] for e,_ in loc])
        jj = np.array([ip-1 for _,ip in loc])
        assert np.all((jj>=0)&(jj<8))
        idx = np.searchsorted(hi,fi)
        assert np.array_equal(hi[idx],fi) and np.max(abs(th[idx]-t))<1e-5
        frames = y["frame"]
        assert np.array_equal(frames,sorted(set(r[2] for r in joint["checks"]))) and len(frames)==joint["frame_count"]
        assert np.allclose(t[frames],y["time_s"],atol=1e-6,rtol=0)
        grav = y["FLANGE_SOLID_gravity_S_MPa"][ii,jj]
        delta = y["FLANGE_SOLID_delta_S_MPa"][:,ii,jj]
        delta_hist = hist[:,idx[frames],:].transpose(1,0,2)
        err = float(abs(delta_hist-delta).max())
        assert np.allclose(delta_hist,delta,rtol=1e-5,atol=1e-4),err
        val = vm(grav[:,None,:]+hist)
        fine, coarse = val.max(1), val[:,idx].max(1)
        assert np.isfinite(val).all() and np.all(fine>0) and np.all(fine>=coarse)
        gap = 100*(fine-coarse)/fine
        buf = io.StringIO(newline="")
        w = csv.writer(buf)
        w.writerow(["element","ip",*["gravity_"+a+"_MPa" for a in x["components"]],"VM_005s_MPa","time_005s_s","VM_025s_MPa","time_025s_s","gap_pct"])
        for k,(e,ip) in enumerate(loc):
            w.writerow([e,ip,*grav[k].tolist(),fine[k],th[val[k].argmax()],coarse[k],t[val[k,idx].argmax()],gap[k]])
        samp = dict(history_frames=len(th),selected_IP=48,shared_frames=len(idx),max_abs_tensor_difference_MPa_at_joint_events=err,
                    total_VM_peak_MPa_at_0p05s=peak(val.max(0),th),total_VM_peak_MPa_at_0p25s=peak(val[:,idx].max(0),t),
                    selected_48_envelope_gap_pct=float(100*(fine.max()-coarse.max())/fine.max()),worst_individual_gap_pct=float(gap.max()),
                    worst_individual_element_ip=loc[int(gap.argmax())],limit="Same 48 points sampled at 0.05 s and common field instants only. No bound on other points or continuous-time peaks.")
    archive = key+"_joint.zip"
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and json.loads(z.read("receipt.json"))==joint
    info = dict(case=key,analysis="single linear modal research screen, not code approval",input_sha256=job["source_input_sha256"],
                inp_sha256=job["deck_sha256"],odb_sha256=fsha("run.odb"),odb_retained=True,solver="Abaqus 2025",time_s=end,
                field_frames=nf,counts=counts,rna=s["RNA"],sampled_base_horizontal_delta_shear_MN=shear,
                sampled_base_horizontal_delta_moment_MNm=moment,max_time_grid_error_s=time_err,
                flange_sampling=samp,critical_fields=joint["checks"],joint_file_sha256=fsha(archive),
                note="Stress = gravity tensor + modal increment once. No linear exceedance interpreted as cracking, yielding, or contact opening.")
    report = json.dumps(info,indent=2,allow_nan=False)+"\n"
    persist("plate_sampling.csv",buf.getvalue().encode("ascii"))
    persist("pilot_results.json",report.encode("ascii"))
    return info


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,allow_nan=False))

