"""Analyze actual returned ODB CSVs only. No Abaqus imports or solver calls."""
from pathlib import Path
import csv, hashlib, json, zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EXPECTED='c38d9e9f6623b60a9d137e5b6a1d2a6b8692b92132da31a0366a94b9a811a1d8'
ROOT=Path('returned-native');OUT=Path('research/wind-tower/manuscript-history/2026-12-17-flange-return');OUT.mkdir(parents=True,exist_ok=True)
FIG=Path('public/thesis-studio/thesis-figures/flange-return-20261217');FIG.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(Path('native-return.zip'))==EXPECTED
with zipfile.ZipFile('native-return.zip') as z:
    assert z.testzip() is None
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
    z.extractall(ROOT)
verified=[]
for p in ROOT.rglob('receipt.json'):
    for n,meta in json.loads(p.read_text()).get('files',{}).items():
        f=p.parent/n;expected=meta['sha256'] if isinstance(meta,dict) else meta
        assert f.is_file() and sha(f)==expected,(p,n)
        verified.append({'file':str(f.relative_to(ROOT)),'sha256':sha(f),'bytes':f.stat().st_size})
plan=json.loads((ROOT/'section_plan.json').read_text());assert len(plan['paths'])==16
G=['S11','S22','S33','S12','S13','S23'];L=['rr','tt','yy','rt','ry','ty']
def tensor(v):
    v=np.asarray(v,float);a=np.zeros(v.shape[:-1]+(3,3));a[...,0,0]=v[...,0];a[...,1,1]=v[...,1];a[...,2,2]=v[...,2]
    for k,(i,j) in enumerate([(0,1),(0,2),(1,2)],3):a[...,i,j]=a[...,j,i]=v[...,k]
    return a
def components(t):return np.stack([t[...,0,0],t[...,1,1],t[...,2,2],t[...,0,1],t[...,0,2],t[...,1,2]],-1)
def vm(v):
    v=np.asarray(v,float)
    return np.sqrt(.5*((v[...,0]-v[...,1])**2+(v[...,1]-v[...,2])**2+(v[...,2]-v[...,0])**2)+3*np.sum(v[...,3:]**2,-1))
