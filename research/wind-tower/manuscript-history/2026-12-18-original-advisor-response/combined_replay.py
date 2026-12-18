"""Replay stronger-earthquake combined histories using archived BF8 modal model.
Fixed linear model, original 11.4 m/s wind inputs; K2/K4 research spectra, not
formal 7/8-degree or nonlinear Abaqus results. Run from repository root.
"""
from pathlib import Path
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import sys, json, csv, hashlib
import numpy as np
from scipy.linalg import eigh
from scipy.signal import lsim
from scipy.stats import genextreme, gumbel_r

ROOT=Path.cwd()
OUT=ROOT/"research/wind-tower/manuscript-history/2026-12-18-original-advisor-response"/"time-domain"
OUT.mkdir(parents=True,exist_ok=True)
ROM=ROOT/"research/wind-tower/simplified-study/2026-12-03"
IN=ROM/"inputs"
ARCH=ROOT/"public/thesis-studio/inp-archive/R56_SEVEN_EQ_DELIVERY/R56_ALL_CASES_DELIVERY.zip"
FIT=ROOT/"research/wind-tower/manuscript-history/2026-12-16-advisor-preparation/seismic-inp/receipt.json"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
    assert rows
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
assert sha(ARCH)=="a03d6674c3ec162123d2f1e7fe6e93d0583109658e09edd310a6f1e418d6f732"
checksums={line.split(maxsplit=1)[1].strip():line.split()[0] for line in (ROM/"SHA256SUMS.txt").read_bytes().decode("latin-1").splitlines() if line.strip()}
for file in ["inputs/study.py","inputs/simple_modes.npz","inputs/section_modes.npz","inputs/participation.txt","cases.csv"]:
    assert sha(ROM/file)==checksums[file],file
sys.argv=[str(IN/"study.py"),str(ARCH)]
s={"__file__":str(IN/"study.py")}
src=(IN/"study.py").read_text(encoding="utf-8")
exec(src[:src.index("dt=.005; orders=")],s)
assert sorted(s["wind"])==["1ETM","NTM"] and len(s["quake"])==7
z=np.load(IN/"section_modes.npz")
B=z["modal_chords"];ch=z["ends"][:,1]-z["ends"][:,0];L=np.linalg.norm(ch,axis=1)
u=ch/L[:,None];ax=np.einsum("msd,sd->ms",B,u);P=B-ax[:,:,None]*u
omega=s["omega"]
assert np.allclose(z["frequencies"]*2*np.pi,omega)
da=.00112-.00014;dp=39.75355895461417e6/36-z["base_S11"]*.00014
K=np.diag(omega**2)+(ax*(195e9*da/L))@ax.T+np.einsum("isd,jsd,s->ij",P,P,dp/L)
M=np.eye(30)+np.einsum("isd,jsd,s->ij",B,B,7850*da*L/3)
lam,V=eigh(K,M);freq=np.sqrt(lam);assert min(lam)>0
gamma=V.T@(s["gamma"]+np.einsum("isd,s->id",B,7850*da*L/2)[:,[0,2]])
shape=V.T@s["top"];strand=V.T@ax/L*195000
fit=json.loads(FIT.read_text());assert fit["solver_invoked"] is False
records=[r for r in fit["records"] if r["case"]==r["earthquake"]]
factors={"BASE":{eq:1. for eq in s["quake"]}}
for scenario in ["K2_CAP3","K4_CAP5"]:
    factors[scenario]={r["earthquake"]:r["ratio_from_original_deck"] for r in records if r["scenario"]==scenario}
    assert set(factors[scenario])==set(s["quake"])
dt=.005
def metric(y):
    return np.array([np.linalg.norm(y[:,:2],axis=1).max(),np.linalg.norm(y[:,2:4],axis=1).max(),y[:,4:].max()])
def inputs(key):
    wind=key in s["wind"]
    t0,values=(s["wind"][key] if wind else s["quake"][key])[:2]
    t=np.arange(round(t0[-1]/dt)+1)*dt
    ag=np.zeros((len(t),2)) if wind else np.stack([np.interp(t,t0,v) for v in values],axis=1)
    F=V.T@np.stack([np.interp(t,t0,v) for v in values]) if wind else -gamma@ag.T
    return t,F,ag
def solve(F,ag,xi,initial=None,independent=False):
    t=np.arange(len(ag))*dt
    y=np.column_stack((np.zeros_like(ag),ag,np.zeros((len(t),36))))
    states=[]
    for j,w in enumerate(freq):
        if independent:
            _,x,_=lsim(([[0,1],[-w*w,-2*xi*w]],[[0],[1]],np.eye(2),[[0],[0]]),U=F[j],T=t,X0=initial[j])
        else:
            x=s["state"](F[j],w,xi,dt)
        q,v=x.T
        y[:,:2]+=q[:,None]*shape[j]
        y[:,2:4]+=(F[j]-w*w*q-2*xi*w*v)[:,None]*shape[j]
        y[:,4:]+=q[:,None]*strand[j]
        states.append(x)
    return y,np.stack(states)
inp={k:inputs(k) for k in [*s["wind"],*s["quake"]]}
ref={}
with (ROM/"cases.csv").open(encoding="utf-8-sig",newline="") as f:
    for r in csv.DictReader(f):
        if r["branch"]=="BF8" and int(r["modes"])==30:
            ref[(r["wind"],r["eq"])]=np.array([float(r[k]) for k in ("U_m","A_ms2","tendon_delta_MPa")])
