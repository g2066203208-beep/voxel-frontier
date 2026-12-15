"""High-wind seeded NTM/1ETM research cases; no Abaqus solve or FE load promotion."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, zipfile, sys
import numpy as np
from openfast_toolbox.io.fast_output_file import FASTOutputFile

p=argparse.ArgumentParser()
p.add_argument('--speed',type=float,required=True)
p.add_argument('--exe',type=Path,required=True)
p.add_argument('--dll',type=Path,required=True)
p.add_argument('--turb',type=Path,required=True)
p.add_argument('--wind-type',choices=['NTM','1ETM'],required=True)
p.add_argument('--seed',type=int,default=104729)
a=p.parse_args()
assert a.speed==22.0
assert a.turb.is_file()
root=Path.cwd()
source=root/'public/thesis-studio/wind-figures/blade-aero'
out=root/'turbulence-result'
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
rotor=['RtAero'+k+'h' for k in ('Fx','Fy','Fz','Mx','My','Mz')]
s=s[:m.start()]+''.join('"'+k+'"\n' for k in rotor if not re.search(r'"'+k+r'"',s))+s[m.start():m.end()]+'\n---------------------- NODE OUTPUTS --------------------------------------------\n3 BldNd_BladesOut\n99 BldNd_BlOutNd\nOutList\n"Fx"\n"Fy"\n"Mm"\n"Fn"\n"Ft"\n"Fl"\n"Fd"\n"VRel"\n"Alpha"\nEND\n'
ad.write_text(s,encoding='utf8')
# The archived ElastoDyn references ../Rotor; preserve both original relative locations.
shutil.copytree(case/'Rotor',out/'Rotor')
shutil.copytree(case/'Control',out/'Control')
config={'source':receipt,'speed_m_s':a.speed,'wind_type':a.wind_type,'seed':a.seed,'wind_model_scope':'historical IEC 1-Ed3 template; one seeded research comparison, not current-standard compliance or shutdown validation','template_sha256':sha(template),'wind_input_sha256':sha(wind),'turbsim_sha256':sha(a.turb),'edits':edits,'runtime_sha256':sha(a.exe),'controller_sha256':sha(a.dll),'controller':'ROSCO 2.6.0 replacement, original DLL byte identity unverified','tower_aero':False,'fe_mapping':'HOLD: no validated global distributed-load mapping'}
(out/'config.json').write_text(json.dumps(config,indent=2))
with (out/'turbsim.log').open('w',encoding='utf8') as f:
    proc=subprocess.run([str(a.turb.resolve()),wind.name],cwd=case,stdout=f,stderr=subprocess.STDOUT,timeout=7200)
log=(out/'turbsim.log').read_text(errors='replace')
print(log[-5000:],flush=True)
assert proc.returncode==0 and 'TurbSim terminated normally' in log
bts=case/'new_wind.bts'
assert bts.is_file() and bts.stat().st_size>1000000
config.update(bts_sha256=sha(bts),bts_bytes=bts.stat().st_size)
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
assert np.isfinite(t).all() and np.all(np.diff(t)>0) and abs(t[0]-100)<0.051 and abs(t[-1]-700)<0.051
wanted=['RotSpeed','GenPwr','BldPitch1','BldPitch2','BldPitch3']+rotor+['TwrBs'+k for k in ['Fxt','Fyt','Fzt','Mxt','Myt','Mzt']]
cols=[col(k) for k in wanted]
assert np.isfinite(df[cols].to_numpy(float)).all()
groups=['Fx','Fy','Mm','Fn','Ft','Fl','Fd','VRel','Alpha']
pat=re.compile(r'^B([123])N(\d{3})('+'|'.join(groups)+r')_\[')
nodes=[c for c in df if pat.match(c)]
assert len(nodes)==1080,len(nodes)
assert np.isfinite(df[nodes].to_numpy(float)).all()
df[[col('Time')]+cols].to_csv(out/'operating_and_aero.csv',index=False)
stats={c:{'mean':float(df[c].mean()),'std':float(df[c].std()),'min':float(df[c].min()),'max':float(df[c].max())} for c in cols}
(out/'result.json').write_text(json.dumps({'status':'TURBULENT_RESEARCH_PASS','speed_m_s':a.speed,'time_start':float(t[0]),'time_end':float(t[-1]),'samples':len(t),'outb_sha256':sha(f),'blade_node_channels':len(nodes),'stats':stats,'scope':config['wind_model_scope'],'wind_type':a.wind_type,'seed':a.seed,'bts_sha256':config['bts_sha256'],'fe_mapping':config['fe_mapping']},indent=2))
print('SCREEN_PASS',a.speed,len(t),flush=True)
