"""Abaqus Python read-only modal basis and checked modal histories."""
from pathlib import Path as P
import os,sys,json,re,numpy as np
from odbAccess import openOdb
sys.path.insert(0,str(P('../operating_20261226').resolve()))
from read_operating import read_field,at_nodes,fsha
r=json.loads(P('basis_review.json').read_text())
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.lck').exists()
assert r['solve_complete'] and all(fsha(n)==r['sha256'][n] for n in ['run.inp','run.odb'])
path=P('../NEW21_I8R_R05_A100/geometry')
geo=json.loads((path/'geometry.json').read_text())
g=np.load(path/'geometry.npz')
rr=geo['rings'];obs=sorted(rr)
i0=json.loads(P('../stage1_20261226/pulse_history.json').read_text())
ids=i0['ids'];assert len(ids)==119
plate=[i for i,x in enumerate(ids) if x[0]=='FLANGE_SOLID' and x[1] in [4849,4992,6082,6114,6546,6756]]
assert len(plate)==48
u=[];s=[];freq=[];ref=[]
db=openOdb('run.odb',readOnly=True)
try:
 names=list(db.steps.keys())
 assert names==['PT_BALANCE','Gravity','MODAL_90','PULSE_X','PULSE_Z']
 st=db.steps['MODAL_90'];assert len(st.frames)==91
 for j in range(1,91):
  f=st.frames[j];assert f.mode==j
  freq.append(f.frequency)
  ud=read_field(f,'U',set(r['instance'] for r in rr.values()),'node')
  u.append([at_nodes(ud,rr[k]['instance'],g[k+'_ids']).mean(0) for k in obs])
  key=[v for v in f.fieldOutputs['U'].bulkDataBlocks if not v.instance or v.instance.name=='ASSEMBLY']
  assert len(key)==1 and len(key[0].nodeLabels)==1 and key[0].nodeLabels[0]==1
  ref.append(key[0].data[0].copy())
  sd=read_field(f,'S',{k+'-1' for k,_,_ in ids},'element')
  by={(k[:-2],int(e),int(i)):q for k,(labels,values) in sd.items() for (e,i),q in zip(labels,values)}
  assert len(by)==119
  s.append([by[tuple(x)] for x in ids])
 np.savez_compressed('basis90.npz',Hz=freq,U=u,rings=obs,xyz=[g[k+'_xyz'].mean(0) for k in obs],RNA=ref,S_Pa=s,plate=plate)
 print('90 shape sets: 72 rings, 119 S and RNA U',flush=True)
 def mat(h,keys,dt):
  grid=np.arange(round(240/dt)+1)*dt
  z=np.empty((len(keys),len(grid)),'f4')
  for j,k in enumerate(keys):
   a=np.asarray(h[k].data)
   assert a.shape==(len(grid),2) and np.max(abs(a[:,0]-grid))<2.e-5
   z[j]=a[:,1]
  return z
 for ax in 'XZ':
  hl=db.steps['PULSE_'+ax].historyRegions
  h=hl['Assembly ASSEMBLY'].historyOutputs
  p={}
  for k in ['GU','GA']:
   p[k]=mat(h,[k+str(j) for j in range(1,91)],.005)
   print(ax,k,'read',flush=True)
  p['direct']=mat(hl['Node ASSEMBLY.1'].historyOutputs,['U1','U3','A1','A3'],.005)
  p['stress']=np.array([mat(hl['Element FLANGE_SOLID-1.%d Int Point %d'%tuple(ids[i][1:])].historyOutputs,i0['keys'],.05) for i in plate])
  assert all(np.isfinite(k).all() for k in p.values())
  np.savez_compressed('basis90_'+ax+'.npz',**p)
  print('verified',ax,flush=True)
 print('READ_OK_90_basis',flush=True)
finally:db.close()