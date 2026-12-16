"""Replay exact existing BTS with inertial nodal outputs and moving VTP coordinates. No TurbSim or Abaqus solve."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, zipfile, sys
import numpy as np
from openfast_toolbox.io.fast_output_file import FASTOutputFile

p=argparse.ArgumentParser()
p.add_argument('--speed',type=float,required=True)
p.add_argument('--exe',type=Path,required=True)
p.add_argument('--dll',type=Path,required=True)
p.add_argument('--original',type=Path,required=True)
p.add_argument('--wind-type',choices=['NTM','1ETM'],required=True)
p.add_argument('--seed',type=int,default=104729)
a=p.parse_args()
assert a.speed==22.0
assert a.original.is_dir()
root=Path.cwd()
source=root/'public/thesis-studio/wind-figures/blade-aero'
out=root/'rna-full'
out.mkdir(exist_ok=False)
case=out/'case'
case.mkdir()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
receipt=json.loads((source/'source_receipt.json').read_text())
with zipfile.ZipFile(source/'original-inputs.zip') as z:
    assert z.testzip() is None
    z.extractall(case)
for e in receipt['inputs']:
    f=case/e['name']
    assert f.is_file() and sha(f)==e['sha256'],e['name']
assert a.exe.is_file() and a.dll.is_file()
edits=[]
def get(f,k):
    s=f.read_text(encoding='utf-8-sig')
    m=re.findall(r'(?m)^[ \t]*("[^"\r\n]*"|[^ \t\r\n]+)[ \t]+'+re.escape(k)+r'(?=[ \t]|$)',s)
    assert len(m)==1,(str(f),k,m)
    return m[0]
def change(f,k,v):
    old=get(f,k)
    s=f.read_text(encoding='utf-8-sig')
    pat=r'(?m)^([ \t]*)(?:"[^"\r\n]*"|[^ \t\r\n]+)([ \t]+'+re.escape(k)+r'(?=[ \t]|$)[^\r\n]*)'
    s,n=re.subn(pat,lambda m:m[1]+str(v)+m[2],s)
    assert n==1,(str(f),k,n)
    f.write_text(s,encoding='utf8')
    edits.append(dict(file=str(f.relative_to(case)),field=k,old=old,new=str(v)))
fst=case/'DTU_10MW_RWT.fst'
ifw=case/'DTU_10MW_InflowWind.dat'
ad=case/'Rotor/DTU_10MW_RWT_AeroDyn15.dat'
srv=case/'Control/DTU_10MW_RWT_ServoDyn.dat'
for f,k,v in [(fst,'TMax',700),(fst,'TStart',100),(fst,'DT_Out',0.05),(fst,'OutFileFmt',2),(ifw,'WindType',3),(ifw,'FileName_BTS','"new_wind.bts"'),(srv,'DLL_FileName','"libdiscon.dll"')]:
    change(f,k,v)
shutil.copy2(a.dll,case/'Control/libdiscon.dll')
# Restore the existing source model topology explicitly and verify the principal files.
change(fst,'AeroFile','"Rotor/DTU_10MW_RWT_AeroDyn15.dat"')
ed=case/'DTU_10MW_RWT_ElastoDyn.dat'
for i in range(1,4): change(ed,'BldFile('+str(i)+')','"Rotor/DTU_10MW_ElastoDyn_Blades.dat"')
assert (case/'Rotor/DTU_10MW_ElastoDyn_Blades.dat').is_file()
template=root/'public/thesis-studio/wind-figures/native'/('native-full-19.20214-'+a.wind_type)/'case.inp'
wind=case/'new_wind.inp'
shutil.copy2(template,wind)
assert get(wind,'IEC_WindType').strip('"')==a.wind_type
for k,v in [('URef',a.speed),('RandSeed1',a.seed),('AnalysisTime',800),('InCDec1','"default"')]: change(wind,k,v)
shutil.copy2(wind,out/'new_wind.inp')
assert get(ad,'TwrAero').lower()=='false','source tower-aero assumption changed'
s=ad.read_text(encoding='utf-8-sig')
m=re.search(r'(?m)^END[^\r\n]*',s)
assert m and 'BldNd_BladesOut' not in s
rotor=['RtAero'+k+c for c in ('h','i') for k in ('Fx','Fy','Fz','Mx','My','Mz')]
s=s[:m.start()]+''.join('"'+k+'"\n' for k in rotor if not re.search(r'"'+k+r'"',s))+s[m.start():m.end()]+'\n---------------------- NODE OUTPUTS --------------------------------------------\n3 BldNd_BladesOut\n99 BldNd_BlOutNd\nOutList\n"Fx"\n"Fy"\n"Mm"\n"Fn"\n"Ft"\n"Fl"\n"Fd"\n"VRel"\n"Alpha"\n"Fxi"\n"Fyi"\n"Fzi"\n"Mxi"\n"Myi"\n"Mzi"\nEND\n'
ad.write_text(s,encoding='utf8')
# The archived ElastoDyn references ../Rotor; preserve both original relative locations.
shutil.copytree(case/'Rotor',out/'Rotor')
shutil.copytree(case/'Control',out/'Control')
config={'source':receipt,'speed_m_s':a.speed,'wind_type':a.wind_type,'seed':a.seed,'wind_model_scope':'historical IEC 1-Ed3 template; one seeded research comparison, not current-standard compliance or shutdown validation','template_sha256':sha(template),'wind_input_sha256':sha(wind),'edits':edits,'runtime_sha256':sha(a.exe),'controller_sha256':sha(a.dll),'controller':'ROSCO 2.6.0 replacement, original DLL byte identity unverified','tower_aero':False,'fe_mapping':'HOLD: no validated global distributed-load mapping'}
(out/'config.json').write_text(json.dumps(config,indent=2))

# Reuse the exact prior physical wind field and solver/controller, not a regenerated seed.
original_cfg_files=list(a.original.rglob('config.json'));assert len(original_cfg_files)==1
original_cfg=json.loads(original_cfg_files[0].read_text())
assert original_cfg['wind_type']==a.wind_type and original_cfg['seed']==a.seed and original_cfg['speed_m_s']==a.speed
for key in ('runtime_sha256','controller_sha256','wind_input_sha256'):
    assert config[key]==original_cfg[key],(key,config[key],original_cfg[key])
old_bts=list(a.original.rglob('*.bts'));assert len(old_bts)==1
bts=case/'new_wind.bts';shutil.copy2(old_bts[0],bts)
assert sha(bts)==original_cfg['bts_sha256']
# Validate same modified non-output input files against recovered artifacts.
orig_fst=list(a.original.rglob('DTU_10MW_RWT.fst'));assert len(orig_fst)==1
old_case=orig_fst[0].parent
for f in (fst,ifw,ed,srv):
    old=old_case/f.relative_to(case)
    assert old.exists() and sha(f)==sha(old),('non-output input identity',str(f))
old_ad=old_case/ad.relative_to(case)
assert old_ad.is_file()
# Preserve original aerodynamic configuration prior to its first OutList marker.
def physical_section(f):
    s=f.read_text(encoding='utf-8-sig')
    m=re.search(r'(?mi)^\s*["]?RtAero|^END\b',s)
    assert m
    return s[:m.start()]
# Check every original line is retained in order except additional output requests.
old_lines=old_ad.read_text(encoding='utf-8-sig').splitlines()
new_lines=ad.read_text(encoding='utf-8-sig').splitlines()
it=iter(new_lines)
assert all(any(a==b for b in it) for a in old_lines),'AeroDyn source lines changed'
for key,val in [('WrVTK',2),('VTK_type',3),('VTK_fields','False'),('VTK_fps',20)]:
    change(fst,key,val)
config.update(bts_sha256=sha(bts),bts_bytes=bts.stat().st_size,original_output_only_replay=True,original_config=original_cfg,edits=edits)
(out/'config.json').write_text(json.dumps(config,indent=2))
# VTP type 3 is required for both moving blade and hub geometry. Keep only
# the four meshes needed for the synchronized load reconstruction. Delete
# unrelated completed output meshes to avoid excessive runner disk usage.
import time
keep=re.compile(r'\.AD_(?:Blade[123]|HubMotion)(?:\.\d+|_Reference)\.vtp$',re.I)
def clean(force=False):
    for p in case.rglob('*.vtp'):
        if keep.search(p.name):continue
        try:
            if force or time.time()-p.stat().st_mtime>30:p.unlink()
        except (FileNotFoundError,PermissionError):pass
with (out/'solver.log').open('w',encoding='utf8') as log:
    proc=subprocess.Popen([str(a.exe.resolve()),fst.name],cwd=case,stdout=log,stderr=subprocess.STDOUT)
    start=time.monotonic()
    try:
        while proc.poll() is None:
            time.sleep(15)
            clean()
            if time.monotonic()-start>10800:raise TimeoutError('OpenFAST native replay exceeded limit')
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
clean(True)
log=(out/'solver.log').read_text(errors='replace')
print(log[-8000:],flush=True)
assert proc.returncode==0 and 'OpenFAST terminated normally' in log
f=case/'DTU_10MW_RWT.outb'
df=FASTOutputFile(str(f)).toDataFrame()
def col(k):
    hits=[c for c in df.columns if c==k or c.startswith(k+'_[')]
    assert len(hits)==1,(k,hits)
    return hits[0]
t=df[col('Time')].to_numpy(float)
assert len(t)==12001 and np.allclose(t,100+np.arange(12001)*.05,atol=1e-6,rtol=0)
orig_outb=list(a.original.rglob('*.outb'));assert len(orig_outb)==1
previous=FASTOutputFile(str(orig_outb[0])).toDataFrame()
assert np.allclose(previous[col('Time')],t,rtol=0,atol=1e-8)
# Any change in existing output channels beyond binary compression tolerance
# prevents accepting the replay as the same physical case.
common=[c for c in previous if c in df and c!=col('Time')]
assert len(common)==len(previous.columns)-1
err={}
for c in common:
    old=previous[c].to_numpy(float);new=df[c].to_numpy(float)
    scale=max(float(np.max(abs(old))),float(np.ptp(old)),1e-7)
    err[c]=float(np.max(abs(old-new))/scale)
max_err=max(err.values())
(out/'replay_comparison.json').write_text(json.dumps({'old_sha256':sha(orig_outb[0]),'new_sha256':sha(f),'common_channels':len(common),'max_relative_error':max_err,'largest_errors':sorted(err.items(),key=lambda x:-x[1])[:20]},indent=2))
print('REPLAY_IDENTITY',len(common),max_err,flush=True)
assert max_err<.001,('changed physical replay',max_err)
# OpenFAST v3.5.3 MeshWrVTK writes XML PolyData .vtp (not legacy .vtk).
# Source: modules/nwtc-library/src/ModMesh.f90:276-390,
# ModMesh_Mapping.f90:5032-5163 and AeroDyn_IO.f90:283-320.
import xml.etree.ElementTree as ET
vtps=list(case.rglob('*.vtp'))
assert vtps,('VTP output missing', [str(p) for p in case.rglob('*') if p.is_file()][:100])
def mesh(p):
    piece=ET.parse(p).getroot().find('./PolyData/Piece')
    assert piece is not None,p
    n=int(piece.attrib['NumberOfPoints'])
    node=piece.find('./Points/DataArray')
    assert node.attrib.get('format')=='ascii'
    xyz=np.fromstring(node.text,sep=' ').reshape(n,3)
    assert np.isfinite(xyz).all()
    conn=piece.find("./Lines/DataArray[@Name='connectivity']")
    edges=np.fromstring(conn.text,sep=' ',dtype=int).reshape(-1,2) if conn is not None else np.empty((0,2),int)
    return xyz,edges
def select(stem):
    files={}
    for p in vtps:
        m=re.search(r'\.'+stem+r'\.(\d+)\.vtp$',p.name,re.I)
        if m:
            k=int(m[1]);assert k not in files;files[k]=p
    refs=[p for p in vtps if p.name.lower().endswith('.'+stem.lower()+'_reference.vtp')]
    assert len(refs)==1,(stem,refs)
    expected=set(range(14001))
    assert set(files)==expected,(stem,len(files),sorted(expected-set(files))[:10])
    files={k-2000:v for k,v in files.items() if k>=2000}
    return refs[0],files
assert np.allclose(t,100+np.arange(len(t))*.05,atol=1e-7,rtol=0)
h_ref,h_files=select('AD_HubMotion')
F=np.zeros((len(t),3));M=np.zeros_like(F)
blade_positions=[];blade_forces=[];blade_moments=[]
for b in (1,2,3):
    ref,files=select('AD_Blade'+str(b))
    x0,edges=mesh(ref);assert x0.shape==(40,3) and len(edges)==39
    assert set(edges.ravel())==set(range(40))
    L=np.linalg.norm(x0[edges[:,1]]-x0[edges[:,0]],axis=1)
    assert np.all(L>0)
    xyz=np.stack([mesh(files[i])[0] for i in range(len(t))])
    forces=np.stack([np.stack([df[col(f'AB{b}N{n:03d}F{k}i')].to_numpy(float) for k in 'xyz'],1) for n in range(1,41)],1)
    moments=np.stack([np.stack([df[col(f'AB{b}N{n:03d}M{k}i')].to_numpy(float) for k in 'xyz'],1) for n in range(1,41)],1)
    # Native OUTB units must be line force and line moment.
    for k in 'xyz':
        assert col(f'AB{b}N001F{k}i').endswith('_[N/m]')
        assert col(f'AB{b}N001M{k}i').endswith('_[N-m/m]')
    hub=np.stack([mesh(h_files[i])[0][0] for i in range(len(t))])
    relative=xyz-hub[:,None,:]
    nodalF=np.zeros_like(forces);nodalM=np.zeros_like(moments)
    for (i,j),l in zip(edges,L):
        fi,fj=forces[:,i],forces[:,j];mi,mj=moments[:,i],moments[:,j]
        nodalF[:,i]+=l/6*(2*fi+fj);nodalF[:,j]+=l/6*(fi+2*fj)
        correction=l/12*np.cross(relative[:,j]-relative[:,i],fi+fj)
        nodalM[:,i]+=l/6*(2*mi+mj)+correction
        nodalM[:,j]+=l/6*(mi+2*mj)-correction
    F+=nodalF.sum(1);M+=(nodalM+np.cross(relative,nodalF)).sum(1)
    blade_positions.append(xyz);blade_forces.append(nodalF);blade_moments.append(nodalM)
refF=np.stack([df[col('RtAeroF'+k+'i')].to_numpy(float) for k in 'xyz'],1)
refM=np.stack([df[col('RtAeroM'+k+'i')].to_numpy(float) for k in 'xyz'],1)
ef=float(np.max(np.linalg.norm(F-refF,axis=1))/max(np.max(np.linalg.norm(refF,axis=1)),1))
em=float(np.max(np.linalg.norm(M-refM,axis=1))/max(np.max(np.linalg.norm(refM,axis=1)),1))
np.savez_compressed(out/'moving_blade_point_loads.npz',time_s=t,position_m=np.stack(blade_positions,1),force_N=np.stack(blade_forces,1),moment_Nm=np.stack(blade_moments,1),hub_m=hub)
np.savetxt(out/'wrench_closure.csv',np.column_stack([t,F,refF,M,refM]),delimiter=',',header='time,Fx,Fy,Fz,refFx,refFy,refFz,Mx,My,Mz,refMx,refMy,refMz',comments='')
rec={'source':'OpenFAST v3.5.3 native VTP and OUTB','original_bts_sha256':sha(bts),'replay_max_relative_error':max_err,'source_artifact':16880676252 if a.wind_type=='NTM' else 16883310285,'frames':len(t),'nodes_per_blade':40,'relative_peak_force_error':ef,'relative_peak_moment_error':em,'status':'NATIVE_WRENCH_PASS' if max(ef,em)<.005 else 'HOLD_WRENCH','scope':'full 600 s retained native moving-geometry time series; R57 fixed blade mapping not validated'}
(out/'mesh_inventory.json').write_text(json.dumps(rec,indent=2))
print('NATIVE_WRENCH',json.dumps(rec),flush=True)
assert max(ef,em)<.005,rec

# Preserve byte-level receipts for every required native VTP; package sampled
# meshes and compact arrays, not hundreds of thousands of unrelated files.
import csv
with (out/'native_mesh_hashes.csv').open('w',newline='') as fcsv:
    w=csv.writer(fcsv);w.writerow(['path','sha256'])
    for p in sorted(vtps):w.writerow([str(p.relative_to(case)),sha(p)])
samples=out/'mesh_samples';samples.mkdir()
for p in vtps:
    m=re.search(r'\.(\d+)\.vtp$',p.name)
    if '_Reference.vtp' in p.name or (m and int(m[1]) in (2000,2001,8000,14000)):
        shutil.copy2(p,samples/p.name)
