"""Read-only: abaqus python pulse_evidence.py path/to/pulse90_20261227"""
from odbAccess import openOdb
from pathlib import Path as P
import numpy as np
import sys,hashlib,json
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for y in iter(lambda:f.read(4194304),b''):h.update(y)
 return h.hexdigest()
d=P(sys.argv[1]).resolve();p=d/'run.odb'
qa=json.loads((d/'basis_review.json').read_text(encoding='utf-8-sig'))
assert qa['solve_complete']
files=['run.odb','run.inp','run.sta','run.msg','run.dat','basis90.npz','basis90_X.npz','basis90_Z.npz']
manifest={k:sha(d/k)for k in files}
for k in files[:5]:assert qa['sha256'][k]==manifest[k]
assert not p.with_suffix('.lck').exists()
o=openOdb(path=str(p),readOnly=True)
try:
 labels=['EIGFREQ','EIGVAL','GM','PF1','PF3','EM1','EM3','CD'];out={}
 ss=o.steps['MODAL_90'];assert len(ss.frames)==91
 h=ss.historyRegions['Assembly ASSEMBLY']
 for k in labels:
  vals=np.array(h.historyOutputs[k].data,float)
  assert np.array_equal(vals[:,0],np.arange(1,91))
  out[k]=vals[:,1]
 basis=np.load(str(d/'basis90.npz'),allow_pickle=False)
 sets=basis['rings']
 asm=o.rootAssembly;assert len(sets)==72
 meta=[]
 for nm in sets:
  nt=asm.nodeSets[str(nm)]
  assert len(nt.nodes)==1 and len(nt.instanceNames)==1
  ns=nt.nodes[0];ids=np.array([a.label for a in ns],int)
  meta.append((nt.instanceNames[0],ids,np.mean([a.coordinates[1] for a in ns])))
 assert abs(meta[65][2]-123.5)<.001
 out.update(y_m=np.r_[160.,np.array([x[-1]for x in meta])],tags=np.array(['RNA']+list(sets)))
 out['Umode']=np.empty((90,73,3),float)
 for j in range(90):
  fr=ss.frames[j+1]
  assert fr.mode==j+1
  field=fr.fieldOutputs['U']
  byinst={(x.instance.name if x.instance else '-'):x for x in field.bulkDataBlocks}
  assert len(byinst)==len(field.bulkDataBlocks)
  assert list(byinst['-'].nodeLabels)==[1]
  out['Umode'][j,0]=np.array(byinst['-'].data)[0]
  for i,(inst,ids,y)in enumerate(meta):
   blk=byinst[inst];row=np.searchsorted(blk.nodeLabels,ids)
   assert np.array_equal(np.asarray(blk.nodeLabels)[row],ids)
   out['Umode'][j,i+1]=np.asarray(blk.data,dtype=float)[row].mean(0)
 for j,k in enumerate('XZ'):
  pulse=np.load(str(d/('basis90_'+k+'.npz')),allow_pickle=False)
  h1=o.steps['PULSE_'+k].historyRegions['Assembly ASSEMBLY'].historyOutputs
  for key in ('GU','GA'):
   a=pulse[key]
   for m in range(90):
    seq=np.asarray(h1[key+str(m+1)].data)
    assert np.max(abs(seq[:,0]-.005*np.arange(len(seq))))<.00002
    assert np.array_equal(a[m],seq[:,1].astype('float32'))
  print('pulses checked',k,flush=True)
 print('ring difference',np.max(abs(out['Umode'][:,1:]-basis['U'])))
 assert np.max(abs(out['Umode'][:,1:]-basis['U']))<1.e-8 and np.max(abs(out['Umode'][:,0]-basis['RNA']))<1.e-8
 print('mode sets',len(sets),out['y_m'][-9:],out['PF1'][:5],out['EM1'][:5])
 print('first ring',out['Umode'][:2,-1])
finally:o.close()
assert sha(p)==manifest['run.odb']
np.savez_compressed('modal_pulse.npz',**out)
manifest.update({'modal_pulse.npz':sha(P('modal_pulse.npz'))})
P('modal_pulse.json').write_text(json.dumps(manifest,indent=1)+'\n',encoding='utf-8')
