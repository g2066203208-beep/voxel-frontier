"""Audit finite-element exports and legacy wind/earthquake datasets; no solving.
Run from this directory with 'blobs' from get_blobs.py or a checkout at 255a8f9.
"""
import csv,hashlib,itertools,json,math,os,re,sys
import numpy as np
from pathlib import Path
blob=Path('blobs')
repo=Path(sys.argv[1]) if len(sys.argv)>1 else Path('../../repo')
native=repo/'research/wind-tower/manuscript-history/2026-12-18-native-i9'
out=Path('data')
out.mkdir(exist_ok=True)
meta=json.loads(Path('blob_manifest.json').read_text())
def source(k):
    picks=[z for z in meta['entries'] if z['path'].endswith('/'+k)]
    assert len(picks)==1,k
    path=Path(picks[0]['path'])
    p=(blob/path) if (blob/path).is_file() else repo/path
    data=p.read_bytes()
    assert hashlib.sha256(data).hexdigest()==picks[0]['sha256'],p
    return p
for item in meta['entries']:
    p=Path(item['path'])
    p=blob/p if (blob/p).is_file() else repo/p
    assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
def rows(k):
    with source(k).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,data):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
stats=rows('openfast-36.csv')
turb=rows('turbsim-36.csv')
base=rows('T072_FORMAL_36CASE_BASE_ENVELOPE.csv')
status=rows('status.csv')
ctrl=rows('statistics.csv')
names={x['case'] for x in turb}
assert len(names)==36 and len(stats)==36*13
for a in [stats,turb,base,status,ctrl]:assert {x['case'] for x in a}==names
assert all(int(r['samples'])==24000 and float(r['dt_s'])==.025 for r in turb)
assert all(int(r['samples'])==12001 for r in status)
assert all(r['hub_six_complete']==r['global_six_complete']=='False' for r in status)
wind=[]
for sp,flow in itertools.product(sorted({r['ref_mps'] for r in turb}),['NTM','1ETM']):
    sub=sorted([r['case'] for r in turb if r['ref_mps']==sp and r['turbulence']==flow])
    assert len(sub)==6
    def get(rows,k,c=None):
        return np.array([float(next(x for x in rows if x['case']==n and (not c or x['channel']==c))[k]) for n in sub])
    thrust=get(stats,'mean','RotThrust')*.001;pk=get(stats,'max_abs','RotThrust')*.001
    moment=get(base,'Mres_max_kNm')*.001
    pitch=get(ctrl,'mean','BldPitch1');rpm=get(ctrl,'mean','RotSpeed')
    wind.append(dict(speed_mps=sp,flow=flow,N=len(sub),mean_RotThrust_MN=thrust.mean(),peak_RotThrust_mean_MN=pk.mean(),peak_RotThrust_sd_MN=pk.std(ddof=1),mean_pitch_deg=pitch.mean(),mean_rpm=rpm.mean(),peak_M_mean_MNm=moment.mean(),peak_M_sd_MNm=moment.std(ddof=1),peak_M_max_MNm=moment.max(),peak_M_max_case=sub[moment.argmax()]))
write('wind_check.csv',wind)
recovery=[]
for key in ('uniform_11p4','uniform_22','uniform_24','NTM_22','ETM_22'):
    a=json.loads(source(key+'/receipt.json').read_text())
    assert a['solver_normal'] and a['samples']==12001 and a['native_channels']==1381
    recovery.append({k:a[k] for k in ('case','source_run','artifact_id','outb_sha256','samples','first_s','last_s','native_channels','solver_normal')})
write('wind_recovery.csv',recovery)
sections=[]
for x,y,z in zip(rows('T071_31SEG_GEOMETRY_REBAR_BASELINE.csv'),rows('T072_U09p343881_ETM_S06_31SEG_SAME_TIME_ACTIONS.csv'),rows('section-demand.csv')):
    assert x['segment']==y['segment']==z['segment'] and int(y['sample_count'])==12001
    D,d=float(x['D_outer_m']),float(x['D_inner_m']);A=math.pi*(D**2-d**2)/4;Z=math.pi*(D**4-d**4)/(32*D)
    M,N=float(y['M_control_M_kNm'])*.001,float(y['M_control_N_kN'])*.001
    sigma=M/Z;nominal=sigma-N/A
    assert abs(float(z['sigma_b_MPa'])-sigma)<1e-8 and abs(float(z['sigma_nominal_tension_MPa'])-nominal)<1e-8
    sections.append(dict(segment=x['segment'],gage_m=y['gage_z_m'],h_offset_m=float(x['z_center_m'])-float(y['gage_z_m']),M_MNm=M,N_MN=N,control_s=y['M_control_time_s'],A_m2=A,Z_m3=Z,sigma_b_MPa=sigma,sigma_nominal_MPa=nominal))
