"""Independent archive/INP/history audit; no Abaqus invoked, no ODB re-open."""
import csv,json,re,math,hashlib,zipfile,io
from pathlib import Path
import numpy as np
out=Path('independent-audit');out.mkdir()
root=Path('evidence')
def sha(b):return hashlib.sha256(b).hexdigest()
def text(p):return p.read_text(encoding='utf-8-sig')
def one(r,pat):
    fs=list(r.rglob(pat));assert len(fs)==1,(pat,fs);return fs[0]
def load_archive(path,dest,expected):
    assert sha(path.read_bytes())==expected
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for p in z.namelist():assert not Path(p).is_absolute() and '..' not in Path(p).parts
        z.extractall(dest)
        print('ARCHIVE_MEMBERS',path.name,z.namelist(),flush=True)
load_archive(Path('native.zip'),root,'5691b357577da21a6e1d2a960eaaeba2a842d4f8edb19d1dbab02f9346b6f4e2')
load_archive(Path('source.zip'),Path('original'),'47649fbb1f143f22753c0d0be899d7bd8da86e6c669cef059d2e740d9f60860c')
# Independently check all indexed files in final ZIP; discover manifest by contents.
manifests=[]
for p in root.rglob('*.json'):
    j=json.loads(text(p))
    if isinstance(j,dict) and len(j)>=40 and all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) for v in j.values()):
        manifests.append((p,j))
assert len(manifests)==1,[(str(p),len(j)) for p,j in manifests]
manifest,j=manifests[0];assert len(j)==50
for n,digest in j.items():
    f=manifest.parent/n
    assert f.is_file() and sha(f.read_bytes())==digest,n
print('MANIFEST_PASS',len(j),manifest,flush=True)
def parse_hist(p):
    d={}
    for r in csv.DictReader(p.open()):
        key=(r['step'],r['region'],r['variable']);d.setdefault(key,[]).append([float(r['step_time_s']),float(r['value_SI'])])
    return {k:np.array(v) for k,v in d.items()}
def var(hist,name,step='SPIN_TEST'):
    vs=[x for k,x in hist.items() if k[0]==step and k[2]==name];assert len(vs)==1,(name,len(vs));return vs[0]
def stat(y):
    return {'count':len(y),'peak_abs':float(np.max(abs(y[:,1]))),'peak_t':float(y[np.argmax(abs(y[:,1])),0]),'final':float(y[-1,1])}
def energy(hist):
    d={k:var(hist,k) for k in ['ALLKE','ALLIE','ALLWK','ALLVD','ETOTAL']}
    maxwork=max(np.max(abs(d['ALLWK'][:,1])),1.)
    e=d['ETOTAL'][:,1]-d['ETOTAL'][0,1]
    return {'variables':{k:stat(v) for k,v in d.items()},'max_energy_drift_over_peak_work':float(np.max(abs(e))/maxwork)}
