"""Compare two native material jobs at identical times, positions and initial/delta conventions."""
from pathlib import Path as P
import os,sys,numpy as np,pandas as pd,json,re
root=P.cwd();m=P('../mesh_20261226').resolve()
assert __debug__ and root.drive.upper()=='D:'
os.chdir(m);sys.path.insert(0,str(m))
from compare_mesh import Data,vm,principal_extrema,plate,cc,ss,pt,weighted,fsha
ref=Data(3);os.chdir(root)
old=P('../operating_20261226')
a=ref.h;b=dict(np.load('initial.npz'))
ev=json.loads(P('mat_evidence.json').read_text())
info=json.loads(P('mat_input.json').read_text())
assert fsha(old/'run.inp')==info['base_sha256'] and fsha('run.inp')==info['input_sha256']
for k in ('plate_xyz','plate_conn'):assert np.array_equal(a[k],b[k])
def csv(n,rows):
 pd.DataFrame(rows).to_csv('mat_'+n+'.csv',index=False,lineterminator='\n',float_format='%.12g')
def pct(x,y):return 100*(y/x-1)
def point(j):return '%d/IP%d'%(j//8+1,j%8+1)
def keys(names):
 return np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',x).groups())) for x in names])-1
initial=[];peaks=[];synchronous=[];traces=[];full=[];bias=[];monitor=[];archive={};resid=[]
zkeys=['inner','outer']
for model,h,case in [('Q355',a,'K05'),('Q420N',b,'N100')]:
 for step in ('PT_BALANCE','Gravity'):
  pe=h[step+'_PEEQ_'+plate][:,:,0];vs=vm(h[step+'_'+plate].astype(float)*1.e-6)
  rec=dict(model=model,step=step,PT_MN=h[step+'_'+pt].astype(float).sum()*1.12e-9,PEEQ_max=pe.max(),point=point(pe.argmax()),PEEQ_mean=np.average(pe,weights=ref.w),PEEQ_Q99=weighted(pe,ref.w,.99),PEEQ_gt_1em6_vol_pct=100*ref.w[pe>1e-6].sum()/ref.w.sum(),inner_MPa=vs[ref.masks[0]].max(),outer_MPa=vs[ref.masks[1]].max())
  prior=pd.read_csv('prior_equilibrium.csv').query('case==@case and step==@step').iloc[0]
  assert np.isclose(rec['PT_MN'],prior.PT_MN,atol=2e-5,rtol=0) and abs(rec['PEEQ_max']-prior.all_PEEQ)<1e-7
  initial.append(rec)
csv('initial',initial)
def compare(k,u,v,units):
 assert u.shape==v.shape and np.isfinite(u).all() and np.isfinite(v).all()
 gap=abs(u-v).max();scale=abs(u).max()
 traces.append(dict(step=step,quantity=k,unit=units,n=u.size,max_abs_delta=gap,ref_scale=scale,normalized_gap=gap/scale if scale else None))
def save(k,x,y,t1=None,t2=None,site1=None,site2=None):
 peaks.append(dict(step=step,metric=k,A100=x,N100=y,change_pct=pct(x,y),t_A_s=t1,t_N_s=t2,site_A=site1,site_N=site2))
def peak(k,x,y,t,lo=False,where=None):
 assert len(x)==len(y)==len(t)
 args=[]
 for s in [x,y]:
  loc=np.unravel_index(np.argmin(s) if lo else np.argmax(s),s.shape)
  args.append((s[loc],t[loc[0]],where(loc[1:]) if where else ''))
 save(k,*[z[0] for z in args],*[z[1] for z in args],*[z[2] for z in args])
def ei(i):return str(i[0]+1)+'/IP'+str(i[1]+1)
def paired(k,y0,y1,dy0,dy1):
 for label,x,v,ds in [('A100',0,y0,dy0),('N100',1,y1,dy1)]:
  z=vm(v)
  for side,mask in zip(zkeys,ref.masks):
   j=int(np.where(mask,z,-np.inf).argmax())
   k[label+'_'+side]=float(z.flat[j]);k[label+'_'+side+'_idx']=j
   k[label+'_'+side+'_q99']=weighted(z[mask],ref.w[mask],.99)
def sync(metric,t,sel,site,base,delta):
 for job,g,dd in zip(('A100','N100'),base,delta):
  total=g+dd
  row=dict(step=step,metric=metric,selected_by=sel,site=site,t_s=t,job=job,G_VM_MPa=vm(g),d_VM_MPa=vm(dd),VM_MPa=vm(total),S22_MPa=total[1],shear_Y_MPa=np.hypot(total[3],total[5]),S1_MPa=principal_extrema(total)[0],S3_MPa=principal_extrema(total)[1])
  for prefix,arr in [('G',g),('d',dd)]:
   for comp,xx in zip(['11','22','33','12','13','23'],arr):row[prefix+comp+'_MPa']=xx
  synchronous.append(row)
step='modal';compare('freq',a['freq'],b['freq'],'Hz')
csv('freq',[dict(mode=i+1,A100_Hz=x,N100_Hz=y) for i,(x,y) in enumerate(zip(a['freq'],b['freq']))])
for step in info['common_steps']:
 print('check',step,flush=True)
 d=old/step;z=dict(np.load(step+'.npz'));q=dict(np.load(d/'extra.npz'));off=0 if step=='E_D05' else 30
 frame=np.arange(len(z['t']))*5;t=z['t'];n=21000 if not off else 27000
 assert np.allclose(t,np.minimum(frame*.25,(n-1)*.005),atol=1.e-6) and np.allclose(q['time_s'][frame],t)
 j0=off*4//5;T=t[j0:];assert len(T)==85
 rna=pd.read_csv(d/'RNA_reference.csv')
 r0=rna[['U1_rel_m','U3_rel_m','A1_rel','A3_rel']].values;r1=z['RNA']
 compare('U_RNA',r0[:,:2],r1[:,:2],'m');compare('A_RNA',r0[:,2:],r1[:,2:],'m/s2')
 tr=np.arange(n)*.005;rr=tr>=off
 gr=rna[['ground_AX','ground_AZ']].values
 peak('RNA_U_m',*[np.linalg.norm(r[rr,:2],axis=1) for r in [r0,r1]],tr[rr])
 peak('RNA_Aabs_mps2',*[np.linalg.norm((r[:,2:]+gr)[rr],axis=1) for r in [r0,r1]],tr[rr])
 u0=pd.read_csv(d/'ring_history.csv').query('ring=="R46_36_U"')[['U1_rel_m','U2_rel_m','U3_rel_m']].values[frame]
 peak('U158_m',*[np.linalg.norm(r[j0:][:,[0,2]],axis=1) for r in [u0,z['ring']]],T)
 pts=[]
 for part in [cc,ss,pt]:
  u=q['increment_MPa'][frame,:,None,None]*1e6 if part==pt else np.load(d/(part+'_dS.npy'),mmap_mode='r')[frame].astype(float)
  v=z[part+'_dS'].astype(float)
  compare(part,u,v,'Pa')
  x,y=[(h['Gravity_'+part]+w[j0:])/1e6 for h,w in [(a,u),(b,v)]]
  if part==cc:
   c0=principal_extrema(x);c1=principal_extrema(y)
   peak('C31_S1_MPa',c0[0],c1[0],T,False,ei);peak('C31_S3_MPa',c0[1],c1[1],T,True,ei)
  if part==ss:peak('S01_VM_MPa',vm(x),vm(y),T,False,ei)
  if part==pt:
   for tag,f in [('max',False),('min',True)]:
    peak('PT_'+tag+'_MN',x.sum((1,2,3))*.00112,y.sum((1,2,3))*.00112,T,f)
    peak('PT_'+tag+'_MPa',x[:,:,0,0],y[:,:,0,0],T,f,lambda i:i[0]+1)
 # Stored 0.05 s histories, 48 common points. Additional 16 only used for matching at 0.25 s.
 p=keys(q['history_region']);p1=keys(z['names'])
 perm=[list(map(tuple,p1)).index(tuple(x)) for x in p]
 assert len(perm)==48 and len(set(perm))==48
 compare('48_history',q['history_raw_Pa'],z['hist'][perm],'Pa')
 da=np.load(d/(plate+'_dS.npy'),mmap_mode='r');db=np.load(step+'_dS.npy',mmap_mode='r')
 assert len(db)==len(frame) and len(da)-1==frame[-1]
 ta=np.minimum(np.arange(len(da))*.25,(n-1)*.005)
 for name,pi,h0,h1,time in [('hist48',p,q['history_raw_Pa'],z['hist'][perm],np.minimum(np.arange(len(q['stress_time_s']))*.05,(n-1)*.005)),('hist64',p1,da[:,p1[:,0],p1[:,1]].transpose(1,0,2),z['hist'][:,::5],ta)]:
  e,ip=pi.T
  assert h0.shape==h1.shape==(len(e),len(time),6)
  take=time>=off
  base=[h['Gravity_'+plate][e,ip,:].astype(float)/1e6 for h in (a,b)]
  delta=[h[:,take,:].astype(float)/1e6 for h in (h0,h1)]
  xs,ys=[vm(g[:,None,:]+h) for g,h in zip(base,delta)]
  for side,mask in zip(zkeys,ref.masks):
   sel=np.flatnonzero(mask[e,ip])
   k=name+'_'+side+'_MPa'
   peak(k,xs[sel].T,ys[sel].T,time[take],where=lambda i:ei(pi[sel[i[0]]]))
   for label,x in zip(('A100','N100'),(xs,ys)):
    pi1,it=np.unravel_index(x[sel].argmax(),x[sel].shape);idx=sel[pi1]
    sync(k,time[take][it],label,ei(pi[idx]),[g[idx] for g in base],[dv[idx,it] for dv in delta])
   for i in sel:
    monitor.append(dict(step=step,sample=name,zone=side,site=ei(pi[i]),A_MPa=xs[i].max(),N_MPa=ys[i].max(),t_A_s=time[take][xs[i].argmax()],t_N_s=time[take][ys[i].argmax()]))
 base=[h['Gravity_'+plate].astype(float)/1e6 for h in (a,b)];rows=[];gap=0;scale=0
 for i,j in enumerate(frame):
  x,y=da[j].astype(float),db[i].astype(float)
  gap=max(gap,np.max(abs(x-y)));scale=max(scale,np.max(abs(x)))
  if i<j0:continue
  row=dict(step=step,i=i,t_s=t[i])
  paired(row,base[0]+x/1e6,base[1]+y/1e6,x,y);rows.append(row)
 full+=rows;df=pd.DataFrame(rows)
 traces.append(dict(step=step,quantity='all_plate',unit='Pa',n=db.size,max_abs_delta=gap,ref_scale=scale,normalized_gap=gap/scale))
 oldpk=pd.read_csv(d/'critical_stress_peaks.csv')
 for side,region in zip(zkeys,('FLANGE_R_LT_2P35','FLANGE_R_GE_2P35')):
  vv=[];tm=[];site=[];qv=[];qt=[]
  for lab in ('A100','N100'):
   key=lab+'_'+side;k=df[key].idxmax();i=int(df.i[k]);j=int(df[key+'_idx'][k]);e,ip=divmod(j,8)
   vv.append(df[key][k]);tm.append(t[i]);site.append(point(j))
   qv.append(df[key+'_q99'].max());qt.append(t[int(df.i[df[key+'_q99'].idxmax()])])
   sync('field_'+side,t[i],lab,point(j),[g[e,ip] for g in base],[da[frame[i],e,ip].astype(float)/1e6,db[i,e,ip].astype(float)/1e6])
   archive[step+'_'+str(i)+'_N_dS_Pa']=db[i]
  save('field_'+side+'_MPa',*vv,*tm,*site)
  save('Q99_'+side+'_MPa',*qv,*qt)
  refold=oldpk.query('region==@region and metric=="VM_max_MPa"').iloc[0]
  assert refold.t_s>=off
  bias.append(dict(step=step,zone=side,old_A025_MPa=refold.value_MPa,t_old_s=refold.t_s,A125_MPa=vv[0],t125_s=tm[0],loss_pct=-pct(refold.value_MPa,vv[0])))
csv('peaks',peaks);csv('sync',synchronous);csv('field_frames',full);csv('sampling',bias);csv('points',monitor);csv('trace',traces)
np.savez_compressed('mat_critical.npz',**archive)
print(len(rows),len(peaks),len(synchronous),len(full),len(archive))
