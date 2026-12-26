"""A100 native I8R controls, 7 independent runs. Pure-earthquake pulse screens kept separate."""
from pathlib import Path as P
import re,json,hashlib
import numpy as np
import pandas as pd
assert __debug__
src=P('../stage1_20261226')
manifest=[];native=[];sync=[];profiles=[]
def read(p,**kwargs):
 manifest.append([p.as_posix(),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()])
 return pd.read_csv(p,**kwargs)
def save(df,k):df.to_csv('eq_'+k+'.csv',index=False,float_format='%.11g',lineterminator='\n')
prev=read(src/'peaks7.csv').set_index('record')
hashes=read(src/'source7.csv').set_index('record')
M=lambda x,y:np.hypot(x,y)
for no in range(1,8):
 rec=f'R{no:02d}';d=P('../NEW21_I8R_'+rec+'_A100');v=d/'verified'
 s=json.loads((v/'summary.json').read_text())
 assert s['status']=='EXTRACTED' and s['model']=='A100' and s['step']=='E_NEW21_I8R_'+rec and s['missing_RF_frames']==s['missing_strain_frames']==0
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
 assert re.search(r'(?m)^\s*0\s+ERROR MESSAGES',(d/'run.msg').read_text())
 assert hashlib.sha256((d/'run.inp').read_bytes()).hexdigest()==hashes.loc[rec,'INP']==s['source_deck_sha256']
 nf=s['field_frames'];ns=s['RNA']['samples'];t=np.minimum(np.arange(nf)*.25,(ns-1)*.005)
 def table(k,n,**kwargs):
  f=read(v/(k+'.csv'),**kwargs)
  assert len(f)==n*nf and np.array_equal(f.frame.to_numpy(),np.repeat(np.arange(nf),n))
  assert np.max(abs(f.t_s.to_numpy()-np.repeat(t,n)))<1.e-5
  return f
 def add(key,value,ts,where,frame=None):
  assert np.isfinite(value) and np.isfinite(ts)
  if key in prev:assert np.isclose(value,prev.loc[rec,key],rtol=1e-6,atol=1e-6),(rec,key,value,prev.loc[rec,key])
  native.append(dict(record=rec,metric=key,value=value,time_s=round(float(ts),3),location=where,frame=frame if frame is not None else ''))
 def peak(key,f,values,site,low=False):
  x=np.asarray(values);i=int(x.argmin() if low else x.argmax());r=f.iloc[i]
  add(key,x[i],r.t_s,site(r) if callable(site) else site,int(r.frame) if 'frame' in f else None)
 r=read(v/'RNA_reference.csv');assert len(r)==ns and np.max(abs(r.t_s-np.arange(ns)*.005))<1.e-5
 assert manifest[-1][2]==hashes.loc[rec,'RNA']
 peak('RNA_U_m',r,M(r.U1_rel_m,r.U3_rel_m),'RNA160')
 peak('RNA_A_abs_mps2',r,M(r.A1_abs,r.A3_abs),'RNA160')
 h=table('ring_history',72)
 if no==2:
  x=h[(h.frame==257)&h.ring.isin(['R46_33_U','R46_34_L'])]
  assert len(x)==2 and np.ptp(x.A1_abs)==np.ptp(x.A3_abs)==0 and np.allclose(x.height_m,123.5)
 for ring,block in h.groupby('ring'):
  u=M(block.U1_rel_m,block.U3_rel_m);aa=M(block.A1_abs,block.A3_abs)
  profiles.append(dict(ring=ring,y_m=round(block.height_m.iloc[0],3),record=rec,U_m=u.max(),A_mps2=aa.max(),t_U_s=round(block.t_s[u.idxmax()],3),t_A_s=round(block.t_s[aa.idxmax()],3)))
 top=h[h.ring=='R46_36_U'];assert len(top)==nf and np.allclose(top.height_m,158)
 for name,f in [('top158',top),('all72',h)]:
  loc=lambda a:f'{a.ring} {a.height_m:.3f}m'
  peak(name+'_U_m',f,M(f.U1_rel_m,f.U3_rel_m),loc)
  peak(name+'_A_abs_mps2',f,M(f.A1_abs,f.A3_abs),loc)
 b=table('base_reactions',3);b=b[b.support_group=='ALL'];assert len(b)==nf
 peak('base_dV_MN',b,M(b.delta_Fx_N,b.delta_Fz_N)*1.e-6,'supports')
 peak('base_dM_MNm',b,M(b.delta_Mx_Nm,b.delta_Mz_Nm)*1.e-6,'supports')
 bmh=M(b.delta_Mx_Nm,b.delta_Mz_Nm).to_numpy()*1.e-6
 j=table('joint_ring_differences',2)
 for pair,x in j.groupby('pair'):
  assert len(x)==nf
  peak(pair+'_urad',x,M(x.dtheta_X_rad,x.dtheta_Z_rad)*1.e6,pair)
 k=table('section_resultants',143,usecols=['frame','t_s','part','cut','height_m','delta_Mx_Nm','delta_Mz_Nm'])
 k['mh']=M(k.delta_Mx_Nm,k.delta_Mz_Nm)*1.e-6
 assert k.cut.nunique()==143 and k.groupby('cut').size().eq(nf).all()
 loc=lambda a:f'{a.cut} {a.part} {a.height_m:.3f}m'
 peak('all143_dM_MNm',k,k.mh,loc)
 cuts={}
 for name,code in [('C31','CUT123'),('flange','CUT125'),('S01','CUT127')]:
  seg=k[k.cut==code];assert len(seg)==nf
  cuts[name]=seg.mh.to_numpy()
  peak(name+'_dM_MNm',seg,seg.mh,loc)
 pt=table('PT_stress_frames',1)
 for tag in ['min','max']:peak('PTforce_'+tag+'_MN',pt,pt.sum_axial_force_MN,'sum 36 PT',tag=='min')
 p=read(v/'critical_stress_peaks.csv')
 assert np.max(abs(p.t_s.to_numpy()-t[p.frame.to_numpy()]))<1.e-5
 f=table('region_stress_frames',36)
 assert f.region.nunique()==36 and f.groupby('region').size().eq(nf).all()
 full=f.set_index(['frame','region'])
 for row in p.itertuples():
  if row.region.startswith(('CSEG_','SSEG_','FLANGE_SOLID')):
   assert abs(full.loc[(row.frame,row.region),row.metric]-row.value_MPa)<1.e-6
 def stress(key,regions,m,low=False):
  mask=p.region.isin(regions) & p.metric.eq(m)
  x=p[mask];assert len(x)==len(regions)
  peak(key,x,x.value_MPa,lambda a:f'{a.region} el{int(a.element)} IP{int(a.ip)}',low)
 steel=[f'SSEG_{i:02d}' for i in range(1,5)]
 con=[f'CSEG_{i:02d}' for i in range(1,32)]
 for name,rg in [('in_VM',['FLANGE_R_LT_2P35']),('out_VM',['FLANGE_R_GE_2P35']),('S01_VM',[steel[0]]),('Steel',steel)]:
  stress(name+'_MPa',rg,'VM_max_MPa')
 for name,rg in [('C31',[con[-1]]),('C17',[con[16]]),('other30',con[:-1]),('all31',con)]:
  stress(name+'_S1_MPa',rg,'S1_max_MPa');stress(name+'_S3_MPa',rg,'S3_min_MPa',True)
 for tag in ['min','max']:
  stress('PT'+tag+'_MPa',['PT_36X15P2'],'S11_total_'+tag+'_MPa',tag=='min')
  assert abs(native[-1]['value']-getattr(pt[tag+'_total_MPa'],tag)())<1.e-6
 for ev in [v0 for v0 in native if v0['record']==rec and v0['metric'] in ('base_dM_MNm','C31_dM_MNm','in_VM_MPa','out_VM_MPa','C31_S1_MPa','C31_S3_MPa','S01_VM_MPa','PTforce_min_MN','top158_U_m','all72_A_abs_mps2')]:
  i=ev['frame'];c=full.loc[(i,'CSEG_31')]
  sync.append(dict(record=rec,event=ev['metric'],frame=i,time_s=round(t[i],3),base_dM_MNm=bmh[i],C31_dM_MNm=cuts['C31'][i],FL_dM_MNm=cuts['flange'][i],S01_dM_MNm=cuts['S01'][i],flange_VM_MPa=full.loc[(i,'FLANGE_SOLID'),'VM_max_MPa'],C31_S1_MPa=c.S1_max_MPa,C31_S3_MPa=c.S3_min_MPa,S01_VM_MPa=full.loc[(i,'SSEG_01'),'VM_max_MPa'],PTsum_MN=pt.sum_axial_force_MN.iloc[i]))
