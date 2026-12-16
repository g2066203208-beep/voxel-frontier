"""Five-second native inertial blade and moving geometry pilot. No FE solve."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, zipfile, sys
import numpy as np
from openfast_toolbox.io.fast_output_file import FASTOutputFile

p=argparse.ArgumentParser()
p.add_argument('--speed',type=float,required=True)
p.add_argument('--exe',type=Path,required=True)
p.add_argument('--dll',type=Path,required=True)
a=p.parse_args()
assert a.speed==22.0
root=Path.cwd()
source=root/'public/thesis-studio/wind-figures/blade-aero'
out=root/'rna-native-pilot'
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
for f,k,v in [(fst,'TMax',5),(fst,'TStart',0),(fst,'WrVTK',2),(fst,'VTK_type',3),(fst,'VTK_fields','True'),(fst,'VTK_fps',20),(fst,'DT_Out',0.05),(fst,'OutFileFmt',2),(ifw,'WindType',1),(ifw,'HWindSpeed',a.speed),(ifw,'PLexp',0),(srv,'DLL_FileName','"libdiscon.dll"')]:
    change(f,k,v)
shutil.copy2(a.dll,case/'Control/libdiscon.dll')
assert get(ad,'TwrAero').lower()=='false','source tower-aero assumption changed'
s=ad.read_text(encoding='utf-8-sig')
m=re.search(r'(?m)^END[^\r\n]*',s)
assert m and 'BldNd_BladesOut' not in s
rotor=['RtAero'+k+c for c in ('h','i') for k in ('Fx','Fy','Fz','Mx','My','Mz')]
s=s[:m.start()]+''.join('"'+k+'"\n' for k in rotor if not re.search(r'"'+k+r'"',s))+s[m.start():m.end()]+'\n---------------------- NODE OUTPUTS --------------------------------------------\n3 BldNd_BladesOut\n99 BldNd_BlOutNd\nOutList\n"Fxi"\n"Fyi"\n"Fzi"\n"Mxi"\n"Myi"\n"Mzi"\n"Fx"\n"Fy"\n"Mm"\nEND\n'
ad.write_text(s,encoding='utf8')
# The archived ElastoDyn references ../Rotor; preserve both original relative locations.
shutil.copytree(case/'Rotor',out/'Rotor')
shutil.copytree(case/'Control',out/'Control')
config={'source':receipt,'speed_m_s':a.speed,'wind_type':'uniform steady, no shear; screening only, not NTM/ETM or verified shutdown','edits':edits,'runtime_sha256':sha(a.exe),'controller_sha256':sha(a.dll),'controller':'ROSCO 2.6.0 replacement, original DLL byte identity unverified','tower_aero':False,'fe_mapping':'HOLD: no validated global distributed-load mapping'}
(out/'config.json').write_text(json.dumps(config,indent=2))
with (out/'solver.log').open('w',encoding='utf8') as f:
    proc=subprocess.run([str(a.exe.resolve()),fst.name],cwd=case,stdout=f,stderr=subprocess.STDOUT,timeout=5400)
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
assert np.isfinite(t).all() and np.all(np.diff(t)>0) and abs(t[0])<0.051 and abs(t[-1]-5)<0.051
wanted=['RotSpeed','GenPwr','BldPitch1','BldPitch2','BldPitch3']+rotor+['TwrBs'+k for k in ['Fxt','Fyt','Fzt','Mxt','Myt','Mzt']]
cols=[col(k) for k in wanted]
assert np.isfinite(df[cols].to_numpy(float)).all()
groups=['Fxi','Fyi','Fzi','Mxi','Myi','Mzi','Fx','Fy','Mm']
pat=re.compile(r'^A?B([123])N(\d{3})('+'|'.join(groups)+r')_\[')
nodes=[c for c in df if pat.match(c)]
assert len(nodes)==1080,len(nodes)
assert np.isfinite(df[nodes].to_numpy(float)).all()
df[[col('Time')]+cols].to_csv(out/'operating_and_aero.csv',index=False)
stats={c:{'mean':float(df[c].mean()),'std':float(df[c].std()),'min':float(df[c].min()),'max':float(df[c].max())} for c in cols}
(out/'result.json').write_text(json.dumps({'status':'SCREEN_PASS','speed_m_s':a.speed,'time_start':float(t[0]),'time_end':float(t[-1]),'samples':len(t),'outb_sha256':sha(f),'blade_node_channels':len(nodes),'stats':stats,'scope':'5 s inertial output and moving VTK geometry pilot; not full operating time series','fe_mapping':config['fe_mapping']},indent=2))
print('SCREEN_PASS',a.speed,len(t),flush=True)

# Keep native VTK meshes for actual blade load point locations and hub reference.
vtks=list(case.rglob('*.vtk'))
assert vtks,'VTK output missing'
print('VTK_MESHES',len(vtks),[str(p.relative_to(case)) for p in vtks[:20]],flush=True)
import re
def points(p):
    s=p.read_text(encoding='utf8',errors='strict')
    m=re.search(r'(?im)^POINTS\s+(\d+)\s+\w+\s*$',s)
    assert m,p
    n=int(m[1])
    tail=s[m.end():].split()
    return np.array([float(x) for x in tail[:3*n]]).reshape(n,3)
# Native reference lines are retained too. Time pairing and wrench integration are a separate gate.
mesh={}
for b in range(1,4):
    fs=[p for p in vtks if re.search(r'\.AD_Blade'+str(b)+r'\.',p.name,re.I)]
    assert fs,('missing blade vtk',b,[x.name for x in vtks[:10]])
    mesh[str(b)]=[{'name':p.name,'points':len(points(p))} for p in fs]
hubs=[p for p in vtks if re.search(r'\.AD_HubMotion\.',p.name,re.I)]
assert hubs
(out/'mesh_inventory.json').write_text(json.dumps({'blade_meshes':mesh,'hub_meshes':[{'name':p.name,'points':len(points(p))} for p in hubs],'gate':'native geometry availability only'},indent=2))
print('MESH_GATE_PASS',[(b,len(fs)) for b,fs in mesh.items()],len(hubs))