assert len(ref)==23
rows=[];pure=[];base_errors=[];direct=[];summary=[]
for xi in [.01,.02]:
    H={};states={}
    for key,(_,F,ag) in inp.items():
        H[key],states[key]=solve(F,ag,xi)
    if xi==.01:
        for key,y in H.items():
            k=(key,"-") if key in s["wind"] else ("-",key)
            err=np.max(abs(metric(y)-ref[k])/np.maximum(abs(ref[k]),1e-8))
            base_errors.append(float(err))
    for scenario,fac in factors.items():
        for eq,scale in fac.items():
            # Recompute from scaled forcing, rather than scaling peak tables.
            _,F,ag=inp[eq]
            ye,_=solve(F*scale,ag*scale,xi)
            err=float(np.max(abs(ye-H[eq]*scale))/max(np.max(abs(ye)),1e-8))
            assert err<1e-7
            U,A,S=metric(ye)
            pure.append(dict(scenario=scenario,damping=xi,record=eq,scale=scale,U_m=U,A_ms2=A,tendon_delta_MPa=S))
        for onset in [15,30,60]:
            tick=round(onset/dt)
            subset=[]
            for wind in sorted(s["wind"]):
                for eq in sorted(s["quake"]):
                    scale=fac[eq];e=H[eq]*scale
                    w=H[wind][tick:tick+len(e)]
                    assert len(w)==len(e)
                    y=w+e
                    a=metric(y);b=metric(w);c=metric(e)
                    um=np.linalg.norm(y[:,:2],axis=1);am=np.linalg.norm(y[:,2:4],axis=1)
                    si,sj=np.unravel_index(y[:,4:].argmax(),y[:,4:].shape)
                    row=dict(scenario=scenario,damping=xi,onset_s=onset,wind=wind,eq=eq,scale=scale,window_end_s=onset+(len(e)-1)*dt,U_m=a[0],A_ms2=a[1],tendon_delta_MPa=a[2],wind_U_m=b[0],wind_A_ms2=b[1],wind_tendon_delta_MPa=b[2],eq_U_m=c[0],eq_A_ms2=c[1],eq_tendon_delta_MPa=c[2],U_time_s=onset+int(um.argmax())*dt,A_time_s=onset+int(am.argmax())*dt,tendon_time_s=onset+si*dt,tendon_column_1based=sj+1)
                    rows.append(row);subset.append(row)
                    if scenario=="BASE" and xi==.01 and onset==30:
                        base_errors.append(float(np.max(abs(a-ref[wind,eq])/np.maximum(abs(ref[wind,eq]),1e-8))))
            for k in ["U_m","A_ms2","tendon_delta_MPa"]:
                best=max(subset,key=lambda r:r[k])
                summary.append(dict(scenario=scenario,damping=xi,onset_s=onset,metric=k,wind=best["wind"],eq=best["eq"],value=best[k]))
            if xi==.01 and onset==30 and scenario!="BASE":
                controls={(max(subset,key=lambda r:r[k])["wind"],max(subset,key=lambda r:r[k])["eq"]) for k in ["U_m","A_ms2","tendon_delta_MPa"]}
                for wind,eq in sorted(controls):
                    scale=fac[eq];_,Fe,age=inp[eq];_,Fw,_=inp[wind];n=len(age)
                    # Independent simultaneous integration starts from the actual wind-only
                    # displacement/velocity at onset, not from rest at the peak.
                    y,_=solve(Fw[:,tick:tick+n]+scale*Fe,scale*age,xi,initial=states[wind][:,tick,:],independent=True)
                    refy=H[wind][tick:tick+n]+scale*H[eq]
                    err=float(np.max(np.max(abs(y-refy),axis=0)/np.maximum(np.max(abs(refy),axis=0),1e-8)))
                    direct.append(dict(scenario=scenario,wind=wind,eq=eq,relative_max_channel_error=err))
                    assert err<1e-6,(scenario,wind,eq,err)
                    p=OUT/(scenario+"_"+wind+"_"+eq+"_history.npz")
                    np.savez_compressed(p,time_s=onset+np.arange(n)*dt,combined=y,wind=H[wind][tick:tick+n],earthquake=scale*H[eq],ground_acceleration=age*scale)
    del H,states
assert len(base_errors)==23 and max(base_errors)<1e-7,base_errors
assert len(rows)==252 and len(pure)==42 and len(summary)==54 and direct
write("combined_cases.csv",rows);write("pure_earthquake_cases.csv",pure);write("control_cases.csv",summary);write("direct_check.csv",direct)
verification=dict(model="BF8 30-mode fixed linear projected prestress update",source_archive_sha256=sha(ARCH),rom_input_sha256={p:sha(ROM/p) for p in ["inputs/study.py","inputs/simple_modes.npz","inputs/section_modes.npz","inputs/participation.txt","cases.csv"]},baseline_case_count=len(base_errors),baseline_max_relative_error=max(base_errors),candidate_input_sha256=sha(FIT),combined_case_count=len(rows),pure_case_count=len(pure),independent_direct_count=len(direct),independent_direct_max_relative_error=max(r["relative_max_channel_error"] for r in direct),first_frequency_Hz=float(freq[0]/(2*np.pi)),step_s=dt,wind_speed_m_s=11.4,solver="archived linear state-space plus SciPy lsim cross-check",abaqus_invoked=False,scope="research spectra K2/K4; no nonlinear damage, high-wind or design certification")
(OUT/"verification.json").write_text(json.dumps(verification,indent=2),encoding="utf-8")
print(json.dumps(verification,indent=2))
for r in summary:
    if r["damping"]==.01 and r["onset_s"]==30:print(r)
