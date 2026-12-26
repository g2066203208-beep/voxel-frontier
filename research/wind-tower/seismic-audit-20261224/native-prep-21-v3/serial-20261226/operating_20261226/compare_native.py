"""Paired, signed comparison for three native modal steps. No solver."""
from pathlib import Path as P
import os, json, csv, re, sys, hashlib, io
import numpy as np, pandas as pd
from read_operating import vm,principal_extrema,fsha
assert __debug__ and P.cwd().drive.upper()=='D:'
meta=json.loads(P('input_review.json').read_text())
dirs=list(map(P,meta['steps'])); tags='E W WE'.split()
prev=P('../NEW21_I8R_R05_A100')
z=np.load(prev/'joint_v1/joint.npz')
geom=np.load(prev/'geometry/geometry.npz')
data0=json.loads((prev/'verified/initial.json').read_text())
read=lambda d,f:pd.read_csv(d/(f+'.csv'))
def save(f,rows):
 df=pd.DataFrame(rows);assert not df.empty
 df.to_csv(f+'.csv',index=False,float_format='%.11g',lineterminator='\n')
def load(d,f):return np.load(d/(f+'.npy'),mmap_mode='r')
qc=[]
def check(key,a,b,absunit):
 assert a.shape==b.shape
 x=np.array(a,float);y=np.array(b,float);assert np.isfinite(x).all() and np.isfinite(y).all()
 dif=x-y;err=abs(dif).max();ref=abs(x).max()
 qc.append(dict(test=key,n=x.size,unit=absunit,max_difference=err,reference_max=ref,normalized_max=err/ref if ref else err,rms=np.sqrt(np.mean(dif*dif))))
def same_grid(name,lst,offset,unit):
 e,w,c=lst
 assert e.shape==c[offset:].shape and w.shape==c.shape
 check(name+'_before',c[:offset],w[:offset],unit)
 check(name+'_event',c[offset:],w[offset:]+e,unit)
def amps():
 b=P('../package/inputs/NEW21_I7D_D05.inc').read_bytes()
 assert hashlib.sha256(b).hexdigest()==meta['ground_sha256']
 return np.column_stack([np.loadtxt(io.StringIO(a.split('\n',1)[1]),delimiter=',')[:,1] for a in b.decode().split('*Amplitude')[1:]])
def horiz(a):return np.hypot(a[...,0],a[...,1])
inds=[0,6000,6000]; offsets=[0,120,120]
t=np.arange(21000)/200
tf=np.r_[np.arange(420)/4,104.995]
assert fsha('run.inp')==meta['run_sha256']
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in P('run.sta').read_text()
assert 'Abaqus JOB run COMPLETED' in P('solve.log').read_text()
sdat=P('run.dat').read_text(errors='replace')
sdc=P('run_dc.dat').read_text(errors='replace')
msg=P('run.msg').read_text(errors='replace')
assert 'ANALYSIS DATACHECK COMPLETE' in sdc and all(not re.search(r'(?m)^\s*\*\*\*ERROR',s) for s in [sdat,sdc,msg])
assert all(len(re.findall(r'(?m)^\s*\*\*\*WARNING:',s))==14 for s in [sdc,sdat])
for pattern in ['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS']:
 assert re.search(r'(?m)^\s*0\s+'+pattern,msg)
for d,n in zip(dirs,[421,541,541]):
 a=json.loads((d/'summary.json').read_text());assert a['status']=='EXTRACTED' and [a[i] for i in ['field_frames','ring_count','reference_cut_count','region_count']]==[n,72,143,37]
 ini=a['initial']
 assert abs(ini['initial_PT_force_MN']-data0['initial_PT_force_MN'])<1.e-5 and np.allclose(ini['modal_frequencies_Hz'],data0['modal_frequencies_Hz'],atol=1.e-6)
ground=amps()
rna=[read(d,'RNA_reference').to_numpy() for d in dirs]
for x,o in zip(rna,inds):assert np.max(abs(x[o:,0]-t-o/200))<1.e-5
for key,sl,unit in [('U',slice(1,3),'m'),('relative_A',slice(3,5),'m/s2')]:
 same_grid(key,[x[:,sl] for x in rna],6000,unit)
