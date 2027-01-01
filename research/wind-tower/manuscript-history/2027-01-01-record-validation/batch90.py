"""Run deterministic matched windows. Never starts the solver. One npz per window,
then CSV and compressed arrays with model, period, phase and physical locations.
Use python batch90.py A90 E ; python batch90.py A90 W11 W25 W50
"""
from search90 import *
from sections90 import Profile
import gc
kmain=['Ct','Cc','C22','S','Fi','Fo','F','Ct4','S2','Fi6','Fo6','F6','Fo7','F7']
winds=['W11','W25','W50']
def definition(key):
 a=key.split('_');w=a[0];on=0;e='';v='';name='';event=''
 if w=='E':e=a[1];cat='E';w=''
 elif len(a)==1:cat='W'
 elif a[1]=='prefix':cat='prefix';on=int(a[2])
 elif a[1]=='ref':cat='ref';on=int(a[2]);v=a[3]
 else:cat='WE';on=int(a[1]);e=a[2]
 if e:v=e[1:]
 if e:event=src_event(e);name=db[e]['scenario']
 return dict(key=key,category=cat,wind=w,eq=e,record=v,event=event,scenario=name,deg=int(e[0]) if e else 0,shift_s=on,start_s=on if cat in ('ref','WE') else 0,n=int(db['8'+v]['npts'])if v else on*200+1 if cat=='prefix' else 119991)
def keys(gp):
 order=['R02','D07','D05']+[k for k in records if k not in ('R02','D07','D05')]
 if gp=='E':
  for k in order:
   for intensity in ('8','7','6'):yield 'E_'+intensity+k
 else:
  assert gp in winds
  for k in order:
   for on in (30,300):
    yield gp+'_ref_'+str(on)+'_'+k
    for intensity in ('8','7','6'):yield gp+'_'+str(on)+'_'+intensity+k
  for on in (30,300):yield gp+'_prefix_'+str(on)
  yield gp
def wind(code,w,acc=True):
 h='AW90'if code=='A90'else code
 if not w:return (0.,0.)
 assert js(h+'_quality.json')['ok']
 d=P(h+'_extract')
 def load(name):
  a=history(d,w,name)
  if h=='AW90':
   T=np.load('AW_to_A.npy')
   if np.array_equal(T,np.eye(90)):return a
   return T@a.astype(float)
  return a
 return load('GU'),load('GA') if acc else 0.
class Inputs:
 def __init__(self,codes,acc):
  self.codes=codes;self.acc=acc;self.k='';self.w='';self.eq={};self.wd={}
 def get(self,meta):
  w=meta['wind'];v=meta['record'];e=meta['eq'];n=meta['n'];a=meta['start_s']*200
  if w!=self.w:
   self.wd.clear();self.w=w
   if w:self.wd={c:wind(c,w,self.acc) for c in self.codes}
  if e and v!=self.k:
   self.k=v;self.eq.clear()
   self.base=record('8'+v)
   for c in self.codes:
    d=P(c+'_extract')
    self.eq[c]=conv(d,self.base),conv(d,self.base,'GA')if self.acc else 0.
  r=float(db[e]['target_instrument_PGA_mps2'])/float(db['8'+v]['target_instrument_PGA_mps2'])if e else 0
  ground=self.base*r if e else 0
  out={}
  for c in self.codes:
   def comp(i):
    u=np.array(self.wd[c][i][:,a:a+n],dtype=float,order='C',copy=True)if w else 0.
    if e:u+=self.eq[c][i]*r
    assert u.shape==(90,n) and np.isfinite(u).all()
    return u
   out[c]=comp(0),comp(1)if self.acc else 0.
  return out,ground
def calc(model,b,gp):
 code=model.code;pool=Inputs([code],True)
 folder=P(code+'_history');folder.mkdir(exist_ok=True)
 total=list(keys(gp));start=time.perf_counter()
 assert len(set(total))==len(total)==(63 if gp=='E' else 171)
 for it,key in enumerate(total):
  dst=folder/(key+'.npz')
  if dst.exists():
   with np.load(dst,allow_pickle=False)as z:assert z['local'].shape==(len(kmain),3,3)and z['case'].item()==key and z['code'].item()==code
   continue
  s=time.perf_counter();meta=definition(key)
  args,g=pool.get(meta)
  q,qa=args[code]
  resp,stats=model.examine(q)
  profile=b.examine(q,qa,g)
  caps=np.stack([model.caps[k]for k in kmain])
  val=np.array([resp[k]for k in kmain])
  cut=np.array([stats.get(k,[0]*4)for k in kmain])
  assert val.shape==(len(kmain),3,3) and np.isfinite(val).all()
  for x in profile.values():assert np.isfinite(x).all()and(x[:,1]>=0).all()and(x[:,1]<meta['n']).all()
  temp=dst.with_suffix('.work')
  with temp.open('wb')as f:np.savez_compressed(f,local=val,cut=cut,upper=caps,case=key,code=code,**profile)
  with np.load(temp,allow_pickle=False)as z:assert np.array_equal(z['local'],val)
  temp.rename(dst)
  print(code,gp,it+1,len(total),key,'Ct.S.Fi.Fo',np.round(val[[0,3,4,5],2,0],5).tolist(),round(time.perf_counter()-s,2),'cumulative',round(time.perf_counter()-start),flush=True)
  del q,qa,args,profile
 print(code,gp,'completed',len(total),'elapsed',round(time.perf_counter()-start,1),flush=True)
