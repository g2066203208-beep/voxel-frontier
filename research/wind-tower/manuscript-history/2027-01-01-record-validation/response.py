"""Impulse convolution, native checks and model-specific generalized coordinates. SI units.
Run: python response.py A90   or   python response.py B90 AW90
"""
from pathlib import Path as P
import sys,json,hashlib,re,io,csv,os
import numpy as np
from scipy import fft
def csvout(p,rows):
 if len(rows)==0:return
 with P(p).open('w',encoding='utf-8',newline='')as f:
  w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
  w.writeheader();w.writerows(rows)
def readcsv(p):
 with P(p).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def filehash(p):
 h=hashlib.sha256()
 with P(p).open('rb')as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,indent=1,ensure_ascii=True,allow_nan=False)+'\n',encoding='utf-8')
def js(p):return json.loads(P(p).read_text(encoding='utf-8-sig'))
pack=P(os.getenv('WT_RECORDS','../../I8R/NEW21_pilot_20261226/package'))
rows=readcsv(pack/'input_manifest63.csv')
assert len(rows)==len({q['case_id'] for q in rows})==63
db={r['scenario'][1]+r['record_id']:r for r in rows}
records=sorted(r['record_id']for r in rows if r['scenario'].startswith('I8'))
assert len(records)==21
def src_event(key):return db[key]['source_record'].split('.')[0]
def record(key):
 r=db[key]
 t=(pack/r['input_file']).read_bytes()
 assert hashlib.sha256(t).hexdigest()==r['input_sha256'] and r['status']=='HOLD_RESEARCH_CANDIDATE'
 a=t.decode('ascii').strip().split('*Amplitude, name=PE_')
 assert len(a)==3 and not a[0]
 v=[]
 for part,ax in zip(a[1:],'XZ'):
  h,b=part.strip().split('\n',1)
  assert h.startswith(ax+',')
  seq=np.loadtxt(io.StringIO(b),delimiter=',')
  assert len(seq)==int(r['npts']) and np.max(abs(seq[:,0]-.005*np.arange(len(seq))))<1.e-10
  v.append(seq[:,1])
 g=np.stack(v,axis=1)
 assert np.max(abs(g[0]))==0 and len(g)<=48000
 return g
def check_records():
 out=[]
 for k in records:
  ref=record('8'+k)
  for n in ['6','7','8']:
   r=db[n+k];g=record(n+k)
   a=float(r['target_instrument_PGA_mps2'])/float(db['8'+k]['target_instrument_PGA_mps2'])
   err=float(np.max(abs(g-ref*a)))
   assert err<1.e-8 and src_event(n+k)==src_event('8'+k) and g.shape==ref.shape
   out.append(dict(record=k,event=src_event(n+k),scenario=r['scenario'],target=float(r['target_instrument_PGA_mps2']),factor_to_I8=a,max_difference_mps2=err,points=len(g),input_sha256=r['input_sha256']))
 csvout('records.csv',out)
 print('63 pairs, distinct source events',len(set(a['event']for a in out)),max(a['max_difference_mps2']for a in out),flush=True)
def sliceidx(ns,k):return slice(ns[k]['start'],ns[k]['stop'])
def fields(code):
 d=P(code+'_extract')
 return d,dict(np.load(d/'geom.npz',allow_pickle=False)),js(d/'receipt.json')['regions'],np.load(d/'modal_S.npy',mmap_mode='r')
def history(d,name,kind):
 return np.load(P(d)/(name+'_'+kind+'.npy'),mmap_mode='r')
def conv(d,g,key='GU'):
 n=len(g);nf=fft.next_fast_len(2*n-1)
 ft=fft.rfft(g.T,nf,axis=-1)
 out=0
 for j,k in enumerate(['PX','PZ']):
  base=history(d,k,key)[:,1:n+1]
  x=fft.rfft(base.astype(float),nf,axis=-1)
  out=out+x*ft[j]
 z=fft.irfft(out,nf,axis=-1)[:,:n]/100.
 assert np.max(abs(z[:,0]))<1e-7
 z[:,0]=0.
 return np.ascontiguousarray(z)
def vm(x):
 a,b,c,h,k,l=np.moveaxis(np.asarray(x),-1,0)
 return np.sqrt(.5*((a-b)**2+(a-c)**2+(b-c)**2)+3*(h*h+k*k+l*l))
def first(x):
 a,b,c,h,k,l=np.moveaxis(np.asarray(x),-1,0)
 m=(a+b+c)/3;ra=a-m;rb=b-m;rc=c-m
 p=np.sqrt((ra**2+rb**2+rc**2+2*(h**2+k**2+l**2))/6)
 det=ra*rb*rc+2*h*k*l-ra*l*l-rb*k*k-rc*h*h
 f=np.divide(det,2*p*p*p,out=np.zeros_like(det),where=p>1.e-16)
 return m+2*p*np.cos(np.arccos(np.clip(f,-1.,1.))/3)