u=np.stack([x[o:,1:3] for x,o in zip(rna,inds)])
acc=np.stack([x[o:,3:5]+(ground if j!=1 else 0) for j,(x,o) in enumerate(zip(rna,inds))])
# Check original pulse prediction against independent E, at ALL 119 points on the field time grid.
root=P.cwd();os.chdir('../stage1_20261226');sys.path.insert(0,str(P.cwd()))
from levels_wave import Basis,Series
h=Basis();series=Series(h,ground)
mon=pd.read_csv('monitors.csv')
os.chdir(root)
check('pulse_E_U',u[0],series.rna[:2].T,'m')
check('pulse_E_A',acc[0],series.rna[2:].T,'m/s2')
mpts=np.empty((119,len(tf),6));deltas=np.empty_like(mpts)
for i in range(0,119,6):mpts[i:i+6]=series.stress(slice(i,i+6))[:,np.rint(tf*200).astype(int)]
extra=[np.load(d/'extra.npz') for d in dirs]
for x,o in zip(extra,offsets):
 assert len(x['element'])==36 and np.array_equal(x['element'],extra[0]['element']) and np.allclose(x['base_MPa'],extra[0]['base_MPa'])
 assert max(abs(x['time_s'][o:]-tf-o/4))<1e-5
 assert np.array_equal(x['history_region'],extra[0]['history_region'])
 assert np.max(abs(x['stress_time_s'][5*o:]-np.r_[np.arange(2100)/20,104.995]-o/4))<1.e-5
same_grid('PT36',[x['increment_MPa'] for x in extra],120,'MPa')
hs=[x['history_raw_Pa'].transpose(1,0,2)/1e6 for x in extra]
same_grid('plate48',hs,600,'MPa')
ids=np.array([list(map(int,re.search(r'FLANGE_SOLID-1\.(\d+) Int Point (\d+)',s).groups())) for s in extra[0]['history_region']])
assert len(np.unique(ids,axis=0))==48
il=np.searchsorted(z['FLANGE_SOLID_element'],ids[:,0]);ip=ids[:,1]-1
assert np.array_equal(z['FLANGE_SOLID_element'][il],ids[:,0])
hs0=z['FLANGE_SOLID_gravity_S_MPa'][il,ip]
matched=np.stack([x[o*5:o*5+2100]+hs0 for x,o in zip(hs,offsets)])
v48=vm(matched)
rnapeaks=[]
def report(k,arr,tt,sites=None):
 assert arr.shape[:2]==(3,len(tt))
 ij=np.unravel_index(arr[2].argmax(),arr[2].shape)
 val=arr.reshape(3,-1).max(1);co=arr[(slice(None),)+ij]
 rnapeaks.append(dict(metric=k,E=val[0],W=val[1],WE=val[2],gain_larger_pct=100*(val[2]/max(val[:2])-1),WE_t_s=30+tt[ij[0]],site='RNA_160m' if sites is None else '%d/IP%d'%tuple(sites[ij[1]]),at_WE_E=co[0],at_WE_W=co[1]))
