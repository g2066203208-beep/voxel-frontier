"""Reproduce the 158 m tower screening study: python study.py R56_ALL_CASES_DELIVERY.zip"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import csv, io, json, re, sys, time, zipfile, hashlib
import numpy as np
from scipy.linalg import expm
from scipy.signal import lfilter,lsim
P=Path(__file__).resolve().parent
archive=Path(sys.argv[1])
pack=zipfile.ZipFile(archive)
m=np.load(P/'simple_modes.npz')
omega=2*np.pi*m['freq']; top=m['top'][:,[0,2]].astype(float)
gamma=np.loadtxt(P/'participation.txt')[:,[0,2]]
mass=2798843.
def digest(b):return hashlib.sha256(b).hexdigest()
def amps(raw):
 chunks=re.findall(rb'^\*Amplitude, name=([^,\r\n]+)[^\n]*\n([^*]+)',raw,re.I|re.M); out={}
 for key,chunk in chunks:
  vals=np.fromstring(b','.join(line.strip().rstrip(b',') for line in chunk.strip().splitlines()),sep=',').reshape(-1,2)
  assert np.isfinite(vals).all() and np.all(np.diff(vals[:,0])>0)
  out[key.decode()]=vals
 assert len(out)==len(chunks)
 return out
wind={};quake={};inputs=[];stations={}
for rec in json.loads(pack.read('R55_receipt.json'))['cases']:
 name=rec['case'];raw=pack.read(rec['archive']);assert digest(raw)==rec['sha256']
 z=zipfile.ZipFile(io.BytesIO(raw));data=z.read('wind_amplitudes.inc');assert digest(data)==rec['files']['wind_amplitudes.inc']
 a=amps(data); names=m['names'];t=a[names[0]][:,0];assert len(a)==150 and len(t)==12000 and all(np.array_equal(t,x[:,0]) for x in a.values())
 w=np.stack([a[k][:,1] for k in names]);net=np.zeros((2,len(t)))
 for i,k in enumerate(names):
  if k.endswith('_D1') or k=='R55_RNA_FZ':net[1]+=w[i]
  if k.endswith('_D3'):net[0]-=w[i]
  if k=='R55_RNA_FX':net[0]+=w[i]
 wind[name]=(t,m['coeff']@w,net);inputs.append((name,len(t),t[-1],digest(data)))
for r in json.loads(pack.read('R45_receipt.json'))['records']:
 k=r['id'];raw=pack.read(k+'_'+r['station']+'_amplitudes.inc');assert digest(raw)==r['amplitude_sha256']
 a=amps(raw);x,z=a['EQ_X_EAST_SI'],a['EQ_Z_MINUS_NORTH_SI'];assert len(x)==r['npts'] and np.array_equal(x[:,0],z[:,0]) and np.allclose(np.diff(x[:,0]),.005)
 quake[k]=(x[:,0],np.stack((x[:,1],z[:,1])));stations[k]=r['station'];inputs.append((k,len(x),x[-1,0],digest(raw)))
def csvout(name,rows):
 with (P/name).open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
def state(force,w,xi,dt):
 # Exact interval map for piecewise-linear forcing, evaluated via Cayley-Hamilton.
 G=np.array([[0,1,0,0],[-w*w,-2*xi*w,1,0],[0,0,0,1],[0,0,0,0]])
 E=expm(dt*G);T=E[:2,:2];b1=E[:2,3]/dt;b0=E[:2,2]-b1
 d=force[1:,None]*b1+force[:-1,None]*b0
 x=np.zeros((len(force),2))
 for j in (0,1):
  k=1-j;y=d[:,j].copy();y[1:]+=T[j,k]*d[:-1,k]-T[k,k]*d[:-1,j]
  x[1:,j]=lfilter([1],[1,-np.trace(T),np.linalg.det(T)],y)
 return x
def solve(key,xi,dt,orders):
 start=time.perf_counter();iswind=key in wind
 src=wind[key] if iswind else quake[key];t=np.arange(round(src[0][-1]/dt)+1)*dt
 ag=np.zeros((len(t),2));F=np.zeros_like(ag)
 if iswind:
  F=np.stack([np.interp(t,src[0],v) for v in src[2]],axis=1)
 else:ag=np.stack([np.interp(t,src[0],v) for v in src[1]],axis=1)
 # Columns: relative top displacement, absolute top acceleration, base reaction.
 y=np.column_stack((np.zeros_like(ag),ag,mass*ag-F));saved={}
 for j in range(max(orders)):
  p=np.interp(t,src[0],src[1][j]) if iswind else -(ag@gamma[j])
  x=state(p,omega[j],xi,dt);acc=p-omega[j]**2*x[:,0]-2*xi*omega[j]*x[:,1]
  y[:,:2]+=x[:,0,None]*top[j];y[:,2:4]+=acc[:,None]*top[j];y[:,4:]+=acc[:,None]*gamma[j]
  if j+1 in orders:saved[j+1]=y.copy()
 return saved,time.perf_counter()-start
def peaks(y):return np.max(np.linalg.norm(y.reshape(-1,3,2),axis=2),axis=0)
def join(w,e,s):
 y=w[:s+len(e)].copy();y[s:]+=e;return y
def record(meta,y):
 a,b,c=peaks(y);return dict(**meta,U_m=a,A_ms2=b,V_N=c)
dt=.005; orders=(10,20,30);rows=[];basecases=[];times=[];fine=[];diagnostics=[];spectra=[];seed={}
for xi in (.01,.02,.05):
 sols={}
 for k in [*wind,*quake]:
  sols[k],sec=solve(k,xi,dt,orders);times.append(sec)
  if xi==.01:
   y=sols[k][30];seed[k]=y
   if k in wind:
    basecases.append(record(dict(case=k+'_FULL'),y));basecases.append(record(dict(case=k+'_PILOT'),y[:4001]))
   else:basecases.append(record(dict(case=k),y))
 for n in orders:
  for w in sorted(wind):
   for e in sorted(quake):
    E=sols[e][n];W=sols[w][n]
    for onset in (15,30,60):
     start=time.perf_counter();s=round(onset/dt);y=join(W,E,s)
     meta=dict(wind=w,eq=e,modes=n,damping=xi,onset_s=onset)
     if n==30 and xi==.01 and onset==30:basecases.append(record(dict(case=w+'_'+e),y))
     post=peaks(y[s:]);only=peaks(W[s:len(y)]);shared=peaks(y[s:s+16000])
     rows.append(dict(**record(meta,y),postU=post[0],postA=post[1],postV=post[2],windU=only[0],windA=only[1],windV=only[2],commonU=shared[0],commonA=shared[1],commonV=shared[2]))
     times.append(time.perf_counter()-start)
 del sols
# Halve the evaluation interval without changing the sampled physical inputs.
for k in [*wind,*quake]:
 yy,sec=solve(k,.01,.0025,(30,));times.append(sec);q=yy[30];ref=seed[k]
 near=np.max(np.abs(q[::2]-ref),axis=0);sc=np.maximum(np.max(np.abs(ref),axis=0),1e-12)
 fine.append(dict(case=k,common_grid_max_normalized_error=np.max(near/sc),**{key:float(v) for key,v in zip(['U_peak_pct','A_peak_pct','V_peak_pct'],100*(peaks(q)/peaks(ref)-1))}))
for k,(t,ag) in quake.items():
 for period in (.2,.5,1,2,4,1/m['freq'][0],1/m['freq'][1],8):
  w=2*np.pi/period
  psa=[w*w*np.max(np.abs(state(-v,w,.05,dt)[:,0])) for v in ag]
  spectra.append(dict(record=k,station=stations[k],period_s=period,PSA_X_ms2=psa[0],PSA_Z_ms2=psa[1],PGA_X_ms2=max(abs(ag[0])),PGA_Z_ms2=max(abs(ag[1]))))
refs=np.load(P/'detail_reference.npz');rb=np.load(P/'reference_base.npz');cur=seed['NTM'];plotdata={}
for col,(file,key) in enumerate([(refs,'U1'),(refs,'U3'),(refs,'A1'),(refs,'A3'),(rb,'X'),(rb,'Z')]):
 if key not in file:continue
 ts,val=file[key].T;ts,idx=np.unique(ts[::-1],return_index=True);val=val[::-1][idx];v=np.interp(ts,np.arange(len(cur))*dt,cur[:,col]);ref=max(abs(val))
 diagnostics.append(dict(quantity=['Ux','Uz','Ax','Az','Vx','Vz'][col],end_s=ts[-1],reference=ref,modal=max(abs(v)),peak_error_pct=100*(max(abs(v))/ref-1),rms_error_over_reference_peak_pct=100*np.sqrt(np.trapz((v-val)**2,ts)/(ts[-1]-ts[0]))/ref))
 plotdata[key]=np.stack((ts,val,v))
np.savez(P/'validation_curves.npz',**plotdata)
csvout('screen.csv',rows);csvout('baseline.csv',basecases);csvout('step_test.csv',fine);csvout('reference_test.csv',diagnostics);csvout('spectra.csv',spectra)
# Independent first-order-hold solver from SciPy on a nontrivial seismic input.
t,a=quake['EQ05'];u=a[0,:2001];w=omega[0];x=state(u,w,.01,dt)
_,comp,_=lsim(([[0,1],[-w*w,-.02*w]],[[0],[1]],np.eye(2),[[0],[0]]),U=u,T=t[:len(u)])
oracle=float(np.max(abs(x-comp))/np.max(abs(comp)));assert oracle<1e-7
(P/'receipt.json').write_text(json.dumps(dict(sourceSHA256=digest(archive.read_bytes()),inputs=inputs,primary=25,sensitivity=len(rows),reference_cases=len(diagnostics),effective_mass_pct={n:(100*np.sum(gamma[:n]**2,axis=0)/mass).tolist() for n in orders},oracle_error=oracle,max_component_seconds=max(times),wall_case_bound_seconds=3*max(times),assumed_damping=[.01,.02,.05],step=dt),indent=2),encoding='utf8')
# Recover incremental base bending demand by global angular momentum balance.
# Moment reference: ground origin (0,0,0). No gravity-equilibrium offset in these outputs.
r55=json.loads(pack.read('R55_receipt.json'));rp=np.array(r55['reference_point_m']);rot=np.loadtxt(P/'participation.txt')[:,[3,5]]
cy=84.36589 # R57_PT_RETRY.dat: LOCATION OF THE CENTER OF MASS OF THE MODEL, Y [m]
msrc={}
for rec in r55['cases']:
 k=rec['case'];f=zipfile.ZipFile(io.BytesIO(pack.read(rec['archive'])));am=amps(f.read('wind_amplitudes.inc'))
 loc={}
 for row in csv.DictReader(io.StringIO(f.read('node_map.csv').decode())):
  loc[row['assembly_set']]=float(row['Y_m'])
 mx=rp[1]*am['R55_RNA_FZ'][:,1]+am['R55_RNA_MX'][:,1];mz=-rp[1]*am['R55_RNA_FX'][:,1]+am['R55_RNA_MZ'][:,1]
 assert rp[0]==rp[2]==0
 for ring,h in loc.items():
  mx+=h*am[ring+'_D1'][:,1];mz+=h*am[ring+'_D3'][:,1]
 msrc[k]=np.stack((mx,mz))
def moment_case(k):
 src=wind[k] if k in wind else quake[k];t=np.arange(round(src[0][-1]/dt)+1)*dt
 if k in wind:y=-np.stack([np.interp(t,src[0],v) for v in msrc[k]],axis=1)
 else:y=mass*cy*np.column_stack((src[1][1],-src[1][0]))
 for j in range(30):
  p=np.interp(t,src[0],src[1][j]) if k in wind else -(src[1].T@gamma[j])
  x=state(p,omega[j],.01,dt);y+=(p-omega[j]**2*x[:,0]-.02*omega[j]*x[:,1])[:,None]*rot[j]
 return y
def mrow(k,y):return dict(case=k,M_resultant_MNm=np.max(np.linalg.norm(y,axis=1))/1e6,Mx_MNm=max(abs(y[:,0]))/1e6,Mz_MNm=max(abs(y[:,1]))/1e6)
mom={k:moment_case(k) for k in [*wind,*quake]};mr=[]
for k,y in mom.items():
 if k in wind:mr.extend([mrow(k+'_FULL',y),mrow(k+'_PILOT',y[:4001])])
 else:mr.append(mrow(k,y))
for w in wind:
 for e in quake:mr.append(mrow(w+'_'+e,join(mom[w],mom[e],6000)))
csvout('base_moment.csv',mr)
vm=[]
for j,k in enumerate(['MX','MZ']):
 t,r=rb[k].T;r=r-r[0];v=np.interp(t,np.arange(len(mom['NTM']))*dt,mom['NTM'][:,j])
 vm.append(dict(axis=k,ODB_dynamic_peak_MNm=max(abs(r))/1e6,modal_dynamic_peak_MNm=max(abs(v))/1e6,peak_error_pct=100*(max(abs(v))/max(abs(r))-1)))
csvout('moment_reference.csv',vm)
# Independently integrate the simultaneous generalized forces of three control cases.
checks=[]
for w,e in [('1ETM','EQ05'),('1ETM','EQ04'),('NTM','EQ04')]:
 tic=time.perf_counter();ey=quake[e][1];ag=np.pad(ey,((0,0),(6000,0))).T;t=np.arange(len(ag))*dt
 yy=np.column_stack((np.zeros_like(ag),ag));refy=join(seed[w],seed[e],6000)
 for j,om in enumerate(omega):
  p=np.interp(t,wind[w][0],wind[w][1][j])-ag@gamma[j]
  _,x,_=lsim(([[0,1],[-om**2,-.02*om]],[[0],[1]],np.eye(2),[[0],[0]]),U=p,T=t)
  yy[:,:2]+=x[:,0,None]*top[j];yy[:,2:]+=(p-om**2*x[:,0]-.02*om*x[:,1])[:,None]*top[j]
 err=np.max(np.abs(yy-refy[:,:4]),axis=0)/np.max(abs(yy),axis=0)
 checks.append(dict(case=w+'_'+e,end_s=t[-1],max_relative_error=max(err),wall_s=time.perf_counter()-tic))
assert max(x['max_relative_error'] for x in checks)<1e-7
csvout('independent_controls.csv',checks)
