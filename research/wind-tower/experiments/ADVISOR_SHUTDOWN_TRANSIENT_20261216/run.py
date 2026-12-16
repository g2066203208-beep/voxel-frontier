"""Prescribed generator trip and collective pitch-to-feather transient; not certified emergency shutdown."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, zipfile, sys
import numpy as np
from openfast_toolbox.io.fast_output_file import FASTOutputFile

p=argparse.ArgumentParser()
p.add_argument('--speed',type=float,required=True)
p.add_argument('--exe',type=Path,required=True)
p.add_argument('--dll',type=Path,required=True)
a=p.parse_args()
assert a.speed in (11.4,22.0)
root=Path.cwd()
source=root/'public/thesis-studio/wind-figures/blade-aero'
out=root/'shutdown-result'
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
for f,k,v in [(fst,'TMax',180),(fst,'TStart',100),(fst,'DT_Out',0.05),(fst,'OutFileFmt',2),(ifw,'WindType',1),(ifw,'HWindSpeed',a.speed),(ifw,'PLexp',0),(srv,'DLL_FileName','"libdiscon.dll"')]:
    change(f,k,v)
shutil.copy2(a.dll,case/'Control/libdiscon.dll')
assert int(get(srv,'PCMode'))==5 and int(get(srv,'VSContrl'))==5
ed=case/'DTU_10MW_RWT_ElastoDyn.dat'
assert get(ed,'GenDOF').casefold()=='true'
# Original controller remains active before t=120s. The v3.5.3
# ServoDyn override starts at TPitManS, and timed generator trip at TimGenOf.
# Do not invent mechanical braking torque; preserve existing HSS brake setup.
rates=[]
for i in (1,2,3):
    rates.append(float(get(srv,f'PitManRat({i})')))
assert all(0<r<=12 for r in rates),rates
for i in (1,2,3):
    change(srv,f'TPitManS({i})',120)
    change(srv,f'BlPitchF({i})',90)
change(srv,'GenTiStp','True')
change(srv,'TimGenOf',120)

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
config={'source':receipt,'speed_m_s':a.speed,'wind_type':'uniform steady generator trip + collective feather maneuver at 120 s; research-only','pitch_rates_deg_s':rates,'HSSBrMode_original':get(srv,'HSSBrMode'),'THSSBrDp_original':get(srv,'THSSBrDp'),'source':'OpenFAST v3.5.3 ServoDyn.f90 lines 5429-5436, 5493-5501, 5812','edits':edits,'runtime_sha256':sha(a.exe),'controller_sha256':sha(a.dll),'controller':'ROSCO 2.6.0 replacement, original DLL byte identity unverified','tower_aero':False,'fe_mapping':'HOLD: no validated global distributed-load mapping'}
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
assert np.isfinite(t).all() and np.all(np.diff(t)>0) and abs(t[0]-100)<0.051 and abs(t[-1]-180)<0.051
wanted=['RotSpeed','GenPwr','GenTq','HSSBrTq','BldPitch1','BldPitch2','BldPitch3']+rotor+['TwrBs'+k for k in ['Fxt','Fyt','Fzt','Mxt','Myt','Mzt']]
cols=[col(k) for k in wanted]
assert np.isfinite(df[cols].to_numpy(float)).all()
groups=['Fx','Fy','Mm','Fn','Ft','Fl','Fd','VRel','Alpha']
pat=re.compile(r'^A?B([123])N(\d{3})('+'|'.join(groups)+r')_\[')
nodes=[c for c in df if pat.match(c)]
assert len(nodes)==1080,len(nodes)
assert np.isfinite(df[nodes].to_numpy(float)).all()
df[[col('Time')]+cols].to_csv(out/'operating_and_aero.csv',index=False)
stats={c:{'mean':float(df[c].mean()),'std':float(df[c].std()),'min':float(df[c].min()),'max':float(df[c].max())} for c in cols}
(out/'result.json').write_text(json.dumps({'status':'SCREEN_PASS','speed_m_s':a.speed,'time_start':float(t[0]),'time_end':float(t[-1]),'samples':len(t),'outb_sha256':sha(f),'blade_node_channels':len(nodes),'stats':stats,'scope':config['wind_type'],'fe_mapping':config['fe_mapping']},indent=2))

# Independently verify pre-event generation, actual feathering and torque cut.
pre=(t>=110)&(t<120);post=t>=122;end=t>=175
g=df[col('GenTq')].to_numpy(float);pw=df[col('GenPwr')].to_numpy(float);rpm=df[col('RotSpeed')].to_numpy(float)
pitch=np.stack([df[col('BldPitch'+str(i))].to_numpy(float) for i in (1,2,3)],1)
assert np.mean(pw[pre])>1000 and np.mean(np.abs(g[pre]))>10
assert np.max(np.abs(pw[post]))<.005*np.mean(np.abs(pw[pre]))
assert np.max(np.abs(g[post]))<.005*np.mean(np.abs(g[pre]))
assert np.max(abs(pitch[end]-90))<.05
for i in range(3):
    assert np.max(np.abs(np.diff(pitch[t>=120,i])/.05))<=rates[i]+.2
ref=float(np.mean(rpm[pre]));last=float(np.mean(rpm[end]))
res={'case_speed_m_s':a.speed,'event_time_s':120,'pre_power_kW':float(np.mean(pw[pre])),'post_peak_abs_power_kW':float(np.max(abs(pw[post]))),'pre_gen_torque_kNm':float(np.mean(g[pre])),'post_peak_abs_torque_kNm':float(np.max(abs(g[post]))),'pre_mean_rpm':ref,'max_rpm_after_event':float(np.max(rpm[t>=120])),'final_mean_rpm':last,'final_pitch_deg':np.mean(pitch[end],axis=0).tolist(),'pitch_rates_deg_s':rates,'peak_tower_base_My_kNm_before':float(np.max(abs(df[col('TwrBsMyt')].to_numpy(float)[pre]))),'peak_tower_base_My_kNm_after':float(np.max(abs(df[col('TwrBsMyt')].to_numpy(float)[t>=120]))),'status':'GENERATOR_TRIP_FEATHER_TRANSIENT_PASS','rotor_stopped':bool(np.max(np.abs(rpm[end]))<.1),'scope':'prescribed override + generator trip, retained native mechanical brake setting; no certification of turbine emergency shutdown'}
(out/'shutdown_receipt.json').write_text(json.dumps(res,indent=2))
print('SHUTDOWN_TRANSIENT',json.dumps(res),flush=True)

