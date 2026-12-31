"""Independently check pulse-superposition & modal projections at each original ring peak.
Run: python -B modal_peaks.py path/to/NEW21_pilot_20261226
Requires the existing input_manifest63.csv and local archives. No solver.
"""
import csv,sys,io,re,json,hashlib
from pathlib import Path as P
import numpy as np
from scipy import fft
root=P(sys.argv[1]);p=root/'pulse90_20261227';d=root/'mode90_20261227';pack=root/'package'
def csvin(f):
 with f.open(encoding='utf-8-sig')as fp:return list(csv.DictReader(fp))
def write(n,rows):
 with open(n,'w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tab(n):return json.loads(P(n).read_text(encoding='utf-8-sig'))
read1=tab('modal_pulse.json');read2=tab('modal_rings.json')
for k in ['basis90.npz','basis90_X.npz','basis90_Z.npz']:assert sha(p/k)==read1[k]
for n,j in [('modal_pulse.npz',read1),('modal_rings.npz',read2)]:assert sha(P(n))==j[n]
raw=np.load(p/'basis90.npz',allow_pickle=False)
m=np.load('modal_pulse.npz',allow_pickle=False);sep=np.load('modal_rings.npz',allow_pickle=False)
phi=m['Umode'][:,:,[0,2]];tags=list(m['tags']);heights=m['y_m']
assert np.array_equal(m['tags'],sep['tags']) and np.max(abs(m['EIGFREQ']-sep['EIGFREQ']))<.0001
# Use each job's own basis. Mode signs and nearly degenerate modes can differ between extractions.
assert np.max(abs(raw['U']-m['Umode'][:,1:]))<1e-8
tags4=['RNA','R46_33_L','R46_33_U','R46_36_U']
Y=[tags.index(k)for k in tags4]
t=[dict(np.load(p/('basis90_'+k+'.npz'),allow_pickle=False))for k in 'XZ']
sources=csvin(pack/'input_manifest63.csv')
assert len(sources)==len({r['case_id']for r in sources})==63
def input_pair(r):
 b=(pack/r['input_file']).read_bytes()
 assert hashlib.sha256(b).hexdigest()==r['input_sha256'] and r['status']=='HOLD_RESEARCH_CANDIDATE'
 parts=b.decode('ascii').strip().split('*Amplitude, name=PE_')
 vals=[]
 assert len(parts)==3 and not parts[0]
 for k,part in zip('XZ',parts[1:]):
  head,body=part.strip().split('\n',1);assert head.startswith(k+',')
  a=np.loadtxt(io.StringIO(body),delimiter=',')
  assert len(a)==int(r['npts']) and np.max(abs(a[:,0]-np.arange(len(a))*.005))<1.e-10
  vals.append(a[:,1])
 z=np.stack(vals,axis=-1);assert np.all(z[0]==0)
 return z
def conv(g,key):
 n=len(g);nf=fft.next_fast_len(2*n-1)
 s=fft.rfft(g.T,nf,axis=-1)
 z=sum(fft.rfft(t[j][key][:,1:n+1].astype(float),nf,axis=-1)*s[j]for j in range(2))
 u=fft.irfft(z,nf,axis=-1)[:,:n]/100.
 assert np.max(abs(u[:,0]))<1.e-10
 u[:,0]=0.
 return u
qa=[];change=[]
def discrepancy(typ,step,x,y,unit):
 assert y.shape==x.shape
 delta=x-y;absdiff=np.max(abs(delta));rel=absdiff/np.max(abs(y));nrm=np.linalg.norm(delta.ravel())/np.linalg.norm(y.ravel())
 qa.append(dict(test=typ,output=step,N=x.size,unit=unit,max_abs=absdiff,relative_Linf=rel,relative_L2=nrm))
 return rel
def check_full_field():
 X=np.load('modal_nodes_local.npz');q=X['phi'].astype(float).reshape(90,-1).T
 assert np.max(abs(np.stack([X['phi'][:,X['ring']==k,:].astype(float).mean(1)for k in range(73)],axis=1)-sep['Umode']))<1.e-12
 vt=np.linalg.svd(q,full_matrices=False);u,s,v=vt
 w={}
 for k in ['E_D05','W_114','WE_114_D05']:
  x=np.load('modal_'+k+'_local.npz')
  w[k]={}
  store=np.load(d/(k+'.npz'))
  for key,unit in [('U','m'),('A','m/s2')]:
   a=x[key].astype(float);w[k][key]=a[(0 if k=='E_D05'else 120):].reshape(421,-1)
   avg=np.stack([a[:,X['ring']==i].mean(axis=1)for i in range(1,73)],axis=1)
   assert discrepancy('raw_node_means',k+'_'+key,avg,store[key],unit)<.00001
 for key,unit in [('U','m'),('A','m/s2')]:
  E=w['E_D05'][key];W=w['W_114'][key];WE=w['WE_114_D05'][key]
  assert discrepancy('raw_3265nodes_WE_minus_W',key,WE-W,E,unit)<.00001
  for rcond in [1.e-4,1.e-6,1.e-7,1.e-10]:
   rank=int((s>=rcond*s[0]).sum());coef=v[:rank].T@((u[:,:rank].T@E.T)/s[:rank,None])
   change.append(dict(variable=key,cutoff=rcond,rank=rank,condition=s[0]/s[-1],
        relative_L2=np.linalg.norm(q@coef-E.T)/np.linalg.norm(E),max_abs_mode1=np.max(abs(coef[0])),max_abs_mode6=np.max(abs(coef[5]))))
 write('modal_condition.csv',change)
check_full_field()
# Same time step, phase, ring coordinates and native basis. Two distinct load cases for D05.
local=np.load('modal_response_local.npz')
assert np.max(abs(local['base']-input_pair(next(r for r in sources if r['case_id']=='NEW21_I7D_D05'))))<1e-12
inp=local['base'];step=local['step_frame']
for key,label,unit,sl in [('GU','U','m',slice(0,2)),('GA','A','m/s2',slice(2,4))]:
 q=conv(inp,key)
 n=np.einsum('aij,at->tij',phi[:,Y],q,optimize=True)
 all_nodes=np.einsum('aij,at->tij',phi[:,1:],q[:,step],optimize=True)
 assert discrepancy('pulse_to_E_D05_full_history',label,n,local['E_D05'][:,:,sl],unit)<1e-5
 assert discrepancy('pulse_to_E_D05_field_72',label,all_nodes,local[label],unit)<1e-5
 assert discrepancy('pulse_to_WE_minus_W_history',label,n,(local['WE_114_D05']-local['W_114'])[:,:,sl],unit)<1e-5
 print('CHECK',label,qa[-3:],flush=True)
write('modal_crosscheck.csv',qa)

prior=csvin(p/'peak72.csv');bands=csvin(p/'bands_at_peak.csv')
highest=[];proj=[];ranked=[];coarse=[]
for main in sorted([r for r in sources if r['scenario'].startswith('I8')],key=lambda r:r['record_id']):
 record=main['record_id'];g=input_pair(main);n=len(g)
 trio=[r for r in sources if r['record_id']==record]
 assert len(trio)==3
 for r in trio:
  factor=float(r['scale'])/float(main['scale'])
  assert factor>0 and np.max(abs(input_pair(r)-factor*g))<2e-10
 for key,metric in [('GU','U'),('GA','Aabs')]:
  mg=conv(g,key);ground=g if key=='GA'else np.zeros_like(g)
  # Independent search using all 72 rings. Retain the time and horizontal direction of each resultant.
  val=np.einsum('aij,at->tij',phi[:,1:],mg,optimize=True);val+=ground[:,None,:]
  norm=np.hypot(val[:,:,0],val[:,:,1])
  k,j=np.unravel_index(norm.argmax(),norm.shape);site=tags[j+1];mag=float(norm[k,j])
  vec=val[k,j];direction=vec/mag
  for r in trio:
   old=next(a for a in prior if a['case_id']==r['case_id'] and a['metric']==metric)
   factor=float(r['scale'])/float(main['scale'])
   assert old['ring']==site and abs(float(old['t_s'])-k*.005)<1.e-6 and abs(float(old['all72_90'])-factor*mag)<1e-7
   highest.append(dict(case_id=r['case_id'],record=record,metric=metric,site=site,height_m=heights[j+1],time_s=k*.005,peak=factor*mag,
    X=factor*vec[0],Z=factor*vec[1],relative_to_8=factor,archive_peak=float(old['all72_90']),input_sha256=r['input_sha256']))
  # At the same site and time, direct finite convolution must match FFT-based evaluation.
  assert k>0
  direct=sum(t[axis][key][:,1:k+1].astype(float)@g[k:0:-1,axis]/100 for axis in range(2))
  assert np.max(abs(direct-mg[:,k]))<2e-8
  comp=np.vstack((ground[k],phi[:,j+1]*direct[:,None]))
  c=100*(comp@direction)/mag
  assert abs(sum(c)-100)<1.e-7
  for a in bands:
   if (a['record'],a['metric'])!=(record,metric):continue
   x=a['mode_band']
   v=c[0]if x=='ground'else sum(c[int(x.split('-')[0]):int(x.split('-')[1])+1])
   assert abs(v-float(a['signed_pct']))<1e-6,(record,metric,x,v,a['signed_pct'])
  for h in range(len(c)):
   proj.append(dict(case_8=main['case_id'],record=record,metric=metric,site=site,y_m=heights[j+1],t_s=k*.005,peak=mag,
     mode=h,f_Hz=m['EIGFREQ'][h-1] if h else '',X=comp[h,0],Z=comp[h,1],signed_pct=c[h]))
  order=np.argsort(-c[1:])+1
  ranked.append(dict(record=record,metric=metric,site=site,y_m=heights[j+1],t_s=k*.005,peak_I8=mag,mode_1_2_pct=c[1:3].sum(),mode_1_4_pct=c[1:5].sum(),
   mode_1_10_pct=c[1:11].sum(),mode_11_20_pct=c[11:21].sum(),mode_21_30_pct=c[21:31].sum(),
   mode_31_90_pct=c[31:].sum(),ground_pct=c[0],top_1=int(order[0]),projection_1_pct=c[order[0]],top_2=int(order[1]),
   projection_2_pct=c[order[1]],top_3=int(order[2]),projection_3_pct=c[order[2]],min_pct=float(c[1:].min()),sum_pct=c.sum()))
  if record=='D05':
   # Show direct 7-degree case, with the actual reference point at the all-ring peak.
   r=next(s for s in trio if s['case_id']=='NEW21_I7D_D05')
   factor=float(r['scale'])/float(main['scale']);assert abs(factor-.5)<1.e-12
   h=tags4.index(site);ref=local['E_D05'][:,h]
   a=ref[:,:2] if key=='GU'else ref[:,2:]+local['base']
   assert np.linalg.norm(a,axis=1).argmax()==k and np.max(abs(a[k]-vec*factor))<1e-6
   print('D05',metric,site,k*.005,mag*factor,'dominant',[(int(h),round(float(c[h]),2))for h in order[:6]],flush=True)
  del mg,val,norm
 assert len([r for r in proj if r['record']==record])==182
 print('complete',record,n,flush=True)
assert len(proj)==3822 and len(highest)==126 and len(ranked)==42 and len(bands)==378
write('modal_control.csv',highest);write('modal_projection.csv',proj);write('modal_summary.csv',ranked)
print('PASS',len(highest),len(ranked),len(proj))
