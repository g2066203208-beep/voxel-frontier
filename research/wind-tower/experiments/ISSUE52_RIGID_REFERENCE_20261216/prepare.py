"""Static preparation only; no Abaqus invocation. Uses hash-locked Issue52 native input."""
import csv, hashlib, io, json, math, pathlib, re, zipfile
import numpy as np
ROOT=pathlib.Path("out"); ROOT.mkdir(exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
z=zipfile.ZipFile("native.zip")
assert z.testzip() is None
assert sha(pathlib.Path("native.zip").read_bytes())=="5691b357577da21a6e1d2a960eaaeba2a842d4f8edb19d1dbab02f9346b6f4e2"
raw=z.read("spin/native.inp")
assert sha(raw)=="786fae89c1844661f6b0ea875b622b112accdd8819271f5c752561cbdbee8fe1"
src=raw.decode("utf-8").replace("\r\n","\n")
def blocks(s):
    out=[]
    for line in s.splitlines():
        if line.startswith("**"): continue
        if line.startswith("*"): out.append([line,[]])
        elif line.strip() and out: out[-1][1].append(line)
    return out
def kw(h): return h.split(",")[0].strip().lower()
def attr(h,k):
    m=re.search(r"(?:^|,)\s*"+k+r"\s*=\s*([^,]+)",h,re.I)
    return m.group(1).strip() if m else None
def vals(l): return [float(x.strip()) for x in l.split(",") if x.strip()]
b=blocks(src); nodes={}; elements={}; masses={}; inertias={}; orientations={}; records=[]
for h,ls in b:
    k=kw(h)
    if k=="*node":
        for l in ls:
            a=vals(l); nodes[int(a[0])]=np.array(a[1:4])
    if k=="*element" and attr(h,"type").upper() in ("MASS","ROTARYI"):
        assert len(ls)==1
        a=vals(ls[0]); elements[attr(h,"elset").lower()]=(int(a[1]),h,ls)
    if k=="*orientation":
        a=vals(ls[0]); v=np.array(a[:3]); v/=np.linalg.norm(v); w=np.array(a[3:6]); w-=v*(v@w); w/=np.linalg.norm(w); Q=np.column_stack([v,w,np.cross(v,w)])
        if len(ls)>1: assert vals(ls[1])[-1]==0
        orientations[attr(h,"name").lower()]=Q
for h,ls in b:
    k=kw(h)
    if k not in ("*mass","*rotary inertia"): continue
    n,eh,el=elements[attr(h,"elset").lower()]
    alpha=float(attr(h,"alpha") or 0); a=vals(ls[0])
    if k=="*mass": masses[n]=(a[0],alpha)
    else:
        assert len(a)==6
        i,j,l,p,q,r=a
        J=np.array([[i,p,q],[p,j,r],[q,r,l]])
        Q=orientations[attr(h,"orientation").lower()] if attr(h,"orientation") else np.eye(3)
        inertias[n]=(Q@J@Q.T,alpha)
    records.append((n,eh,el,h,ls))
assert len(masses)==len(inertias)==155 and set(masses)==set(inertias)
axis=orientations["shaft_local"][:,0]; hub=nodes[900001]; nac=900002
rot=sorted(set(masses)-{nac})
assert len(rot)==154
M=sum(masses[n][0] for n in rot)
com=sum(masses[n][0]*nodes[n] for n in rot)/M
def shift(m,r): return m*((r@r)*np.eye(3)-np.outer(r,r))
Jp=sum(shift(masses[n][0],nodes[n]-hub) for n in rot)
Ji=sum(inertias[n][0] for n in rot); J=Jp+Ji; Jc=J-shift(M,com-hub)
Ip=float(axis@Jp@axis); Ii=float(axis@Ji@axis); I=float(axis@J@axis)
A=sum(masses[n][1]*shift(masses[n][0],nodes[n]-hub)+inertias[n][1]*inertias[n][0] for n in rot)
D=float(axis@A@axis); w=9.6*2*math.pi/60
eigen={str(n):np.linalg.eigvalsh(inertias[n][0]).tolist() for n in rot}
bad=[n for n in rot if min(eigen[str(n)]) < -1e-8 or max(eigen[str(n)]) > sum(eigen[str(n)])-max(eigen[str(n)])+1e-7]
assert abs(M-230687.2338445096)<1e-5
assert abs(Ip-155887366.27475291)<1e-3
assert np.linalg.eigvalsh(Jc).min()>0
assert abs(sum(m[0] for m in masses.values())+1-676727.2338445096)<1e-5
assert len([h for h,l in b if kw(h)=="*beam general section"])==150
# Rigid reference preserves exact distributed mass/rotary-inertia records.
# Removes flexible beams and their MPCs; all rotating mass nodes tied to hub.
# Fixed stator and 1kg density carrier retained exactly in coordinates and properties.
def fmt(v): return ", ".join(format(float(x),".16g") for x in v)
def emit(lines): return "\n".join(lines)+"\n"
def make_rigid(damped):
    keep=sorted(set(masses)|{9800001,9800002})
    lines=["*Heading","** DIAGNOSTIC RIGID ROTOR ONLY; NOT PRODUCTION","*Part, name=RNA_FLEX_DPM","*Node"]
    lines += [f"{n}, {fmt(nodes[n])}" for n in keep]
    for h,ls in b:
        if kw(h)=="*orientation" and attr(h,"name").lower()!="shaft_local": lines += [h]+ls
    for n,eh,el,h,ls in records:
        if not damped: h=re.sub(r",\s*alpha\s*=\s*[^,]+","",h,flags=re.I)
        lines += [eh]+el+[h]+ls
    # exact carrier from validated repaired input
    for h,ls in b:
        if kw(h)=="*element" and attr(h,"type").upper()=="T3D2": lines += [h]+ls
        elif kw(h)=="*solid section" and attr(h,"material").upper()=="FIXED_CARRIER_MAT": lines += [h]+ls
    lines += ["*End Part","*Assembly, name=ASSEMBLY","*Instance, name=RNA_FLEX_DPM-1, part=RNA_FLEX_DPM","*End Instance",
              "*Node",f"9900001, {fmt(hub)}","*Nset, nset=HUB_RP","RNA_FLEX_DPM-1.900001,","*Nset, nset=NACELLE_RP","RNA_FLEX_DPM-1.900002,","*Nset, nset=ROTOR_TIES"]
    ties=[n for n in rot if n!=900001]
    for i in range(0,len(ties),8): lines.append(", ".join("RNA_FLEX_DPM-1."+str(n) for n in ties[i:i+8]))
    lines += ["*Nset, nset=STATOR_TIES","9900001, RNA_FLEX_DPM-1.9800001, RNA_FLEX_DPM-1.9800002",
              "*Rigid Body, ref node=HUB_RP, tie nset=ROTOR_TIES","*Rigid Body, ref node=NACELLE_RP, tie nset=STATOR_TIES",
              "*Element, type=CONN3D2, elset=SHAFT_HINGE","9900001, 9900001, RNA_FLEX_DPM-1.900001",
              "*Orientation, name=SHAFT_LOCAL",fmt(list(axis)+[1,0,0]),"*Connector Section, elset=SHAFT_HINGE","HINGE","SHAFT_LOCAL, SHAFT_LOCAL",
              "*End Assembly","*Material, name=FIXED_CARRIER_MAT","*Density","8000.","*Elastic","2.0e11, 0.3",
              "*Boundary","NACELLE_RP, 1, 6, 0.","*Amplitude, name=SPIN_RAMP, time=STEP TIME","0., 0., 0.5, 1., 10., 1.",
              "*Step, name=SPIN_TEST, nlgeom=YES, inc=20000","*Dynamic","0.005, 10., 1.e-8, 0.005",
              "*Connector Motion, type=VELOCITY, amplitude=SPIN_RAMP",f"SHAFT_HINGE, 4, {w:.15g}",
              "*Output, field, number interval=200","*Node Output","U, UR, V, A, RF, RM","*Element Output, elset=SHAFT_HINGE","CU, CTF",
              "*Output, history, frequency=1","*Element Output, elset=SHAFT_HINGE","CUR1, CVR1, CTM1, CRM1","*Energy Output","ALLKE, ALLIE, ALLWK, ETOTAL, ALLVD","*End Step"]
    return emit(lines)
decks={}
for damped in (False,True):
    name="RIGID_"+("ALPHA" if damped else "ZERO")+".inp"; s=make_rigid(damped)
    assert len(re.findall(r"^\*Mass,",s,re.M|re.I))==155
    assert len(re.findall(r"^\*Rotary Inertia,",s,re.M|re.I))==155
    assert s.count("*Rigid Body")==2 and "*Beam General Section" not in s
    decks[name]=s
# Exact modifications to validated flexible source (one variable per sensitivity).
for name,changes in {
    "FLEX_R05_DT005.inp":[("0.005, 10., 1.e-8, 0.01","0.005, 10., 1.e-8, 0.005")],
    "FLEX_R5_DT01.inp":[("0., 0., 0.5, 1., 10., 1.","0., 0., 5., 1., 10., 1.")],
    "FLEX_R5_DT005.inp":[("0., 0., 0.5, 1., 10., 1.","0., 0., 5., 1., 10., 1."),("0.005, 10., 1.e-8, 0.01","0.005, 10., 1.e-8, 0.005")]
}.items():
    s=src
    for a,c in changes: assert s.count(a)==1; s=s.replace(a,c,1)
    # Only request beam output on actual beam elsets, no other element types.
    els=[attr(h,"elset") for h,ls in b if kw(h)=="*beam general section"]
    assert len(els)==150
    # Individual actual beam section sets, inside part; create union before End Part.
    pos=s.index("*End Part")
    union="*Elset, elset=DIAG_ALL_BEAMS\n"+"\n".join(", ".join(els[i:i+8]) for i in range(0,len(els),8))+"\n"
    s=s[:pos]+union+s[pos:]
    needle="*Element Output, elset=SHAFT_HINGE\nCU, CTF"
    assert s.count(needle)==1
    s=s.replace(needle,needle+"\n*Element Output, elset=RNA_FLEX_DPM-1.DIAG_ALL_BEAMS\nSF, SM",1)
    decks[name]=s
for n,s in decks.items(): (ROOT/n).write_text(s,encoding="utf-8")
# Theoretical curves for prescribed spin; avoid ambiguity at acceleration discontinuity.
with (ROOT/"rigid_theory.csv").open("w",newline="") as f:
    o=csv.writer(f); o.writerow(["ramp_s","t_s","omega_rad_s","angle_rad","inertia_torque_Nm","alpha_torque_Nm","kinetic_J","alpha_work_J"])
    for ramp in (.5,5.):
        for t in np.linspace(0,10,2001):
            v=w*min(t/ramp,1); a=w/ramp if t<ramp else 0
            angle=w*t*t/(2*ramp) if t<ramp else w*(t-ramp/2)
            wd=D*w*w*(t**3/(3*ramp**2) if t<ramp else t-2*ramp/3)
            o.writerow([ramp,t,v,angle,I*a,D*v,.5*I*v*v,wd])
# Recover actual CTM1 time history, not the 201-frame reduced output.
def readhist(path):
    rows=list(csv.DictReader(io.StringIO(z.read(path).decode("utf-8-sig"))))
    return rows
hist=readhist("spin/history.csv")
# emit actual schema for reproducible follow-up, and find time/value via original headers
print("HISTORY_SCHEMA",list(hist[0]),"FIRST",hist[0])
receipt={"status":"STATIC_CANDIDATE_NOT_ABAQUS_VALIDATED","native_sha256":sha(raw),"rotor_mass_kg":M,"hub_xyz_m":hub.tolist(),"rotor_com_xyz_m":com.tolist(),"axis":axis.tolist(),"J_offset_hub":Jp.tolist(),"J_intrinsic_hub":Ji.tolist(),"J_total_hub":J.tolist(),"J_com":Jc.tolist(),"J_com_eigen":np.linalg.eigvalsh(Jc).tolist(),"axial_offset_kg_m2":Ip,"axial_intrinsic_kg_m2":Ii,"axial_total_kg_m2":I,"axial_alpha_coefficient_Nm_s":D,"omega_rad_s":w,"rigid_KE_J":.5*I*w*w,"rigid_r05_torque_Nm":I*w/.5,"rigid_r5_torque_Nm":I*w/5,"rigid_steady_alpha_torque_Nm":D*w,"rigid_r05_alpha_work_J":D*w*w*(10-1/3),"individual_tensor_triangle_or_negative_flags":bad,"individual_tensor_eigenvalues":eigen,"files":{p.name:sha(p.read_bytes()) for p in ROOT.iterdir()},"limitations":["Massless beam stiffness removed only in rigid diagnostic; all native point mass/rotary inertia records retained including fixed stator and density carrier.","Alpha torque is ideal rigid prescribed-motion estimate; no aerodynamic torque, no gravity; exact connector sign and native output validity require Abaqus.","Do not infer actual drivetrain torque or approve full tower from these decks.","Flexible variants preserve source damping; only ramp, time increment and diagnostic beam output changed."]}
(ROOT/"receipt.json").write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:v for k,v in receipt.items() if k not in ("individual_tensor_eigenvalues","files")},indent=2))
