"""Signed native perturbation superposition. Screening only. Align 30/40/50 s starts to both native grids. No extrapolation."""
import sys,re,hashlib,json
import numpy as np,pandas as pd
from pathlib import Path as P
from io import BytesIO
assert __debug__
s=P('../stage1_20261226');wroot=P('../../../W98/screen');orig=P('../NEW21_I8R_R05_A100')
tab=pd.read_csv(s/'polarity.csv');assert len(tab)==630 and not tab.duplicated(['wind','eq','angle_deg','onset_s']).any()
src=pd.read_csv(s/'pairs22.csv').set_index('case')
assert len(src)==22 and src.common.nunique()==1
geo=np.load(orig/'joint_v1/joint.npz');g=geo['FLANGE_SOLID_gravity_S_MPa'];xyz=geo['FLANGE_SOLID_ip_xyz_m'];els=geo['FLANGE_SOLID_element']
tags=['base','C31','FL','S01'];cutnames=['CUT123','CUT125','CUT127'];rnames=['R46_%02d_%s'%(i,k) for i in range(1,37) for k in 'LU']
sync=pd.read_csv(s/'plate48_wind_R05.csv').set_index(['wind','deg'])
def csv(name,data):pd.DataFrame(data).to_csv('combo_'+name+'.csv',index=False,lineterminator='\n',float_format='%.10g')
traces=[]
def cutfile(f):
 # All rows validated by the native extraction. Use only 3 cuts in this reanalysis.
 buf=BytesIO();sha=hashlib.sha256()
 with f.open('rb') as fp:
  h=fp.readline();buf.write(h);sha.update(h)
  while True:
   data=fp.read(2**22)
   if not data:break
   data+=fp.readline();sha.update(data)
   for t in data.splitlines(keepends=True):
    if b',CUT123,' in t or b',CUT125,' in t or b',CUT127,' in t:buf.write(t)
 buf.seek(0)
 return pd.read_csv(buf),sha.hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(d,limit):
 v=d/'verified';z=np.load(v/'extra.npz')
 summary=json.loads((v/'summary.json').read_text());assert summary['status']=='EXTRACTED'
 assert src.loc[d.name,'rna_sha']==sha(v/'RNA_reference.csv')
 init=summary['initial'];assert len(init['modal_frequencies_Hz'])==30
 c,h=cutfile(v/'section_resultants.csv')
 tr=dict(case=d.name,sections=h)
 for file in ['base_reactions','joint_ring_differences','ring_history','extra']:
  tr[file]=sha(v/(file+('.npz' if file=='extra' else '.csv')))
 traces.append(tr)
 rf=pd.read_csv(v/'base_reactions.csv');rf=rf[rf.support_group=='ALL']
 rh=pd.read_csv(v/'ring_history.csv');rot=pd.read_csv(v/'joint_ring_differences.csv')
 def block(x,n,k):
  x=x[x.frame<limit]
  assert len(x)==n*limit and np.array_equal(x.frame,np.repeat(np.arange(limit),n)) and np.max(abs(x.t_s-x.frame*.25))<1.e-6
  return x[k].to_numpy().reshape(limit,n,len(k))
 assert set(c.cut)==set(cutnames) and list(rh.ring[:72])==rnames
 assert (rh.ring.to_numpy().reshape(-1,72)==np.array(rnames)).all()
 assert list(rot.pair[:2])==['C31U_to_FL_L','FL_U_to_S01L']
 k=['delta_Mx_Nm','delta_Mz_Nm']
 m=np.concatenate([block(x,1,k) for x in [rf]+[c[c.cut==key] for key in cutnames]],axis=1)*1.e-6
 mov=block(rh,72,['U1_rel_m','U3_rel_m','A1_abs','A3_abs'])
 th=block(rot,2,['dtheta_X_rad','dtheta_Z_rad'])*1.e6
 assert np.max(abs(z['time_s'][:limit]-np.arange(limit)/4))<1.e-6
 n=min(len(z['stress_time_s']),limit*5)
 if d.name.startswith('NEW21_'):n=len(z['stress_time_s'])-int(abs(z['stress_time_s'][-1]*20-round(z['stress_time_s'][-1]*20))>.0003)
 assert np.array_equal(z['stress_time_s'][:n],(np.arange(n)/20).astype(np.float32))
 ip=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',ss).groups())) for ss in z['history_region']])
 assert ip.shape==(48,2)
 return dict(m=m,mov=mov,th=th,p=z['increment_MPa'][:limit],pt=z['base_MPa'],el=z['element'],h=z['history_raw_Pa'][:,:n,:]/1e6,ip=ip,y=rh.height_m.to_numpy()[:72],f=init['modal_frequencies_Hz'])
def vm(s):
 x,y,z,p,q,r=np.moveaxis(s,-1,0);return np.sqrt(.5*((x-y)**2+(x-z)**2+(y-z)**2)+3*(p*p+q*q+r*r))