n=pd.DataFrame(native);assert len(n)==7*n.metric.nunique() and not n.duplicated(['metric','record']).any()
control=[]
for name,f in n.groupby('metric',sort=False):
 low=('_S3_' in name or name in ('PTmin_MPa','PTforce_min_MN'))
 a=f.sort_values('value',ascending=low)
 r=a.iloc[0].to_dict();r.update(runner_up=a.record.iloc[1],runner_value=a.value.iloc[1],seven_mean=a.value.mean(),median=a.value.median())
 control.append(r)
c=pd.DataFrame(control)
save(n,'native7');save(c,'controls');save(pd.DataFrame(sync),'sync')
print(c[['metric','record','value','time_s','location']].round(5).to_string(index=False))
ang=read(src/'angles_rna7.csv');loc=read(src/'angles_local7.csv')
assert len(ang)==len(loc)==7*24
for ar in (ang,loc):
 assert not ar.duplicated(['eq','deg']).any() and set(ar.deg)==set(range(0,360,15))
screen=[]
for f,key in [(ang,'U'),(ang,'A')]+[(loc,k) for k in ['inner','outer','S01','C31S1','C31S3']]:
 row=f.loc[f[key].abs().idxmax()]
 wave=f[f['eq']==row['eq']];a0=wave.loc[wave.deg==0,key].iloc[0]
 screen.append(dict(metric=key,record=row['eq'],grid_deg=15,deg=row.deg,peak=row[key],time_s=row[key+'_t_s'],value_deg0=a0,change_abs_pct=100*(abs(row[key]/a0)-1),monitor_index=int(row[key+'_index']) if key+'_index' in f else ''))
