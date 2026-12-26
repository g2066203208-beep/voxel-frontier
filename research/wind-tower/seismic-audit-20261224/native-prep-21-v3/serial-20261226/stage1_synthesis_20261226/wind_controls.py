"""Paired yaw contrasts and observed wind controls. Run after wind_synthesis.py."""
from wind_synthesis import *
a=pd.read_csv('wind_inputs.csv')
e=pd.read_csv('wind_events.csv')
s=pd.read_csv('wind_sources.csv')
assert a.case.is_unique and len(a)==len(s)==19 and len(e)==15*18+4*16 and not e.duplicated(['case','metric']).any()
assert set(e.case)==set(a.case)==set(s.case)
x=e.merge(a[['case','speed_mps','kind','yaw_deg','seed_index','azimuth_deg']],on='case')
x['abs']=x.value.abs()
x['rankval']=np.where(x.metric=='PTmin_MPa',-x.value,x['abs'])
with ZipFile(W/'static/A100_IR120_70_56_STATIC.zip') as z:
 p=pd.read_csv(z.open('all_56_poses_actual_deck_projection.csv'));p=p[p.model=='A100'].copy()
rc=[]
for r in a[a.kind=='static'].itertuples():
 k='M' if '_M_' in r.case else 'F'
 t=p[p.speed_mps==r.speed_mps].copy()
 j=np.hypot(t['joint_'+k+'X_N'+('m' if k=='M' else '')],t['joint_'+k+'Z_N'+('m' if k=='M' else '')])
 b=t.loc[j.idxmax()]
 assert b.yaw_deg==r.yaw_deg and b.azimuth_deg==r.azimuth_deg and len(t)=={56:36,70:20}[r.speed_mps]
 rc.append(dict(case=r.case,yaw_deg=b.yaw_deg,azimuth_deg=b.azimuth_deg,joint_F_MN=np.hypot(b.joint_FX_N,b.joint_FZ_N)/1e6,joint_M_MNm=np.hypot(b.joint_MX_Nm,b.joint_MZ_Nm)/1e6,base_F_MN=b.base_Fh_N/1e6,base_M_MNm=b.base_Mh_Nm/1e6,poses=len(t)))
wr('static_poses',rc)
sel=[]
for group in ['speed_mps','kind']:
 for (label,metric),dd in x.groupby([group,'metric']):
  best=dd.sort_values('rankval',ascending=False).iloc[0]
  row=best.to_dict()
  row.update(envelope=str(label),n=len(dd))
  sel.append(row)
out=pd.DataFrame(sel)[['envelope','metric','case','n','value','time_s','element','ip']]
wr('controls',out)
z=e.pivot(index='case',columns='metric',values='value')
q=[]
for (speed,seed),bts in a[a.kind=='dynamic'].groupby(['speed_mps','seed_index']):
 if len(bts)==1:
  assert speed==40 and seed==2 and bts.yaw_deg.iloc[0]==-20
  continue
 assert len(bts)==2 and bts.yaw_deg.sum()==0 and bts.bts_sha256.nunique()==1
 low,high=bts.sort_values('yaw_deg').case.to_list()
 for m in z.columns:
  v0=z.loc[low,m];v1=z.loc[high,m];assert np.isfinite([v0,v1]).all() and v0*v1>0
  q.append(dict(speed_mps=speed,seed_index=int(seed),yaw_abs_deg=bts.yaw_deg.max(),metric=m,minus=v0,plus=v1,change_pct=100*(abs(v1/v0)-1)))
assert len(q)==7*18
wr('yaw',q)
d=pd.DataFrame(q)
t=d.groupby(['speed_mps','metric']).change_pct.agg(['size','min','median','max',lambda v:(v>0).sum()]).reset_index()
t.rename(columns={'<lambda_0>':'plus_larger_n'},inplace=True)
wr('yaw_stats',t)
print(out[out.envelope.isin(['dynamic','static'])].to_string(index=False))
print(t[t.speed_mps==50].to_string(index=False))