def audit(code):
 d,geom,ns,S=fields(code);hdr=js(d/'receipt.json')
 if code!='A90':assert js(code+'_run.json')['passed']
 zero=geom['Gravity'].astype(float)
 def judge(label,x,y,unit):
  err=np.asarray(x,dtype=float)-y
  assert x.shape==y.shape and np.isfinite(err).all()
  vals=dict(code=code,step=step,quantity=label,unit=unit,n=x.size,absmax=float(abs(err).max()),refmax=float(abs(y).max()),relLinf=float(abs(err).max()/max(abs(y).max(),1.e-30)),relL2=float(np.sqrt(np.sum(err*err)/max(np.sum(np.asarray(y,dtype=float)**2),1e-30))))
  res.append(vals);print(step,label,'L2 %.4g'%vals['relL2'],'max err %.6g'%vals['absmax'],unit,flush=True)
 res=[];checks=[]
 for step,details in hdr['steps'].items():
  qa=dict(np.load(d/(step+'_qa.npz'),allow_pickle=False))
  u=history(d,step,'GU');g=history(d,step,'GA')
  assert u.shape==g.shape==(90,details['increments']+1)
  judge('RNA U',geom['U'][:,0,[0,2]].T@u,qa['RNA'][:2],'m')
  judge('RNA A relative',geom['U'][:,0,[0,2]].T@g,qa['RNA'][2:],'m/s2')
  if step in ['PX','PZ']:continue
  if step=='ER02' or step=='W25D07':
   pair=record('8R02'if step=='ER02'else'7D07')
   for k,x in [('GU',u),('GA',g)]:
    if code=='AW90':
     assert js('alignment.json')['passed']
     z=np.linalg.solve(np.load('AW_to_A.npy'),conv(P('A90_extract'),pair,k))
    else:z=conv(d,pair,k)
    pred=z
    if step=='W25D07':
     pred=history(d,'W25',k)[:,:x.shape[1]].astype(float);pred[:,6000:]+=z
    judge(k+' convolution',pred,x,'modal')
    # Relative error for seismic increment alone, guard against domination by wind.
    if step=='W25D07':judge(k+' seismic alone',z,x[:,6000:].astype(float)-history(d,'W25',k)[:,6000:x.shape[1]].astype(float),'modal')
    if k=='GU':u_recon=pred
   tags=qa['tags'];pts=qa['at']
   amp=S[:,tags,:].astype(float).reshape(90,-1)
   def mon(q):return (q[:,pts].T@amp).reshape(-1,len(tags),6).transpose(1,0,2)
   hist=qa['history']
   judge('monitor S via GU',mon(u)*1.e-6,hist*1.e-6,'MPa')
   test=mon(u_recon)
   judge('monitor S via convolution',test*1.e-6,hist*1.e-6,'MPa')
   vals=zero[tags,None,:];af=vm(vals+test);bf=vm(vals+hist)
   judge('monitor total Mises',af*1.e-6,bf*1.e-6,'MPa')
   for key in ('F','C31','S01'):
    sub=(tags>=ns[key]['start'])&(tags<ns[key]['stop'])
    nonlin=first if key=='C31'else vm
    v1=nonlin(vals[sub]+test[sub])*1.e-6;v2=nonlin(vals[sub]+hist[sub])*1.e-6
    checks.append(dict(code=code,step=step,group=key,quantity='S1'if key=='C31'else'VM',ip=int(sum(sub)),frames=len(pts),max_native=float(v2.max()),max_rebuilt=float(v1.max()),max_abs_error=float(abs(v1-v2).max()),t_native=float(pts[v2.max(axis=0).argmax()]*.005),t_rebuilt=float(pts[v1.max(axis=0).argmax()]*.005)))
  else:u_recon=u
  idx=qa['fieldticks'];A=np.load(d/(step+'_field.npy'),mmap_mode='r')
  # Stream along spatial blocks, not time, to keep peak memory bounded.
  errmax=0.;norm=0.;ref=0.;peak=0.;absq=0.;npts=0
  for start in range(0,len(zero),4096):
   a=slice(start,start+4096)
   b=S[:,a,:].astype(float).reshape(90,-1)
   mat=(u_recon[:,idx].T@b).reshape(len(idx),-1,6)
   orig=A[:,a].astype(float)
   diff=mat-orig
   assert np.isfinite(diff).all()
   errmax=max(errmax,float(abs(diff).max()));peak=max(peak,float(abs(orig).max()))
   norm+=float(np.sum(diff*diff));ref+=float(np.sum(orig*orig));npts+=int(orig.size)
   e=vm(mat+zero[a]);q=vm(orig+zero[a])
   absq=max(absq,float(abs(e-q).max()))
  res.append(dict(code=code,step=step,quantity='S all saved fields via convolution' if step in ['ER02','W25D07'] else 'S all saved fields via GU',unit='MPa',n=npts,absmax=1.e-6*errmax,refmax=1.e-6*peak,relLinf=errmax/peak,relL2=float(np.sqrt(norm/ref))))
  print(step,'full field L2',np.sqrt(norm/ref),'peak Mises error',absq*1.e-6,flush=True)
  hdr['steps'][step]['max_Mises_error_MPa']=absq*1.e-6
 csvout(code+'_qa.csv',res);csvout(code+'_monitors.csv',checks)
 ok=max(r['relL2']for r in res)<1.e-3
 dump(code+'_quality.json',dict(steps=hdr['steps'],max_relative_error_L2=max(r['relL2']for r in res),ok=ok))
 assert ok
if __name__=='__main__':
 check_records()
 for case in sys.argv[1:]:audit(case)