fine=read(src/'R05_degree_local.csv');fine=fine[fine.wind=='pure']
for key,col in [('U','U_m'),('A','A_mps2')]:
 assert set(fine.deg)==set(range(360)) and len(fine)==360
 v=fine.loc[fine[col].idxmax()];a0=fine.loc[fine.deg==0,col].iloc[0]
 screen.append(dict(metric=key,record='R05',grid_deg=1,deg=v.deg,peak=v[col],time_s=v[key+'_t_s'],value_deg0=a0,change_abs_pct=100*(v[col]/a0-1),monitor_index=''))
save(pd.DataFrame(screen),'direction')
lv=read(src/'levels_peaks.csv');assert len(lv)==63
ctrl=[]
for suite,v in lv.groupby('scenario'):
 metrics=['U_m','A_abs_mps2','inner_VM_MPa','outer_VM_MPa','S01_VM_MPa','C31_S1_MPa','C31_S3_MPa']
 assert len(v)==7
 records={v.loc[v[m].abs().idxmax(),'record'] for m in metrics};assert len(records)==1
 z=v[v.record==next(iter(records))].iloc[0]
 ctrl.append(dict(scenario=suite,record=z.record,**{k:z[k] for k in metrics}))
save(pd.DataFrame(ctrl),'levels')
prof=pd.DataFrame(profiles);profile=[]
assert len(prof)==72*7
for ring,blk in prof.groupby('ring'):
 u=blk.loc[blk.U_m.idxmax()];a=blk.loc[blk.A_mps2.idxmax()]
 profile.append(dict(ring=ring,y_m=u.y_m,U_m=u.U_m,U_wave=(u.record if u.U_m>0 else 'all_zero'),t_U_s=(u.t_U_s if u.U_m>0 else ''),A_mps2=a.A_mps2,A_wave=a.record,t_A_s=a.t_A_s))
save(pd.DataFrame(profile),'profile')
save(pd.DataFrame(manifest,columns=['relative_path','bytes','sha256']),'sources')
