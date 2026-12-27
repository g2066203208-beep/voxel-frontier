"""Abaqus Python, read-only extraction of 90-mode comparison. Requires sibling operating_20261226."""
from pathlib import Path as P
import sys,json,re,numpy as np
from odbAccess import openOdb
sys.path.insert(0,str(P('../operating_20261226').resolve()))
from read_operating import read_field,element_array,at_nodes,fsha
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.lck').exists()
info=json.loads(P('mode_review.json').read_text())
assert info['solve_complete'] and fsha('run.inp')==info['sha256']['run.inp'] and fsha('run.odb')==info['sha256']['run.odb']
ref=P('../NEW21_I8R_R05_A100/geometry')
geo=json.loads((ref/'geometry.json').read_text());g=np.load(ref/'geometry.npz')
regs=geo['regions']; rr=geo['rings']; parts=['CSEG_31','SSEG_01','PT_36X15P2'];fl='FLANGE_SOLID'
obs=sorted(rr);high=['R46_33_L','R46_33_U','R46_36_U'];assert len(obs)==72
el=np.array([4849,4992,6082,6114,6546,6756])
fullset=np.array([f'{e}.{k}' for e in el for k in range(1,9)])
def elem(f,key,which):
 use=parts+([fl] if key=='S' else [])
 d=read_field(f,key,set(regs[p]['instance'] for p in use),'element')
 out={p:element_array(d,regs[p],g[p+'_elements']) for p in parts}
 if key=='S':
  ids,v=d[regs[fl]['instance']]
  sel=np.isin(ids[:,0],el)
  assert np.array_equal(ids[sel,0],np.repeat(el,8)) and np.array_equal(ids[sel,1],np.tile(np.arange(1,9),6))
  if which=='d':assert len(ids)==48
  out[fl]=v[sel]
 return out
def reactions(f):
 rf=read_field(f,'RF',set(i['instance'] for i in geo['supports'].values()),'node')
 result=np.zeros(6)
 for j,i in geo['supports'].items():
  k='SUP'+j;v=at_nodes(rf,i['instance'],g[k+'_ids']);result+=np.r_[v.sum(0),np.cross(g[k+'_xyz'],v).sum(0)]
 return result
def rings(f,key):
 data=read_field(f,key,set(r['instance'] for r in rr.values()),'node')
 return np.stack([at_nodes(data,rr[r]['instance'],g[r+'_ids']).mean(0) for r in obs])
def series(h,n):
 a=np.asarray([h[key].data for key in ['U1','U3','A1','A3']])
 assert a.shape==(4,n,2) and np.max(abs(a[:,:,0]-np.arange(n)*.005))<1.5e-5
 return a[:,:,1].T
db=openOdb('run.odb',readOnly=True)
try:
 names=list(db.steps.keys())
 assert names==['PT_BALANCE','Gravity','MODAL_90','E_D05','W_114','WE_114_D05']
 st=db.steps['MODAL_90'];modes=[f.frequency for f in st.frames if f.mode>0];assert len(modes)==90
 initial={'freq':modes,'rings':obs,'el_ip':fullset,'high':high}
 for step in names[:2]:
  f=db.steps[step].frames[-1];assert abs(f.frameValue-1)<1.e-6
  for k,v in elem(f,'S','g').items():initial[step+'_'+k]=v
  initial[step+'_RF']=reactions(f)
  p=read_field(f,'PEEQ',{regs[fl]['instance']},'element')
  initial[step+'_PEEQ']=element_array(p,regs[fl],g[fl+'_elements'])
 np.savez_compressed('initial90.npz',**initial)
 print('BASE OK',modes[:4],modes[-1],flush=True)
 for name in names[3:]:
  st=db.steps[name];n=21000 if name=='E_D05' else 27000
  NF=len(st.frames);assert NF==1+n//50
  result={'RNA':series(st.historyRegions['Node ASSEMBLY.1'].historyOutputs,n)}
  for r in high:
   v=np.zeros((n,4));ids=g[r+'_ids'];assert len(ids)==24
   for node in ids:
    key='Node %s.%d'%(rr[r]['instance'],node)
    v+=series(st.historyRegions[key].historyOutputs,n)
   result[r]=v/len(ids)
  h=np.zeros((48,n//10+1,6),'f4')
  for j,lab in enumerate(fullset):
   e,i=lab.split('.');key='Element FLANGE_SOLID-1.%s Int Point %s'%(e,i)
   ho=st.historyRegions[key].historyOutputs
   a=np.asarray([ho['S'+k].data for k in ['11','22','33','12','13','23']])
   assert np.max(abs(a[:,:,0]-np.r_[np.arange(n//10)*.05,(n-1)*.005]))<1.5e-5
   h[j]=a[:,:,1].T
  result['plate48']=h
  for p in parts:
   for k in ['S','E']:result[p+'_d'+k]=np.empty((NF,)+initial['Gravity_'+p].shape,'f4')
  for k,shape in [('U',(NF,72,3)),('A',(NF,72,3)),('RF',(NF,6)),('t',(NF,))]:result[k]=np.empty(shape,'f8')
  for ix,f in enumerate(st.frames):
   expected=min(ix*.25,(n-1)*.005);assert abs(f.frameValue-expected)<1.5e-5
   result['t'][ix]=expected
   result['RF'][ix]=reactions(f)
   for v in ['U','A']:result[v][ix]=rings(f,v)
   for k in ['S','E']:
    d=elem(f,k,'d')
    if k=='S':assert np.array_equal(d[fl],h[:,ix*5])
    for p in parts:result[p+'_d'+k][ix]=d[p]
   for k in high:
    hh=result[k][min(ix*50,n-1)]
    assert np.max(abs(result['U'][ix,obs.index(k),[0,2]]-hh[:2]))<1e-5
    assert np.max(abs(result['A'][ix,obs.index(k),[0,2]]-hh[2:]))<1e-4
  assert all(np.isfinite(x).all() for x in result.values())
  np.savez_compressed(name+'.npz',**result)
  print('VERIFIED',name,n,NF,'signed field/history agreement',NF*48*6,flush=True)
 print('READ_OK_90',flush=True)
finally:db.close()
