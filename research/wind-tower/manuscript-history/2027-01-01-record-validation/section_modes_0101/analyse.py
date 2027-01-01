"""A priori modal ranking for transition moment. Takes only modal inputs; no Abaqus run.
From the historical validation root: python section_modes_0101/analyse.py A90 B90 S90 T90.
No input record is fitted. Units m, s, MN m. Optional WT_RECORDS path.
"""
import csv,os,hashlib,sys,json,io,math,time,gzip
from pathlib import Path as P
import numpy as np
out=P(__file__).resolve().parent
base=P(os.environ.get('WT_RECORDS','../../I8R/NEW21_pilot_20261226/package'))
def H(p):
 a=hashlib.sha256()
 with P(p).open('rb')as fp:
  for block in iter(lambda:fp.read(1<<20),b''):a.update(block)
 return a.hexdigest()
def rows(p):
 with open(p,encoding='utf-8-sig')as fp:return list(csv.DictReader(fp))
def csvout(n,v):
 with (out/n).open('w',encoding='utf8',newline='')as fp:
  w=csv.DictWriter(fp,list(v[0]),lineterminator='\n');w.writeheader();w.writerows(v)
def loadrec(r):
 raw=(base/r['input_file']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==r['input_sha256']
 assert r['status']=='HOLD_RESEARCH_CANDIDATE'
 parts=raw.decode('ascii').strip().split('*Amplitude, name=PE_')
 assert len(parts)==3 and not parts[0]
 a=[]
 for part,j in zip(parts[1:],'XZ'):
  h,t=part.strip().split('\n',1);assert h.startswith(j+',')
  v=np.loadtxt(io.StringIO(t),delimiter=',')
  assert len(v)==int(r['npts']) and np.max(np.abs(v[:,0]-.005*np.arange(len(v))))<1.e-10
  a.append(v[:,1])
 z=np.stack(a)
 assert len(z)==2 and np.max(abs(z[:,0]))==0
 return z
def seismic(h,G):
 n=G.shape[1];nf=1<<(2*n-2).bit_length()
 # Source impulses have magnitude 100. Slice starts after frame zero.
 ft=np.fft.rfft(G,nf,axis=1)
 q=0.
 for j in range(2):
  x=np.asarray(h[j][:,1:n+1],float)
  q=q+np.fft.rfft(x,nf,axis=1)*ft[j]
 a=np.ascontiguousarray(np.fft.irfft(q,nf,axis=1)[:,:n]/100.)
 assert np.max(abs(a[:,0]))<1.e-7;a[:,0]=0.
 return a
def modal(code,g,op):
 f=g['EIGFREQ'];e=g['EIGVAL'];gamma=np.c_[g['PF1'],g['PF3']]
 GM=g['GM'];em=g['EM1']+g['EM3'];mm=op['M'][:,146,1:];u=op['U'][:,-1]
 assert f.shape==(90,) and len(e)==90 and np.max(abs(e/(2*np.pi*f)**2-1))<2.e-7
 assert np.max(abs(np.sum(gamma**2,1)*GM-em))/max(em)<2.e-7 and np.min(np.diff(f))>=0
 tab=[]
 # Eigenvalue rather than rounded frequency used in the denominator.
 blocks=-mm[:,:,None]*gamma[:,None,:]/e[:,None,None]
 for i in range(90):
  tab.append(dict(model=code,mode=i+1,f_Hz=f[i],omega_squared=e[i],GM=GM[i],PF1=gamma[i,0],PF3=gamma[i,1],effective_mass_xz=em[i],
   M1=mm[i,0],M2=mm[i,1],U1=u[i,0],U2=u[i,1],single_gain=np.linalg.norm(blocks[i])))
 csvout(code+'_modes.csv',tab)
 groups=[]
 for j in range(30,90):
  if j>30 and (f[j]-f[j-1])/f[j-1]<=1e-5:groups[-1].append(j)
  else:groups.append([j])
 scores=dict(frequency=[-f[v[0]]for v in groups],mass=[em[v].sum()for v in groups],section=[np.linalg.norm(blocks[v].sum(0))for v in groups])
 orders={}
 rr=[]
 for key,sc in scores.items():
  order=[groups[i]for i in sorted(range(len(groups)),key=lambda j:(-sc[j],j))]
  orders[key]=order
  cnt=30
  for idx,block in enumerate(order):
   cnt+=len(block)
   rr.append(dict(model=code,rule=key,addition=idx+1,modes=' '.join(str(v+1)for v in block),count=cnt,
    mass_kg=em[block].sum(),gain=np.linalg.norm(blocks[block].sum(0)),f_min=f[block].min(),f_max=f[block].max()))
  assert cnt==90
 csvout(code+'_ranking.csv',rr)
 return mm,u,orders
def peak2(x):
 h=np.square(x).sum(0);j=int(h.argmax())
 return math.sqrt(h[j]),j
def evaluate(Q,M,U,order,meta,ref,wide):
 n=Q.shape[1]
 assert n==int(meta['n'])
 # Independent endpoint readback from the published 90/30 modal comparisons.
 t0=int(meta['start_s'])
 true=M.T@Q
 norm2=np.square(true).sum(0);pk_at=int(np.argmax(norm2));pk=math.sqrt(norm2[pk_at]);ss=norm2.sum()
 head=M[:30].T@Q[:30];p30,j30=peak2(head)
 u,jU=peak2(U.T@Q)
 assert abs(pk-float(ref['MF']))<2.e-6 and abs(float(ref['MF_time'])-(t0+pk_at*.005))<2.e-6,(meta['key'],pk,float(ref['MF']),t0+pk_at*.005,float(ref['MF_time']))
 assert abs(p30-float(ref['MF_30']))<2.e-6 and abs(u-float(ref['topU']))<2.e-7
 info=dict(model=meta['model'],key=meta['key'],kind=meta['category'],wind=meta['wind'],record=meta['record'],event=meta['event'],intensity=meta['deg'],shift_s=meta['shift_s'],n=n,
  p90=pk,t90=t0+pk_at*.005,u90=u,tU=t0+jU*.005,ref_abs_error=abs(pk-float(ref['MF'])),ref_abs_error30=abs(p30-float(ref['MF_30'])),U_abs_error=abs(u-float(ref['topU'])))
 mX=np.ascontiguousarray(M[30:,0,None]*Q[30:]);mZ=np.ascontiguousarray(M[30:,1,None]*Q[30:])
 # Compact evaluation for all admissible prefixes. No group split across a repeated frequency.
 arr=np.full((3,61,4),np.nan)
 buf=np.empty_like(true);sq=np.empty(n,float)
 for irule,(rule,blocks)in enumerate(order.items()):
  yr=head.copy();added=0;keep=list(range(30))
  for ig,block in enumerate([[]]+blocks):
   for k in block:
    yr[0]+=mX[k-30];yr[1]+=mZ[k-30]
   keep+=block
   added+=len(block)
   np.square(yr,out=buf);np.add(buf[0],buf[1],out=sq)
   j=int(sq.argmax());v=math.sqrt(sq[j])
   np.subtract(yr,true,out=buf);np.square(buf,out=buf)
   rms=100*math.sqrt(buf.sum()/ss)
   loss=100*(1.-math.sqrt(norm2[j])/pk)
   arr[irule,added]=[100*(pk-v)/pk,rms,loss,j]
   if (ig==0 and irule==0)or added==2:
    key='first30' if ig==0 else rule
    u1,ju=peak2(U[keep].T@Q[keep])
    fn=true[:,pk_at]/pk
    incr=(yr[:,pk_at]-head[:,pk_at])@fn
    proj30=head[:,pk_at]@fn
    alt=yr[:,pk_at]@fn
    assert abs(pk-v-((pk-alt)-(v-alt)))<1e-8
    wide.append(dict(**info,rule=key,k=30+added,pred_peak=v,pred_t_s=t0+j*.005,signed_pct=100*(pk-v)/pk,abs_pct=100*abs(pk-v)/pk,L2_pct=rms,loss_pct=loss,U_signed_pct=100*(u-u1)/u,
     at_reduced_peak90=math.sqrt(norm2[j]),at_true_peak_pred_projection=alt,first30_projection=proj30,extra_projection=incr,remaining_projection=pk-alt,timing_direction_gap=v-alt,
     Mx90=true[0,pk_at],Mz90=true[1,pk_at],Mx_pred_at90=yr[0,pk_at],Mz_pred_at90=yr[1,pk_at]))
  assert (abs(arr[irule,-1,:3])<1e-8).all()
 return info,arr
def run(code,small=False):
 t=time.perf_counter();files={}
 def file(p):
  p=P(p);files[p.as_posix()]=H(p);return p
 def load(p):
  return np.load(file(p),mmap_mode='r')
 cfg={r['scenario'][1]+r['record_id']:r for r in rows(base/'input_manifest63.csv')}
 assert len(cfg)==63
 qa={r['key']:r for r in rows(file('evidence_jan01/modal_records.csv'))if r['model']==code}
 case={r['key']:r for r in rows(file(code+'_all_cases.csv'))if r['key']in qa}
 assert len(qa)==len(case)==528
 d=P(code+'_extract');op=load(code+'_operators.npz')
 g=load(d/'geom.npz')
 M,U,order=modal(code,g,op)
 h=[load(d/(ax+'_GU.npy'))for ax in ('PX','PZ')]
 tw='AW90' if code=='A90'else code
 assert json.loads(file(tw+'_quality.json').read_text())['ok']
 wd={};outtab=[];ext=[];short=[]
 for j in ('W11','W25','W50'):
  q=load(tw+'_extract/'+j+'_GU.npy')
  if code=='A90':
   assert json.loads(file('alignment.json').read_text())['passed']
   q=load('AW_to_A.npy')@q.astype(float)
  wd[j]=q
 def one(key,Q):
  rec,bins=evaluate(Q,M,U,order,case[key],qa[key],short)
  assert len(short)%4==0
  outtab.append(rec);ext.append(bins)
 for w in wd:one(w,np.ascontiguousarray(wd[w],dtype=float))
 a=sorted(k[1:]for k in cfg if k[0]=='8')
 if small:a=['D05']
 record_hash={}
 for idx,k in enumerate(a):
  root=cfg['8'+k];gt=loadrec(root);refq=seismic(h,gt)
  one('E_8'+k,refq)
  for deg in ['6','7','8']:
   e=deg+k;rr=cfg[e];ratio=float(rr['target_instrument_PGA_mps2'])/float(root['target_instrument_PGA_mps2'])
   assert np.max(abs(loadrec(rr)-gt*ratio))<1.e-8
   record_hash[e]=rr['input_sha256']
   for w in wd:
    for shift in (30,300):
     key=w+'_'+str(shift)+'_'+e
     i=shift*200;z=np.array(wd[w][:,i:i+gt.shape[1]],dtype=float,order='C',copy=True)
     z+=refq*ratio;one(key,z)
  if (idx+1)%4==0:print(code,idx+1,'of',len(a),round(time.perf_counter()-t,1),'s',flush=True)
 if small:
  print([(r['rule'],round(r['signed_pct'],5))for r in short if r['key']=='W50_30_8D05'])
  return
 assert len(outtab)==402 and len(short)==4*402 and len(record_hash)==63
 csvout(code+'_windows.csv',outtab);csvout(code+'_fixed.csv',short)
 arr=np.stack(ext)
 np.savez_compressed(out/(code+'_sweep.npz'),stats=arr,keys=np.array([r['key']for r in outtab]),metrics=np.array(['signed_pct','L2_pct','missed_peak_pct','peak_sample']),rules=np.array(list(order)))
 (out/(code+'_input.json')).write_text(json.dumps(dict(sources=files,records=record_hash,model=code,clock=0.005,sha_program=H(P(__file__))),indent=1)+'\n')
 print(code,len(outtab),len(short),arr.shape,'max ref diff',max(q['ref_abs_error'] for q in outtab),'run time',time.perf_counter()-t,flush=True)
if __name__=='__main__':
 for code in sys.argv[1:]:
  if code!='test':run(code,'test'in sys.argv)