report('U_m',horiz(u),t);report('A_abs_mps2',horiz(acc),t);report('plate48_VM_MPa',v48,np.arange(2100)/20,ids)
save('native_history',rnapeaks)
np.savez_compressed('history_exact.npz',U=u,A_abs=acc,plate48=matched,ids=ids,t=t,plate_t=np.arange(2100)/20)
frame_rows=[];events=[];cuts=[];snap={};evidence=[]
regs=['FLANGE_SOLID','SSEG_01','CSEG_31','CSEG_17']
mask=geom['FLANGE_IP_RADIUS'].ravel()<2.35
ax=['in_VM','out_VM','S01_VM','C31_P1','C31_P3','C17_P3','PTmax','PTmin','PTsum','T158_U','T158_A','Base_dM','C31_dM','FL_dM','S01_dM','theta_lower','theta_upper']
for p in regs:
 gs=[load(d,p+'_G') for d in dirs]
 assert all(np.array_equal(gs[0],x) for x in gs)
 if p!='CSEG_17':assert np.allclose(gs[0]/1e6,z[p+'_gravity_S_MPa'],atol=1e-5)
 for what,unit in [('dS','Pa'),('dU','m')]:
  ar=[load(d,p+'_'+what) for d in dirs]
  if what=='dS':
   for r in mon.loc[mon.region==p].itertuples():
    ii=np.searchsorted(geom[p+'_elements'],r.element);assert geom[p+'_elements'][ii]==r.element
    deltas[r.index]=ar[0][:,ii,r.ip-1,:].astype(float)/1e6
  # Stream the absolute maximum and quadratic norm across all points. No scalar peak addition.
  tot=[0.,0.,0.,0];pre=0.
  for i in range(0,541,8):
   w,c=(np.asarray(y[i:i+8],float) for y in ar[1:])
   if i<120:pre=max(pre,float(abs(c-w).max()));continue
   dd=c-w-ar[0][i-120:i-120+8]
   tot=[max(tot[0],float(abs(dd).max())),max(tot[1],float(abs(c).max())),tot[2]+float(np.sum(dd**2)),tot[3]+dd.size]
  assert pre<1.e-6
  qc.append(dict(test=p+'_'+what+'_event',n=tot[3],unit=unit,max_difference=tot[0],reference_max=tot[1],normalized_max=tot[0]/tot[1],rms=np.sqrt(tot[2]/tot[3])))
