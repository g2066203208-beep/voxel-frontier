"""A100 prestress central difference on common event window, signed tensors and identical sampling."""
from pathlib import Path as P
import numpy as np,pandas as pd,io,sys,json,os,re
assert __debug__ and P.cwd().drive.upper()=='D:'
root=P.cwd();m=P('../mesh_20261226').resolve()
sys.path.insert(0,str(m));os.chdir(m)
from compare_mesh import Data,vm,principal_extrema,weighted,plate,ss,cc,pt,fsha
ref=Data(6);os.chdir(root)
src=P('../stage1_synthesis_20261226')
base=src/'C48';info=json.loads(P('pt_input.json').read_text())
assert fsha(src/'run.inp')==info['base_sha256']
def csv(k,rows):
 pd.DataFrame(rows).to_csv('pt_'+k+'.csv',index=False,lineterminator='\n',float_format='%.12g')
ground=np.column_stack([np.loadtxt(io.StringIO(q.split('\n',1)[1]),delimiter=',')[:,1] for q in P('../package/inputs/NEW21_I7D_D05.inc').read_text().split('*Amplitude')[1:]])
assert ground.shape==(21000,2)
T=np.minimum(np.arange(541)*.25,134.995)[120:];th=np.minimum(np.arange(2701)*.05,134.995)[600:];tr=np.arange(6000,27000)*.005
res={};rows=[];checks=[];traces=[];hot=[];locations={};fixed={};xp=[]
def one(k,y,t=None,where=None):
 assert np.isfinite(y) and k not in res[job]
 res[job][k]=float(y)
 rows.append(dict(job=job,metric=k,value=y,t_s=t,point=where))
def extreme(k,a,t,is_min=False,point=None):
 i=np.unravel_index(np.argmin(a) if is_min else np.argmax(a),a.shape)
 one(k,a[i],t[i[0]],point(i[1:]) if point else '')
 if job=='P100':locations[k]=i
 fixed.setdefault(k,{})[job]=a[locations[k]]
