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
    assert set(files)==set(range(len(t))),(stem,sorted(files),len(t))
    return refs[0],files
assert np.allclose(t,np.arange(len(t))*.05,atol=1e-7)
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
rec={'source':'OpenFAST v3.5.3 native VTP and OUTB','frames':len(t),'nodes_per_blade':40,'relative_peak_force_error':ef,'relative_peak_moment_error':em,'status':'NATIVE_WRENCH_PASS' if max(ef,em)<.005 else 'HOLD_WRENCH','scope':'five-second pilot only; R57 fixed blade geometry mapping not validated'}
(out/'mesh_inventory.json').write_text(json.dumps(rec,indent=2))
print('NATIVE_WRENCH',json.dumps(rec),flush=True)
assert max(ef,em)<.005,rec
