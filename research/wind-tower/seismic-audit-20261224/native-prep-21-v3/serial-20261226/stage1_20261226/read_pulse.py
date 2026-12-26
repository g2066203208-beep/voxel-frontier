from odbAccess import openOdb
from pathlib import Path as P
import json,hashlib,re,os
import numpy as np
assert 'verified native pulse solve' in P('reviewed.out').read_text() and not P('run.lck').exists()
meta=json.loads(P('pulse_manifest.json').read_text())
assert hashlib.sha256(P('run.inp').read_bytes()).hexdigest()==meta['pulse_deck_sha256']
o=openOdb(path=os.path.abspath('run.odb'),readOnly=True)
keys=['S11','S22','S33','S12','S13','S23']
grid=np.arange(48001)*.005
def series(h,fields):
 a=np.array([h[k].data for k in fields])
 assert a.shape==(len(fields),48001,2) and np.isfinite(a).all() and np.max(abs(a[:,:,0]-grid))<2e-5
 return a[:,:,1]/100
try:
 counts=[]
 for axis in ['X','Z']:
  st=o.steps['PULSE_'+axis]
  assert abs(st.frames[-1].frameValue-240)<1e-5
  names=sorted([k for k in st.historyRegions.keys() if 'S11' in st.historyRegions[k].historyOutputs.keys()])
  tag=[]
  for n in names:
   match=re.search(r'Element (\S+)-1\.(\d+).*?Point (\d+)',n,re.I)
   assert match,n
   tag.append([match.group(1),int(match.group(2)),int(match.group(3))])
  assert len(tag)==119,(len(tag),tag[:2])
  if axis=='X':index=tag
  else:assert tag==index
  match=[h.historyOutputs for n,h in st.historyRegions.items() if 'U1' in h.historyOutputs.keys() and 'A1' in h.historyOutputs.keys()]
  assert len(match)==1
  u=series(match[0],['U1','U3','A1','A3'])
  assert np.max(abs(u[:,0]))<1.e-9
  np.save('rna_'+axis+'.npy',u)
  a=np.lib.format.open_memmap('stress_'+axis+'.npy',mode='w+',dtype='float32',shape=(len(names),6,48001))
  for i,n in enumerate(names):
   a[i]=series(st.historyRegions[n].historyOutputs,keys)/1.e6
   if i%20==0:print(axis,i,n,flush=True)
  assert np.max(abs(a[:,:,0]))<1e-8
  a.flush();del a
  counts.append(len(names))
 P('pulse_history.json').write_text(json.dumps(dict(keys=keys,ids=index,samples=len(grid),axes=['X','Z'],count=counts,units='U relative m, A relative m/s2, S increment MPa per discrete 1 m/s2 sample at t=dt'),indent=1))
finally:o.close()