check('pulse_E_119IP',deltas,mpts,'MPa')
for j,(d,tag,o) in enumerate(zip(dirs,tags,offsets)):
 reg=read(d,'region_stress_frames');assert len(reg)==(421+o)*36
 assert reg.loc[reg.region!='FLANGE_SOLID','E22_increment_absmax'].notna().all()
 pt=extra[j];ptv=pt['increment_MPa']+pt['base_MPa']
 assert np.max(abs(ptv.sum(1)*.00112-read(d,'PT_stress_frames').sum_axial_force_MN))<1.e-7
 base=read(d,'base_reactions');base=base[base.support_group=='ALL']
 ring=read(d,'ring_history');assert len(ring)==(o+421)*72
 top=ring[ring.ring=='R46_36_U'];assert abs(top.height_m.mean()-158)<.01
 rot=read(d,'joint_ring_differences')
 sec=read(d,'section_resultants');assert len(sec)==143*(421+o)
 for y in [base,top,sec[sec.cut=='CUT125']]:assert max(abs(y.t_s.to_numpy()[o:]-o/4-tf))<1e-5
 moments=lambda a:np.hypot(a.delta_Mx_Nm,a.delta_Mz_Nm).to_numpy()*1.e-6
 dm=[moments(v) for v in [base]+[sec[sec.cut==k] for k in ['CUT123','CUT125','CUT127']]]
 tilt=[np.hypot(a.dtheta_X_rad,a.dtheta_Z_rad).to_numpy()*1e3 for a in [rot[rot.pair==k] for k in ['C31U_to_FL_L','FL_U_to_S01L']]]
 topu=np.hypot(top.U1_rel_m,top.U3_rel_m).to_numpy()
 topa=np.hypot(top.A1_abs,top.A3_abs).to_numpy()
 gs={p:load(d,p+'_G') for p in regs}
 ds={p:load(d,p+'_dS') for p in regs}
 assert np.allclose(ds['FLANGE_SOLID'][:,il,ip]/1e6,hs[j][np.r_[np.arange(0,len(hs[j])-1,5),len(hs[j])-1]],atol=.0001)
 trials=[];locs=[]
 for l,t0 in enumerate(tf):
  i=o+l
  def stress(p):return (gs[p]+ds[p][i]).reshape(-1,6)/1e6
  a=vm(stress(regs[0]));b=vm(stress(regs[1]));c,h3=principal_extrema(stress(regs[2]));c17=principal_extrema(stress(regs[3]))[1]
  choice=[np.argmax(np.where(mask,a,-1)),np.argmax(np.where(~mask,a,-1)),b.argmax(),c.argmax(),h3.argmin(),c17.argmin(),ptv[i].argmax(),ptv[i].argmin()]
  vals=[v[k] for v,k in zip([a,a,b,c,h3,c17,ptv[i],ptv[i]],choice)]+[ptv[i].sum()*.00112,topu[i],topa[i]]+[v[i] for v in dm+tilt]
  assert len(vals)==len(ax) and np.isfinite(vals).all()
  locs.append(choice);trials.append(vals)
  frame_rows.append(dict(step=tag,frame=i,global_s=t0+30,event_s=t0,**dict(zip(ax,vals))))
 trials=np.array(trials)
 for k,label in enumerate(ax):
  col=trials[:,k];ii=int(col.argmin() if k in (4,5,7) else col.argmax());i=o+ii
  site={}
  if k<8:
   p=[regs[0],regs[0],regs[1],regs[2],regs[2],regs[3],'PT_36X15P2','PT_36X15P2'][k]
   ie,ip0=divmod(int(locs[ii][k]),8 if k<3 else 1)
   site.update(part=p,element=int(geom[p+'_elements'][ie]),ip=ip0+1)
   if p in regs[:3]:
    x,y,z0=z[p+'_ip_xyz_m'][ie,ip0];site.update(r_m=np.hypot(x,z0),height_m=y,deg=np.degrees(np.arctan2(z0,x))%360)
   if k in (6,7):site.update(deg=z['PT_angle_deg'][ie])
  events.append(dict(step=tag,key=label,value=col[ii],frame=i,global_s=tf[ii]+30,event_s=tf[ii],**site,**dict(zip(ax,trials[ii]))))
  if k<8 or k==9 or k==11:
   for r in sec.loc[(sec.frame==i)&(sec.part.isin(regs[:3]))].itertuples():
    cuts.append(dict(step=tag,key=label,global_s=tf[ii]+30,cut=r.cut,part=r.part,y_m=r.height_m,dN_MN=r.delta_Fy_N*1e-6,dMx_MNm=r.delta_Mx_Nm*1e-6,dMz_MNm=r.delta_Mz_Nm*1e-6,dM_MNm=np.hypot(r.delta_Mx_Nm,r.delta_Mz_Nm)*1e-6))
 ids0=np.unique([r['frame'] for r in events if r['step']==tag and r['key'] in ax[:8]+[ax[9],ax[11]]])
 assert len(ids0)>0
 keep=dict(frames=ids0,t_global_s=tf[ids0-o]+30,pt_labels=pt['element'],pt_total_MPa=ptv[ids0])
 for p in regs:
  keep[p+'_element']=geom[p+'_elements'];keep[p+'_node']=load(d,p+'_nodes')
  keep[p+'_dS_Pa']=ds[p][ids0];keep[p+'_dU_m']=load(d,p+'_dU')[ids0];keep[p+'_base_Pa']=gs[p]
 np.savez_compressed(d/'critical.npz',**keep)
 print(tag,'saved frames',ids0,flush=True)
save('native_frames',frame_rows);save('native_events',events);save('native_transmission',cuts)
save('native_qc',qc)
assert len(events)==51 and len(cuts)==330 and len(frame_rows)==1263
assert max(r['normalized_max'] for r in qc)<.001
for name in ['section_resultants','base_reactions','ring_history']:
 data=[]
 for o,d in zip(offsets,dirs):
  a=read(d,name)
  if name=='base_reactions':a=a.loc[a.support_group=='ALL']
  if name=='ring_history':columns=['U1_rel_m','U2_rel_m','U3_rel_m','theta_X_rad','theta_Z_rad']
  else:columns=[k for k in a if k.startswith('delta_')]
  data.append(a[columns].to_numpy().reshape(421+o,-1,len(columns)))
 for i,k in enumerate(columns):same_grid(name+'_'+k,[x[:,:,i] for x in data],120,k.split('_')[-1])
save('native_qc',qc)
print('Largest relative discrepancies',sorted([(r['normalized_max'],r['test']) for r in qc],reverse=True)[:5])
