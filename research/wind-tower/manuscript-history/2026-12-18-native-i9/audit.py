import hashlib,re,sys,json,difflib,os
from pathlib import Path as P
r=P(os.environ.get('R4_DIR','C:/MC/R57_FORMAL_STAGED_PT_V2/R57/runs/R57_WIND_600S_CURRENT_PILOT'))
o=P(os.environ.get('IR_DIR','C:/MC/IR52_1217'))
files=dict(W=next(r.glob('*R4_DT005.inp')),C=r/'R4_WIND600_EQ04/R4_WIND600_EQ04.inp',E=r/'R4_EQ04_ONLY/R4_EQ04_ONLY.inp',I=o/'native/R120/eq.inp')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for x in iter(lambda:f.read(4194304),b''):h.update(x)
 return h.hexdigest()
def clean(x):return [s.strip() for s in x.splitlines() if s.strip() and not s.startswith('**')]
def split(s):return re.split(r'(?im)(?=^\*(?:Amplitude,|Step,))',s)
if __name__=='__main__':
 allx={}
 for k,p in files.items():
  s=p.read_text();x=split(s);a={z.splitlines()[0]:hashlib.sha256('\n'.join(clean(z)).encode()).hexdigest() for z in x[1:-4]};allx[k]=(x[0],a,x[-4:]);print(k,sha(p),len(a),[l for l in clean(x[-1]) if 'EQ04' in l or 'Damping' in l or 'motion' in l.lower()][:10]);print(clean(x[-1])[:12])
 for k in 'CE':
  b,a,steps=allx[k];w,wa,ws=allx['W'];print(k,'amplitude differences',list(set(a)^set(wa))[:5],sum(a[key]!=wa[key] for key in a.keys()&wa.keys()),'model',clean(w)==clean(b),'steps',[clean(v)==clean(z) for v,z in zip(steps,ws)])
  if clean(w)!=clean(b):print(list(difflib.unified_diff(clean(w),clean(b),n=0))[:16])
  print(list(difflib.unified_diff(clean(ws[-1]),clean(steps[-1]),n=0))[:22])