def summary(code,gps):
 folder=P(code+'_history')
 allk=[k for gp in gps for k in keys(gp)];assert len(set(allk))==len(allk)
 d,g,ns,S=fields(code)
 from sections90 import stress_positions
 xyz,_=stress_positions(code,g)
 short=[];tab=[];proof=[];data={};lookup=readcsv(code+'_sections.csv')
 group='all' if len(gps)==4 else ''.join(gps)
 for key in allk:
  dest=folder/(key+'.npz')
  with np.load(dest,allow_pickle=False)as z:entry=dict(z)
  assert entry.pop('code').item()==code and entry.pop('case').item()==key
  if 'upper' not in entry:
   entry['upper']=np.load(P(code+'_bounds')/(key+'.npy'))
  assert entry['upper'].shape==(len(kmain),2) and np.min(entry['upper']-entry['local'][:,2,0,None])>=0
  meta=definition(key);start=meta['start_s'];base=dict(model=code,**meta)
  proof.append(dict(**base,sha256=filehash(dest)))
  for k,v in entry.items():data.setdefault(k,[]).append(v)
  row=base.copy()
  for j,k in enumerate(kmain):
   part='F' if k.startswith('F')else 'S01' if k.startswith('S')else 'C31'
   nip=ns[part]['nip']
   for h,freq in enumerate((50,10,1)):
    peak,t,ii=entry['local'][j,h];i=int(ii);t=int(t)
    assert 0<=t<meta['n'] and (t%freq==0 or t==meta['n']-1)
    x,y,z=xyz[part][i];sec=start+.005*t
    tab.append(dict(model=code,key=key,quantity=k,dt_s=.005*freq,peak_MPa=peak,upper_MPa=entry['upper'][j,h] if h<2 else peak+GUARD,absolute_s=sec,tick=t,part=part,element=i//nip+1,ip=i%nip+1,offset0=i,x_m=x,y_m=y,z_m=z,theta_deg=np.degrees(np.arctan2(z,x))%360,r_m=np.hypot(z,x)))
    if freq==1:row[k]=peak;row[k+'_s']=sec;row[k+'_ip0']=i
  for label,k,j in [('top_U_m','U',72),('top_A_mps2','A',72),('RNA_U_m','U',0),('RNA_A_mps2','A',0),('turn_109_123_rad','R',0),('turn_112_rad','R',1),('M_0455','M',0),('M_C','M',123),('M_F','M',146),('M_S','M',130),('PT_MN','Pt',0),('PTmin_MN','Pt',1)]:
   row[label]=entry[k][j,0];row[label+'_s']=start+.005*entry[k][j,1]
  for label,k,b,end,low in [('Umax_m','U',1,73,False),('Amax_mps2','A',1,73,False),('Mmax_MNm','M',0,146,False),('Pmax_MPa','Pmax',0,36,False),('Pmin_MPa','Pmin',0,36,True)]:
   seg=entry[k][b:end,0];j=b+int(seg.argmin()if low else seg.argmax())
   row[label]=entry[k][j,0];row[label+'_s']=start+.005*entry[k][j,1]
   row[label+'_id']=j
   if k in ('U','A'):row[label+'_h']=g['ring_h'][j-1]
   if k=='M':row[label+'_h']=float(lookup[j]['y_m'])
  short.append(row)
 name=code+'_'+group
 csvout(name+'_cases.csv',short);csvout(name+'_peaks.csv',tab);csvout(name+'_ledger.csv',proof)
 np.savez_compressed(name+'_profiles.npz',keys=allk,labels=kmain,**{k:np.stack(v)for k,v in data.items()})
 print('collected',name,len(short),len(tab),flush=True)
if __name__=='__main__':
 code=sys.argv[1];gps=sys.argv[2:]
 if gps==['collect']:summary(code,['E',*winds])
 elif gps[0]=='read':summary(code,gps[1:])
 else:
  model=Target(code);b=Profile(model)
  for gp in gps:calc(model,b,gp)
  summary(code,gps)