case_data={};summaries=[];sections=[];profiles=[];state=[];control=[];max_errors=[]
meshfile=Path('research/wind-tower/manuscript-history/2026-12-17-flange-total-stress/flange_mesh_identity.json')
mesh=json.loads(meshfile.read_text());nodes={int(k):np.array(v)+mesh['translation'] for k,v in mesh['nodes']};elements=dict(mesh['elements'])
nat=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
ipnat=np.array([[x,y,z] for z in [-1,1] for y in [-1,1] for x in [-1,1]])/np.sqrt(3)
for case,full in [('NTM_PILOT','NTM_PILOT_TOTAL'),('EQ04','EQ04_PERTURBATION'),('WIND600_EQ04','WIND600_EQ04_PERTURBATION')]:
    f=ROOT/full;rec=json.loads((f/'receipt.json').read_text());sr=json.loads((ROOT/(case+'_SECTION_PATHS')/'receipt.json').read_text())
    assert rec['source_odb_sha256']==sr['source_odb_sha256']
    assert sr['required_material_point_keys']==96 and sr['section_plan_sha256']==sha(ROOT/'section_plan.json')
    ext=pd.read_csv(f/'frame_extrema.csv');hist=pd.read_csv(ROOT/(case+'_SECTION_PATHS')/'section_path_stresses.csv');old=pd.read_csv(ROOT/(case+'_SECTION_POST')/'section_components.csv')
    point=pd.read_csv(f/'selected_point_history.csv');assert len(hist)==96*len(ext) and len(old)==16*len(ext)
    assert hist.stress_basis.eq('global').all()
    alltimes=np.sort(hist.step_time_s.unique());assert np.allclose(alltimes,ext.time_s.values,rtol=0,atol=1e-8)
    B=hist[['base_'+g+'_MPa' for g in G]].to_numpy();S=hist[['stored_'+g+'_MPa' for g in G]].to_numpy();T=hist[['total_'+g+'_MPa' for g in G]].to_numpy()
    assert np.isfinite(T).all() and np.max(np.abs(B+S-T))<1e-8
    key=['frame_index','element','integration_point','section_point'];paired=point.merge(hist,on=key,suffixes=('_a','_b'),validate='one_to_one')
    assert len(paired)==len(point)
    for kind in ['base','stored','total']:
        for g in G:assert np.max(np.abs(paired[f'{kind}_{g}_MPa_a']-paired[f'{kind}_{g}_MPa_b']))<1e-8
    q=vm(point[['total_'+g+'_MPa' for g in G]].values);assert np.max(np.abs(q-point.total_mises_MPa))<1e-8
    maximum=ext.loc[ext.total_max_mises_MPa.idxmax()]
    assert abs(maximum.total_max_mises_MPa-rec['cases'][0]['peak']['total_max_mises_MPa'])<1e-9
    eid,ip=int(maximum.total_max_element),int(maximum.total_max_ip)
    xyz=((1+nat*ipnat[ip-1]).prod(axis=1)/8)@np.array([nodes[n] for n in elements[eid]])
    position={'case':case,'element':eid,'ip':ip,'X_m':xyz[0],'Y_m':xyz[1],'Z_m':xyz[2],'reference_radius_m':np.hypot(xyz[0],xyz[2]),'distance_to_top_mm':(112.100000001-xyz[1])*1000,'coordinate_source':'archived original mesh label correspondence'}
    control.append(position)
    paths=hist.set_index(['frame_index','element','integration_point','section_point']).sort_index()
    oldidx=old.set_index(['frame_index','path']);errors=[];localsections=[]
    for path in plan['paths']:
        rows=[]
        for p in path['points']:
            a=paths.xs((p['element'],p['integration_point'],p['section_point']),level=['element','integration_point','section_point']).sort_index()
            rows.append(a[['total_'+g+'_MPa' for g in G]].to_numpy())
        values=np.stack(rows,1);Q=np.array(path['basis_rows_r_t_y']);local=components(np.einsum('ij,tnjk,lk->tnil',Q,tensor(values),Q))
        y=np.array([p['position_m'][1] for p in path['points']]);w=np.array([p['weight_m'] for p in path['points']]);th=path['thickness_m'];z=y-(path['y_bottom_m']+path['y_top_m'])/2
        m=np.einsum('n,tnk->tk',w,local)/th;b=6*np.einsum('n,n,tnk->tk',w,z,local)/th**2
        residual=local-m[:,None,:]-2*z[None,:,None]/th*b[:,None,:]
        for i,frame in enumerate(np.sort(hist.frame_index.unique())):
            original=oldidx.loc[(frame,path['id'])]
            expect=np.r_[m[i],b[i],np.max(abs(residual[i]),axis=0)]
            keys=[f'{v}_{c}_MPa' for v in ['membrane','bending_top','sampled_residual_abs_peak'] for c in L]
            errors.append(float(np.max(abs(expect-original[keys].to_numpy(float)))))
            for name,calc in [('membrane_mises_MPa',vm(m[i])),('linear_top_mises_MPa',vm(m[i]+b[i])),('linear_bottom_mises_MPa',vm(m[i]-b[i]))]:assert abs(calc-original[name])<1e-8
        j=int(np.argmax(np.maximum(vm(m+b),vm(m-b))))
        localsections.append({'case':case,'path':path['id'],'time_s':alltimes[j],'membrane_mises_MPa':float(vm(m[j])),'linear_top_mises_MPa':float(vm(m[j]+b[j])),'linear_bottom_mises_MPa':float(vm(m[j]-b[j])),'sampled_point_max_mises_MPa_at_same_time':float(vm(local[j]).max()),**{f'membrane_{c}_MPa':m[j,k] for k,c in enumerate(L)},**{f'bending_top_{c}_MPa':b[j,k] for k,c in enumerate(L)}})
        if case=='WIND600_EQ04' and path['id']=='C6756_L2':
            j=int(np.where(alltimes==57)[0][0])
            for i,p in enumerate(path['points']):profiles.append({'case':case,'path':path['id'],'time_s':57,'element':p['element'],'ip':p['integration_point'],'depth_from_top_mm':(path['y_top_m']-y[i])*1000,**{c+'_MPa':local[j,i,k] for k,c in enumerate(L)}})
    assert max(errors)<1e-8
    max_errors.append({'case':case,'section_rows_recomputed':len(old),'max_component_abs_difference_MPa':max(errors)})
    largest=max(localsections,key=lambda r:max(r['linear_top_mises_MPa'],r['linear_bottom_mises_MPa']))
    sections.extend(localsections)
    if case=='NTM_PILOT':
        pe=pd.read_csv(f/'existing_peeq.csv');first=pe[pe.time_s==pe.time_s.min()].set_index(['element','integration_point']);last=pe[pe.time_s==pe.time_s.max()].set_index(['element','integration_point'])
        for e in sorted(last.index.get_level_values(0).unique()):
            d=last.loc[e].stored_PEEQ-first.loc[e].stored_PEEQ;ip=int(d.idxmax());state.append({'element':e,'ip':ip,'initial_time_s':float(pe.time_s.min()),'final_time_s':float(pe.time_s.max()),'initial_PEEQ':float(first.loc[(e,ip),'stored_PEEQ']),'final_PEEQ':float(last.loc[(e,ip),'stored_PEEQ']),'increase_PEEQ':float(d[ip])})
        pe.to_csv(OUT/'pilot_existing_peeq.csv',index=False)
    ext.to_csv(OUT/(case+'_frame_extrema.csv'),index=False)
    summaries.append({'case':case,'procedure':rec['cases'][0]['procedure'],'mode':rec['mode'],'source_odb_sha256':rec['source_odb_sha256'],'total_frames':sr['frames_total'],'stress_frames':sr['frames_with_S'],'duration_s':float(ext.time_s.iloc[-1]),'peak_mises_MPa':float(maximum.total_max_mises_MPa),'peak_time_s':float(maximum.time_s),'peak_element':eid,'peak_ip':ip,'section_endpoint_peak':largest,'scope':'stored total stress' if case=='NTM_PILOT' else 'Gravity tensor plus modal perturbation'})