obs=[];platform=[];qachecks=[]
eqs={}
ref=pd.read_csv(s/'peaks7.csv').set_index('record')
for rid in sorted(tab['eq'].unique()):
 end=ref.loc[rid,'duration_s'];nf=int(round(end*200))//50+1
 eqs[rid]=load(P('../NEW21_I8R_'+rid+'_A100'),nf)
 assert eqs[rid]['h'].shape[1]==int(round(end*200))//10+1
print('seven native EQ fields loaded',flush=True)
for name,group in tab.groupby('wind'):
 wind=load(wroot/name,max(len(d['m']) for d in eqs.values())+200+1)
 for rr in group.itertuples():
  E=eqs[rr.eq];sign=1 if rr.angle_deg==0 else -1
  assert rr.angle_deg in [0,180]
  for key in ['ip','el','y','pt','f']:assert np.allclose(E[key],wind[key],rtol=1.e-7,atol=1.e-6),key
  t0=int(rr.onset_s*4);n=len(E['m']);sl=slice(t0,t0+n)
  row=dict(wind=name,eq=rr.eq,deg=rr.angle_deg,onset_s=rr.onset_s,field_n=n,plate_n=E['h'].shape[1])
  def peaks(k,v,dt=.25,low=False,labels=None):
   idx=np.unravel_index((v.argmin() if low else v.argmax()),v.shape)
   row[k]=float(v[idx]);row[k+'_t']=idx[0]*dt
   if labels is not None:row[k+'_site']=labels[idx[1]]
  m=np.linalg.norm(wind['m'][sl]+sign*E['m'],axis=2)
  for j,key in enumerate(tags):peaks(key+'_dM',m[:,j])
  motion=wind['mov'][sl]+sign*E['mov']
  u=np.hypot(motion[:,:,0],motion[:,:,1]);a=np.hypot(motion[:,:,2],motion[:,:,3])
  peaks('U158',u[:,-1]);peaks('A158',a[:,-1]);peaks('A72',a,labels=rnames)
  row['A72_y']=wind['y'][rnames.index(row['A72_site'])]
  rot=np.linalg.norm(wind['th'][sl]+sign*E['th'],axis=2)
  for j,key in enumerate(['lower','upper']):peaks('rot_'+key,rot[:,j])
  ps=E['pt']+wind['p'][sl]+sign*E['p']
  peaks('PTmax',ps,labels=E['el']);peaks('PTmin',ps,low=True,labels=E['el'])
  peaks('PT_high_MN',ps.sum(axis=1)*.00112);peaks('PT_low_MN',ps.sum(axis=1)*.00112,low=True)
  ids=E['ip'];i=np.searchsorted(els,ids[:,0]);j=ids[:,1]-1
  assert np.array_equal(els[i],ids[:,0]);r=np.hypot(xyz[i,j,0],xyz[i,j,2])
  vmh=vm(g[i,j,None,:]+wind['h'][:,5*t0:5*t0+E['h'].shape[1],:]+sign*E['h'])
  for key,mask in [('inner',r<2.35),('outer',r>=2.35)]:
   peaks(key,vmh[mask].T,.05,labels=['%d/IP%d'%tuple(k) for k in ids[mask]])
   if rr.eq=='R05' and rr.onset_s==30:qachecks.append(abs(row[key]-float(sync.loc[(name,rr.angle_deg),key])))
  row.update(U160=rr.U_m,U160_t=rr.tU_after_s,A160=rr.A_mps2,A160_t=rr.tA_after_s)
  if rr.angle_deg==0:
   for key,mat in [('base',0),('C31',1),('FL',2),('S01',3)]:
    left=np.linalg.norm(wind['m'][sl,mat,:],axis=1).max();right=np.linalg.norm(E['m'][:,mat,:],axis=1).max()
    assert row[key+'_dM']<=left+right+1e-7
  obs.append(row)
 print(name,len(obs),flush=True)
assert len(obs)==630 and len(qachecks)==60 and max(qachecks)<.001,max(qachecks)
csv('sources',traces);X=pd.DataFrame(obs)
for onset in [30,40,50]:csv(str(onset),X[X.onset_s==onset])
out=[]
for k in [x[:-2] for x in X if x.endswith('_t')]:
 rr=X.loc[X[k].idxmin() if k in ['PTmin','PT_low_MN'] else X[k].idxmax()]
 out.append(dict(metric=k,peak=rr[k],wind=rr.wind,eq=rr['eq'],deg=rr.deg,onset_s=rr.onset_s,t_after_s=rr[k+'_t'],global_s=rr.onset_s+rr[k+'_t'],site=rr.get(k+'_site',''),y_m=rr.A72_y if k=='A72' else ''))
csv('controls',out)
print('max discrepancy MPa',max(qachecks))
P('combo_checks.json').write_text(json.dumps(dict(cases=len(obs),input_classes='I8R research candidates, parked wind only',direct_solver=False,PT_base_count=1,states=22,plate_checks=len(qachecks),max_MPa=max(qachecks),rotations_deg=[0,180],onsets_s=[30,40,50],frame_dt_s=.25,plate_dt_s=.05,unit_time='seconds after onset; global_s=onset_s+t_after_s'),indent=2)+'\n')