def eid(i):return str(i[0]+1)+'/IP'+str(i[1]+1)
def case(job):
 srcdir=base if job=='P100' else P(job)
 if job!='P100':
  assert fsha(srcdir/'run.inp')==info['jobs'][job]['sha256']
  assert 'READ_OK '+job in (srcdir/'extract.log').read_text(errors='replace')
 with np.load(srcdir/'initial.npz') as q:h={k:q[k] for k in q.files}
 for k in ['plate_xyz','plate_conn','names']:assert np.array_equal(h[k],ref.h[k])
 for k in ('steel_nodes','steel_conn'):assert np.array_equal(h[k],np.load(base/'initial.npz')[k])
 ids=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',key).groups())) for key in h['names']])-1
 e,p=ids.T
 assert len(set(zip(e,p)))==48
 res[job]={}
 for step in ('PT_BALANCE','Gravity'):
  f=h[step+'_'+pt].astype(float)[:,0,0]/1e6
  one(step+'_PT_MN',f.sum()*.00112)
  one(step+'_PT_min_MPa',f.min());one(step+'_PT_max_MPa',f.max())
  pe=h[step+'_PEEQ_'+plate][...,0].astype(float)
  one(step+'_PEEQ_peak',pe.max(),where=eid(np.unravel_index(pe.argmax(),pe.shape)))
  one(step+'_PEEQ_mean',np.average(pe,weights=ref.w))
  one(step+'_PEEQ_vol_gt_1e-6_pct',100*ref.w[pe>1e-6].sum()/ref.w.sum())
  for z,mask in zip(('inner','outer'),ref.masks):
   one(step+'_'+z+'_PEEQ_peak',pe[mask].max())
   one(step+'_'+z+'_PEEQ_mean',np.average(pe[mask],weights=ref.w[mask]))
   v=vm(h[step+'_'+plate].astype(float)/1e6)
   one(step+'_'+z+'_VM_MPa',v[mask].max())
  one(step+'_S01_VM_MPa',vm(h[step+'_'+ss].astype(float)/1e6).max())
  c=principal_extrema(h[step+'_'+cc].astype(float)/1e6)
  one(step+'_C31_max_MPa',c[0].max());one(step+'_C31_min_MPa',c[1].min())
 for i,x in enumerate(h['freq'][:4]):one('f%d_Hz'%(i+1),x)
 checks.append(dict(job=job,PT_sum_MN=h['PT_BALANCE_'+pt].astype(float).sum()*1.12e-9,gravity_RF_MN=h['Gravity_RF'][1]/1e6,matched_IP=len(ids),max_hist_sample_gap_s=.05,event_field_frames=len(T),event_history=len(th),event_RNA=len(tr),max_relative_mode_shift=np.max(abs(h['freq']/np.load(base/'initial.npz')['freq']-1))))
 r=h['response'][6000:];assert len(r)==len(tr)
 extreme('RNA_Urel_m',np.linalg.norm(r[:,:2],axis=1),tr)
 extreme('RNA_Aabs_mps2',np.linalg.norm(r[:,2:]+ground,axis=1),tr)
 b=h['Gravity_'+plate][e,p].astype(float)/1e6
 ds=h['hist'][:,600:].transpose(1,0,2).astype(float)/1e6
 v=vm(ds+b);vi=vm(ds);v0=vm(b)
 for z,mask in zip(('inner','outer'),ref.masks):
  idx=np.flatnonzero(mask[e,p])
  assert len(idx)>0
  for k,a in [('total',v),('delta',vi)]:
   name=z+'_sample_'+k+'_VM_MPa'
   extreme(name,a[:,idx],th,point=lambda u:eid(ids[idx[u[0]]]))
   if k=='total':
    it,ip=locations[name];j=idx[ip]
    hot.append(dict(job=job,zone=z,n_ip=len(idx),point=eid(ids[j]),r_m=ref.r[e[j],p[j]],t_s=th[it],v0_MPa=v0[j],vd_MPa=vi[it,j],vt_MPa=v[it,j],cross_MPa2=v[it,j]**2-v0[j]**2-vi[it,j]**2))
 for i in range(len(ids)):
  xp.append(dict(job=job,point=eid(ids[i]),zone='inner' if ref.masks[0][e[i],p[i]] else 'outer',r_m=ref.r[e[i],p[i]],Gravity_VM_MPa=v0[i],total_VM_MPa=v[:,i].max(),t_s=th[v[:,i].argmax()],delta_VM_MPa=vi[:,i].max()))
 with np.load(srcdir/('critical.npz' if job=='P100' else 'local.npz')) as local:
  def data(k):
   x= np.load(base/(k+'_dS.npy'),mmap_mode='r') if job=='P100' else local[k+'_dS']
   return x[120:].astype(float)/1e6
  ring=np.linalg.norm(local['ring'][120:][:,[0,2]],axis=1)
  extreme('U158_m',ring,T)
  c=data(cc);s=data(ss);q=data(pt)
  assert q.shape==(421,36,1,1)
  a=principal_extrema(h['Gravity_'+cc]/1e6+c)
  w=vm(h['Gravity_'+ss]/1e6+s)
  f=(h['Gravity_'+pt]/1e6+q)[:,:,0,0];F=f.sum(1)*.00112
  extreme('C31_tension_MPa',a[0],T,point=eid);extreme('C31_compression_MPa',a[1],T,True,eid)
  extreme('S01_VM_MPa',w,T,point=eid)
  extreme('PT_max_MPa',f,T,point=lambda i:str(i[0]+1));extreme('PT_min_MPa',f,T,True,lambda i:str(i[0]+1))
  extreme('PT_max_MN',F,T);extreme('PT_min_MN',F,T,True)
  extreme('S01_delta_VM_MPa',vm(s),T,point=eid)
  cd=principal_extrema(c)
  extreme('C31_delta_tensile_MPa',cd[0],T,point=eid)
  extreme('C31_delta_compressive_MPa',cd[1],T,True,eid)
  extreme('PT_delta_abs_MN',abs(q.sum((1,2,3))*.00112),T)
  series=dict(U158_m=ring,C31_tension_MPa=a[0].max((1,2)),C31_compression_MPa=a[1].min((1,2)),S01_MPa=w.max((1,2)),PT_MN=F)
  if job=='P100':
   old=pd.read_csv(src/'circ_frames.csv')
   assert np.allclose(old.time_s,T) and all(np.allclose(old[k],v,rtol=2e-6,atol=1.e-6) for k,v in series.items())
  for t in range(len(T)):traces.append(dict(job=job,t_s=T[t],**{k:v[t] for k,v in series.items()}))
for job in ('P100','P99','P101'):case(job)
table=[]
for k,y0 in res['P100'].items():
 lo=res['P99'][k];hi=res['P101'][k]
 if abs(y0)<1.e-12:
  assert abs(lo)+abs(hi)<1e-10
  continue
 a=(1-lo/y0)*100;b=(hi/y0-1)*100
 f=fixed.get(k,{})
 table.append(dict(metric=k,P99=lo,P100=y0,P101=hi,lo_pct=-a,hi_pct=b,S_minus=a,S_plus=b,S_center=(a+b)/2,fixed_frame_point_S=(f['P101']-f['P99'])/(.02*y0) if f else None))
csv('sensitivity',table);csv('peaks',rows);csv('checks',checks);csv('same_point',hot);csv('plate48',xp);csv('interval',traces)
print('fully checked',len(rows),len(table),len(traces),len(xp))
