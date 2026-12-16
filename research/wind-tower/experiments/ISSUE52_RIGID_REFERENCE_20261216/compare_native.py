"""Compare prior native exported histories with the rigid analytical reference."""
import csv, io, json, pathlib, zipfile, hashlib
import numpy as np
out=pathlib.Path("out")
r=json.loads((out/"receipt.json").read_text())
for name,h in r["files"].items(): assert hashlib.sha256((out/name).read_bytes()).hexdigest()==h
z=zipfile.ZipFile("native.zip")
assert hashlib.sha256(pathlib.Path("native.zip").read_bytes()).hexdigest()=="5691b357577da21a6e1d2a960eaaeba2a842d4f8edb19d1dbab02f9346b6f4e2"
allstats={}
for case in ("spin","gravity"):
    raw=list(csv.DictReader(io.StringIO(z.read(case+"/history.csv").decode("utf-8-sig"))))
    data={}
    for row in raw:
        if row["step"]!="SPIN_TEST": continue
        key=row["variable"];data.setdefault(key,{}).setdefault(row["region"],[]).append((float(row["step_time_s"]),float(row["value_SI"])))
    def get(key):
        groups=data[key]
        assert len(groups)==1,(key,list(groups))
        a=np.array(next(iter(groups.values())))
        assert np.all(np.diff(a[:,0])>=0)
        return a[:,0],a[:,1]
    t,T=get("CTM1")
    tc,crm=get("CRM1"); assert np.array_equal(t,tc)
    tw,w=get("CVR1"); w=np.interp(t,tw,w)
    for key in ("ALLKE","ALLVD","ALLIE","ALLWK","ETOTAL"):
        tt,y=get(key);assert np.isfinite(y).all()
    tt,ke=get("ALLKE");td,vd=get("ALLVD");twk,wk=get("ALLWK")
    mask=t>=max(.5,t[0])+1e-8; late=t>=5
    peak=int(np.argmax(np.abs(T)))
    def stat(x,m): return {"mean":float(np.mean(x[m])),"rms":float(np.sqrt(np.mean(x[m]**2))),"peak_abs":float(np.max(np.abs(x[m])))}
    work=float(np.trapezoid(T*w,t));workcrm=float(np.trapezoid(crm*w,t))
    # Native history values are signed; compare magnitudes but do not assume connector output equals ALLWK.
    allstats[case]={"native_samples":len(t),"peak_Nm":float(T[peak]),"peak_s":float(t[peak]),"after_ramp":stat(T,mask),"after_5s":stat(T,late),"native_KE_peak_J":float(max(ke)),"native_KE_final_J":float(ke[-1]),"native_ALLVD_final_J":float(vd[-1]),"native_ALLWK_final_J":float(wk[-1]),"CTM1_times_CVR1_integral_J":work,"CRM1_times_CVR1_integral_J":workcrm,"rigid_KE_final_J":r["rigid_KE_J"],"rigid_alpha_dissipation_J":r["rigid_r05_alpha_work_J"],"native_peak_to_ideal_steady_damping":float(abs(T[peak])/r["rigid_steady_alpha_torque_Nm"]),"note":"Torque sample statistics are unweighted; native time grid need not be uniform. Integral is a diagnostic comparison, not an assumption of equivalent sign or ALLWK definition."}
    with (out/(case+"_native_vs_rigid.csv")).open("w",newline="") as f:
        o=csv.writer(f); o.writerow(["t_s","native_CTM1_Nm","native_CRM1_Nm","native_CVR1_rad_s","rigid_inertia_torque_Nm","rigid_alpha_torque_Nm","native_ALLKE_J","rigid_KE_J","native_ALLVD_J","native_ALLWK_J"])
        I=r["axial_total_kg_m2"];D=r["axial_alpha_coefficient_Nm_s"]; W=r["omega_rad_s"]
        for ti,Ti,Ci,wi in zip(t,T,crm,w):
            v=W*min(ti/.5,1);a=W/.5 if ti<.5 else 0
            o.writerow([ti,Ti,Ci,wi,I*a,D*v,np.interp(ti,tt,ke),.5*I*v*v,np.interp(ti,td,vd),np.interp(ti,twk,wk)])
(out/"native_comparison.json").write_text(json.dumps(allstats,indent=2))
print(json.dumps(allstats,indent=2))