assert len(sections)==31
write('section_check.csv',sections)
saved=json.loads(source('verification.json').read_text())
for k,v in saved['rom_input_sha256'].items():assert hashlib.sha256(source(k).read_bytes()).hexdigest()==v
orig=[x for x in rows('cases.csv') if x['branch']=='BF8' and int(x['modes'])==30]
st=rows('combined_cases.csv');pu=rows('pure_earthquake_cases.csv')
assert len(orig)==23 and len(st)==252 and len(pu)==42
keys=lambda r:(r['scenario'],float(r['damping']),int(r['onset_s']),r['wind'],r['eq'])
k0=['BASE','K2_CAP3','K4_CAP5'];eqs=['EQ%02d'%i for i in range(1,8)]
assert set(map(keys,st))==set(itertools.product(k0,[.01,.02],[15,30,60],['1ETM','NTM'],eqs))
assert {(x['scenario'],float(x['damping']),x['record']) for x in pu}==set(itertools.product(k0,[.01,.02],eqs))
assert len({(r['wind'],r['eq']) for r in orig})==23
lookup={(r['wind'],r['eq']):r for r in orig}
metrics=['U_m','A_ms2','tendon_delta_MPa']
def error(r,q):return max(abs(float(r[k])/float(q[k])-1) for k in metrics)
err=[]
for r in pu:
    if r['scenario']=='BASE' and float(r['damping'])==.01:err.append(error(r,lookup['-',r['record']]))
for r in st:
    if r['scenario']=='BASE' and float(r['damping'])==.01 and int(r['onset_s'])==30:err.append(error(r,lookup[r['wind'],r['eq']]))
    assert all(abs(float(r['eq_'+k])-float(next(x for x in pu if x['scenario']==r['scenario'] and x['damping']==r['damping'] and x['record']==r['eq'])[k]))<1e-7 for k in metrics)
assert max(err)<1e-9 and len(err)==21
controls=[]
for level in k0:
    sub=[r for r in st if r['scenario']==level and float(r['damping'])==.01 and int(r['onset_s'])==30]
    for k in metrics:
        a=max(sub,key=lambda x:float(x[k]))
        controls.append(dict(level=level,metric=k,control=a['wind']+'+'+a['eq'],value=a[k],paired_wind=a['wind_'+k],paired_quake=a['eq_'+k],change_percent=100*(float(a[k])/float(a['wind_'+k])-1),peak_s=a[{'U_m':'U_time_s','A_ms2':'A_time_s','tendon_delta_MPa':'tendon_time_s'}[k]]))
write('controls.csv',controls)
native_rows=[];recheck=[]
for k in ['W100','C100','W','C','H22','K03','K05']:
    p=native/'data'/(k+'.csv.gz')
    a=np.loadtxt(p,delimiter=',',skiprows=1)
    assert np.max(abs(a[:,0]-np.arange(len(a))*.005))<2e-5
    assert np.allclose(a[:,7:9],a[:,3:5]+a[:,5:7],rtol=0.,atol=3e-9)
    summary=json.loads((native/'data'/(k+'.json')).read_text())
    peaks=json.loads((native/'data'/(k+'_history.json')).read_text())
    fields=dict(tag=k,inp_sha256=summary['inp'],odb_sha256=summary['odb'],history_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),samples=len(a),last_s=round(a[-1,0],3),PT_MN=summary['sum_PT_MN'])
    for metric,i,scale in [('rp_U_m',1,1),('rp_Aabs_ms2',7,1),('base_RF_N',9,1),('base_RM_Nm',11,1)]:
        y=np.hypot(a[:,i],a[:,i+1]);j=np.argmax(y)
        assert abs(y[j]/peaks[metric][0]-1)<1e-8 and abs(a[j,0]-peaks[metric][1])<.00001
        fields[metric]=y[j];fields[metric+'_t']=round(a[j,0],3)
    native_rows.append(fields)
write('native_check.csv',native_rows)
summary=dict(source_commit=meta['commit'],legacy_blob_count=len(meta['entries']),openfast_cases=len(names),openfast_stats=len(stats),turbsim_cases=len(turb),five_recovered=len(recovery),S06_sections=len(sections),S06_max_sigma_b_segment=max(sections,key=lambda r:r['sigma_b_MPa'])['segment'],BF8_cases=len(orig),sensitivity_combined=len(st),sensitivity_pure=len(pu),overlap=len(err),unique_pure_wind_earthquake_combined=23+252+42-len(err),overlap_max_relative_metric_error=max(err),max_direct_error_saved=max(float(r['relative_max_channel_error']) for r in rows('direct_check.csv')),native_history_count=len(native_rows),native_peak_checks=len(native_rows)*4,solver_invoked=False)
(out/'audit.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