# Compare entire corrected input with independently constructed expected edit.
# Normalize newline convention only, not values or keyword order.
receipts={}
for kind,tag,srcname,expected_sha in [('spin','s','RNA_SHAFT_SPIN_ONLY.inp','5180614ba1bc6da497de4cfc56ebdfa56f6b2c29ce6adb9371de0db0c229e931'),('gravity','g','RNA_SHAFT_GRAVITY_SPIN.inp','467df9c720d2560523b3818554c249281f9d8c6250c7155203e8d27abc7419be')]:
    original=one(Path('original'),srcname);assert sha(original.read_bytes())==expected_sha
    assert sha((root/srcname).read_bytes())==expected_sha
    orig=text(original)
    f=one(root,tag+'1run.odb');assert f.stat().st_size>0
    folder=f.parent
    native=folder/'native.inp';assert native.is_file()
    changed=text(native)
    expected=orig.replace('4.4604000000000e+5','446039.')
    expected=expected.replace('*End Part','''** One kilogram of stationary nacelle mass, centered on its fully fixed RP.
*Node
9800001,-0.5,160.449387,2.68700004
9800002, 0.5,160.449387,2.68700004
*Element,type=T3D2,elset=FIXED_MASS_CARRIER
9800001,9800001,9800002
*Solid Section,elset=FIXED_MASS_CARRIER,material=FIXED_CARRIER_MAT
0.000125,
*End Part''')
    expected=expected.replace('*End Assembly','''*MPC
BEAM,RNA_FLEX_DPM-1.9800001,RNA_FLEX_DPM-1.900002
BEAM,RNA_FLEX_DPM-1.9800002,RNA_FLEX_DPM-1.900002
*End Assembly
*Material,name=FIXED_CARRIER_MAT
*Density
8000.
*Elastic
2.0e11,0.3''')
    expected=expected.replace('*End Step','*Output, history, frequency=1\n*Energy Output\nALLKE, ALLIE, ALLWK, ETOTAL, ALLVD\n*End Step')
    assert changed==expected,(kind,'unexpected input edits')
    mass=lambda s:[float(x) for x in re.findall(r'(?im)^\*mass\s*,[^\n]*\n\s*([+\-.\deE]+)',s)]
    a,b=mass(orig),mass(changed);assert len(a)==len(b)==155
    assert sum(abs(x-y)>1e-8 for x,y in zip(a,b))==1
    assert abs(math.fsum(a)-math.fsum(b)-1)<1e-8
    assert len(re.findall(r'(?im)^\*Beam General Section\b',changed))==150
    assert len(re.findall(r'(?im)^BEAM,\s*RNA_FLEX_DPM',changed))==152
    # Compute independent rigid-rotor polar inertia from actual MASS attachment locations,
    # ignoring intrinsic rotary inertia (small compared with blade mass lever arms).
    nodes={};section=None;els={};emass={};element_sets={}
    for line in orig.splitlines():
        l=line.strip()
        if not l or l.startswith('**'):continue
        if l.startswith('*'):
            section=None
            if l.lower()=='*node':section='node'
            if re.match(r'(?i)^\*element\s*,\s*type=MASS\b',l):
                section='massel';setname=re.search(r'(?i)\belset\s*=\s*([^,]+)',l)
                setname=setname[1].strip().upper() if setname else None
            if re.match(r'(?i)^\*elset\b',l):
                name=re.search(r'(?i)\belset\s*=\s*([^,]+)',l);section='elset';setname=name[1].strip().upper();element_sets[setname]=[]
            if re.match(r'(?i)^\*mass\s*,',l):
                section='mass';setname=re.search(r'(?i)\belset\s*=\s*([^,]+)',l)[1].strip().upper()
            continue
        vals=[x.strip() for x in l.split(',') if x.strip()]
        if section=='node' and len(vals)==4:nodes[int(vals[0])]=np.array(list(map(float,vals[1:])))
        if section=='massel' and len(vals)==2:
            els[int(vals[0])]=int(vals[1])
            if setname:element_sets.setdefault(setname,[]).append(int(vals[0]))
        if section=='elset':
            # generated sets not needed for single point masses
            element_sets[setname].extend(map(int,vals))
        if section=='mass':emass[setname]=float(vals[0]);section=None
    axis=np.array([0.,-math.sin(math.radians(5)),math.cos(math.radians(5))]);hub=nodes[900001];I=0.;rot_mass=0.
    for k,massval in emass.items():
        ids=element_sets[k];assert len(ids)==1,(k,ids)
        nid=els[ids[0]]
        if nid==900002:continue
        x=nodes[nid]-hub
        I+=massval*(x@x-(x@axis)**2);rot_mass+=massval
    assert abs(rot_mass-230687.2338445096)<1e-4
    # Native solver text, not summary.
    origdat=text(folder/(tag+'0dc.dat'));assert re.search(r'(?is)general dynamic step.{0,500}(?:density|densities)|(?:density|densities).{0,500}general dynamic step',origdat)
    dc=text(folder/(tag+'1dc.dat'))
    dclog=text(folder/(tag+'1dc.console.log' if kind=='spin' else tag+'1dc.log'))
    assert 'ANALYSIS DATACHECK COMPLETE' in (dc+dclog).upper()
    sta=text(folder/(tag+'1run.sta'));msg=text(folder/(tag+'1run.msg'));log=text(folder/(tag+'1run.log'))
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta.upper()
    assert 'COMPLETED' in log.upper()
    audit=json.loads(text(folder/'audit.json'));assert all(audit['checks'].values())
    hist=parse_hist(folder/'history.csv')
    rot=var(hist,'CUR1');vel=var(hist,'CVR1');tor=var(hist,'CTM1');react=var(hist,'CRM1')
    assert abs(rot[-1,0]-10)<1e-6 and abs(rot[-1,1]-9.6*math.pi/30*9.75)<1e-6
    assert abs(vel[-1,1]-9.6*math.pi/30)<1e-6
    assert np.isclose(np.max(abs(tor[:,1])),audit['max_connector_torque_abs_Nm'],rtol=1e-8)
    roots={}
    for r in csv.DictReader((folder/'root_trajectory.csv').open()):
        roots.setdefault(int(r['node']),[]).append([float(r['step_time_s']),*[float(r[k]) for k in ['x_m','y_m','z_m']],float(r['connector_rotation_rad'])])
    assert set(roots)=={100001,101001,102001,200001,201001,202001}
    rooterr=0.
    for nid,rows in roots.items():
        ar=np.array(rows);assert len(ar)==201 and abs(ar[-1,0]-10)<1e-6
        r=nodes[nid]-hub;ang=ar[:,4]
        xp=hub+np.cos(ang)[:,None]*r+np.sin(ang)[:,None]*np.cross(axis,r)+(1-np.cos(ang))[:,None]*axis*(axis@r)
        rooterr=max(rooterr,float(np.max(np.linalg.norm(xp-ar[:,1:4],axis=1))))
    assert rooterr<1e-5
    w=math.fsum(a)*9.81
    # Identify history torque peak timing and steady torque; compare inertia scale.
    result={'source_sha256':expected_sha,'native_sha256':sha(native.read_bytes()),'odb_sha256':sha(f.read_bytes()),'odb_bytes':f.stat().st_size,'exact_expected_input_diff':True,'original_mass_kg':math.fsum(a),'repaired_mass_kg':math.fsum(b)+1,'original_mass_features':155,'rigid_rotor_point_mass_inertia_kg_m2':I,'rigid_startup_torque_estimate_Nm':I*(9.6*math.pi/30)/.5,'rotor_point_mass_kg':rot_mass,'original_density_error_confirmed':True,'native_completed':True,'root_trajectory_recomputed_max_error_m':rooterr,'rotation':stat(rot),'velocity':stat(vel),'connector_torque':stat(tor),'connector_reaction_moment':stat(react),'steady_torque_abs_peak_after_2s_Nm':float(np.max(abs(tor[tor[:,0]>=2,1]))),'energy':energy(hist),'weight_N':w,'native_audit':audit}
    if kind=='gravity':
        reaction=audit['locked_gravity_nacelle_reaction_N'][1];assert abs(reaction-w)/w<1e-6
        result['gravity_reaction_N']=reaction;result['gravity_relative_error']=abs(reaction-w)/w
    # Retain native warning lines and diagnostic summary; not suppress warnings.
    result['msg_summary_lines']=[l.strip() for l in msg.splitlines() if re.search(r'(?i)cutbacks|numerical problem|analysis warnings|analysis errors|total.*increments',l)][-15:]
    receipts[kind]=result
    print('INDEPENDENT_NATIVE_AUDIT',kind,json.dumps(result),flush=True)
(out/'receipt.json').write_text(json.dumps({'archive_index_count':len(j),'results':receipts,'scope':'archive, exact input diff, raw DAT/STA/MSG and ODB-exported histories independently checked; no native ODB reader on runner; no production approval'},indent=2))