for name,data in [('case_summary',summaries),('control_positions',control),('section_peaks',sections),('combination_path57',profiles),('pilot_plastic_increment',state)]:
    (OUT/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    if name!='case_summary':pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False)
# Data plots: numerical postprocessing of real exported values, not recreated Abaqus contours.
pdprof=pd.DataFrame(profiles).sort_values('depth_from_top_mm');fig,ax=plt.subplots(figsize=(6.5,4.4))
for c,label in [('rr','Radial normal'),('tt','Circumferential normal'),('yy','Vertical normal'),('ry','Radial-vertical shear')]:ax.plot(pdprof[c+'_MPa'],pdprof.depth_from_top_mm,'o-',label=label,markersize=4)
ax.set(xlabel='Stress component (MPa)',ylabel='Depth from flange top (mm)',title='Combined action: C6756_L2, t = 57 s',ylim=(100,0));ax.legend(fontsize=8);ax.grid(alpha=.25);fig.tight_layout();fig.savefig(FIG/'combined-thickness-components.svg');fig.savefig(FIG/'combined-thickness-components.png',dpi=200);plt.close(fig)
pe=pd.read_csv(OUT/'pilot_existing_peeq.csv');fig,ax=plt.subplots(figsize=(6.5,4.4))
for r in state:
 a=pe[(pe.element==r['element'])&(pe.integration_point==r['ip'])].sort_values('time_s');ax.plot(a.time_s,a.stored_PEEQ,'o-',markersize=3,label=f"Element {r['element']}, IP {r['ip']}")
ax.set(xlabel='Pilot step time (s)',ylabel='Stored equivalent plastic strain',title='20 s nonlinear wind pilot: sampled material points');ax.legend(fontsize=8);ax.grid(alpha=.25);fig.tight_layout();fig.savefig(FIG/'pilot-peeq-history.svg');fig.savefig(FIG/'pilot-peeq-history.png',dpi=200);plt.close(fig)
receipt={'source_asset_id':894346728,'archive_sha256':EXPECTED,'archive_bytes':Path('native-return.zip').stat().st_size,'verified_receipt_files':verified,'independent_recalculation':max_errors,'cases':summaries,'control_positions':control,'pilot_selected_plastic_increments':state,'mesh_identity_sha256':sha(meshfile),'solver_invoked':False,'new_odb_opened':False,'historical_342p205':'Not reproduced from these three ODB exports; retained only as historical reported value','complete_method':'component-wise tensor reconstruction and thickness integrals independently recalculated from native exported CSVs; full-flange extrema checked as returned per-frame records, not rescanned ODB','files':{p.name:sha(p) for p in OUT.iterdir() if p.is_file()},'figures':{p.name:sha(p) for p in FIG.iterdir()}}
(OUT/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print('RETURNED_DATA_ANALYSIS_PASS',json.dumps({'hashes':len(verified),'cases':[(x['case'],x['stress_frames'],x['peak_mises_MPa'],x['peak_element'],x['peak_ip']) for x in summaries],'section_comparisons':max_errors,'plastic':state},ensure_ascii=False))
