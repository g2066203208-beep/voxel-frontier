"""Check the independent inputs and all saved components. Keep time origins explicit."""
from pathlib import Path as P
import sys,re,hashlib,json,numpy as np
from series import older,native,csvout,zones,principal,vm,sigma,site
def sha(b):return hashlib.sha256(b).hexdigest()
def audit_input(p):
 b=p.read_bytes()
 def step(n):
  j=b.index(b'*Step, name='+n+b',');return b[j:b.index(b'*Restart, write',j)]
 e=step(b'E_D05');w=step(b'W_114');we=step(b'WE_114_D05')
 assert w.count(b'*Cload, op=NEW')==150 and e.count(b'*Base Motion')==2
 assert we==w.replace(b'W_114',b'WE_114_D05')+e[e.index(b'*Base Motion'):].replace(b'PE_',b'CE_')
 assert all(x.count(b'*Modal Dynamic, CONTINUE=NO')==1 for x in [e,w,we])
 a=b.index(b'*Amplitude');g=b.index(b'*Step, name=PT_BALANCE')
 for ch in [b'X',b'Z']:
  def table(prefix):
   marker=b'*Amplitude, name='+prefix+ch+b', time=STEP TIME\n'
   start=b.index(marker)+len(marker)
   return b[start:b.index(b'*',start)].strip().splitlines()
  aa=table(b'PE_');bb=table(b'CE_')
  assert len(aa)==21000 and len(bb)==21001 and float(bb[0].split(b',')[1])==0
  for j,(r,s) in enumerate(zip(aa,bb[1:],strict=True)):
   x,y=r.split(b',');u,v=s.split(b',');assert y==v and abs(float(u)-float(x)-30)<1.e-9 and abs(float(x)-j*.005)<1.e-9
 return dict(amplitude_block=sha(b[a:g]),loading=[sha(z)for z in [w,e,we]],wind_channels=w.count(b'*Cload, op=NEW'),earthquake_channels=2,shift_s=30,identical_shift_samples_each=21000,continuation=False)
def check(root):
 prior=root/'I8R/NEW21_pilot_20261226/operating_20261226/run.inp'
 before=audit_input(prior);after=audit_input(P('G324/run.inp'))
 assert before==after
 P('load_alignment.json').write_text(json.dumps(after,indent=2)+'\n')
 rows=[];events=[];compare=[]
 for tag in ('original','modified'):
  W,E,C=[older(root,'G324',s) if tag=='original' else native('G324_data',s) for s in ('W','E','WE')]
  assert np.max(abs(W.t-C.t))<.00002 and np.max(abs(C.t[120:]-E.t-30.))<.00002
  idx=zones(C)
  for k in ['C','S','P','F']:
   assert np.array_equal(W.g[k],C.g[k]) and np.array_equal(E.g[k],C.g[k])
   peak=-1.;maxstep=0.;norm=0.;n=0;pre=0.;v2=0.;vmax=0.
   for j in range(0,421,20):
    end=min(j+20,421)
    c=np.array(C.delta[k][120+j:120+end],float)
    d=c-np.array(W.delta[k][120+j:120+end],float)-np.array(E.delta[k][j:end],float)
    p=np.unravel_index(np.argmax(abs(d)),d.shape);dt=abs(d[p])
    if dt>peak:peak=dt;frame=j+p[0];pos=p[1];comp=p[2]
    norm+=np.sum(d*d);v2+=np.sum(c*c);vmax=max(vmax,np.max(abs(c)));n+=d.size
   for j in range(0,120,20):
    pre=max(pre,np.max(abs(np.array(C.delta[k][j:j+20],float)-np.array(W.delta[k][j:j+20],float))))
   stride={'F':8,'S':8,'C':1,'P':1}[k]
   rows.append(dict(model=tag,part=k,components_checked=n,maximum_abs_residual_Pa=peak,maximum_abs_Pa=vmax,rel_L2=np.sqrt(norm/v2),rms_Pa=np.sqrt(norm/n),prior_to_quake_max_Pa=pre,at_s=round(float(C.t[120+frame]),3),element=pos//stride+1,ip=pos%stride+1,component=['S11','S22','S33','S12','S13','S23'][comp]))
   print(tag,k,n,'abs Pa',round(peak,6),'L2',np.sqrt(norm/v2),'pre',pre,flush=True)
  for k in ['C31','inner','outer','S01','strand']:
   kind={'C31':'C','inner':'F','outer':'F','S01':'S','strand':'P'}[k]
   def invariant(u):
    if k=='C31':return principal(u)[...,2]
    if k=='strand':return u[...,0]
    return vm(u)
   ids=idx[k] if k in idx else np.arange(len(C.g[kind]))
   # Use a fixed point in the original or modified model at the time of its own combined regional maximum.
   import csv
   with P('G324_WE_clock.csv').open() as f:tab=list(csv.DictReader(f))[120:]
   field=k+('_A' if tag=='original' else '_B')
   i=120+int(np.argmax([float(v[field]) for v in tab]))
   y=sigma(C,kind,i);j=int(ids[invariant(y[ids]).argmax()])
   w=W.delta[kind][i,j].astype(float)*1.e-6;e=E.delta[kind][i-120,j].astype(float)*1.e-6
   g=C.g[kind][j]*1.e-6;z=y[j]
   stride={'F':8,'S':8,'C':1,'P':1}[kind]
   info=dict(model=tag,metric=k,t_combined_s=round(float(C.t[i]),3),t_EQ_s=round(float(E.t[i-120]),3),element=j//stride+1,ip=j%stride+1)
   events.append(dict(**info,gravity=invariant(g),wind_at_same_ip=invariant(g+w),quake_at_same_ip=invariant(g+e),direct=invariant(z),reconstructed=invariant(g+w+e),error=invariant(z)-invariant(g+w+e)))
   for name,b in [('G',g),('W',w),('E',e),('WE_total',z)]:
    compare.append(dict(**info,source=name,**{k1:(b[i1] if i1<len(b) else '') for i1,k1 in enumerate(['S11','S22','S33','S12','S13','S23'])}))
 csvout('tensor_residuals',rows);csvout('same_point_components',compare);csvout('same_point_peaks',events)
if __name__=='__main__':check(P(sys.argv[1]).resolve())
