"""Read-only Abaqus 2025 extraction of all three independent N100 perturbations."""
from pathlib import Path as P
import os,sys,io,json,numpy as np
from odbAccess import openOdb
pilot=P('../operating_20261226')
sys.path.insert(0,str(pilot.resolve()))
from read_operating import read_field,element_array,at_nodes,fsha
assert __debug__ and P.cwd().drive.upper()=='D:'
levels=3;src=P('.');out=P('.')
info=json.loads(P('mat_input.json').read_text())
assert fsha(src/'run.inp')==info['input_sha256'] and not (src/'run.lck').exists()
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (src/'run.sta').read_text()
assert 'Abaqus JOB run COMPLETED' in (src/'solve.log').read_text(errors='ignore')
path=P('../NEW21_I8R_R05_A100/geometry')
geo=json.loads((path/'geometry.json').read_text())
g=np.load(path/'geometry.npz')
regs=geo['regions'];plate='FLANGE_SOLID';pt='PT_36X15P2';cc='CSEG_31';ss='SSEG_01'
regs[plate]['elements']=levels*2304
parts=[plate,pt,cc,ss,'CSEG_01','CSEG_17']
def inst(p):return regs[p]['instance']
def labels(p):return np.arange(1,levels*2304+1) if p==plate else g[p+'_elements']
def field(f,key,parts):
 d=read_field(f,key,set(inst(p) for p in parts),'element')
 return {p:element_array(d,regs[p],labels(p)) for p in parts}
def base(f):
 rf=read_field(f,'RF',set(rr['instance'] for rr in geo['supports'].values()),'node')
 return sum(at_nodes(rf,rr['instance'],g['SUP'+j+'_ids']).sum(0) for j,rr in geo['supports'].items())
db=openOdb(path=str(src/'run.odb'),readOnly=True)
try:
 st=db.steps['WE_114_D05']
 assert len(st.frames)==109
 obj=db.rootAssembly.instances[inst(plate)]
 e=sorted(obj.elements,key=lambda e:e.label)
 assert all(x.type=='C3D8I' for x in e) and np.array_equal([x.label for x in e],labels(plate))
 nd=sorted(obj.nodes,key=lambda n:n.label)
 assert np.array_equal([n.label for n in nd],np.arange(1,len(nd)+1))
 data={'plate_xyz':np.array([n.coordinates for n in nd]),'plate_conn':np.array([list(x.connectivity) for x in e]),'freq':np.array([float(f.frequency) for f in db.steps['MODAL_30'].frames if f.mode>0])}
 assert len(data['freq'])==30
 for step in ['PT_BALANCE','Gravity']:
  f=db.steps[step].frames[-1];assert abs(f.frameValue-1.)<1.e-6
  d=field(f,'S',parts)
  for p in parts:data[step+'_'+p]=d[p]
  for key,regions in [('PEEQ',[plate,cc,ss]),('DAMAGET',[cc]),('DAMAGEC',[cc])]:
   available={bl.instance.name for bl in f.fieldOutputs[key].bulkDataBlocks if bl.instance} if key in f.fieldOutputs else set()
   selected=[p for p in regions if inst(p) in available]
   for p in regions:
    if p not in selected:
     assert p==cc and b'*Elastic' in (src/'run.inp').read_bytes().split(b'*Material, name=C65\n')[1].split(b'*Material,')[0]
     print('elastic C65, absent',key,p,flush=True)
   if selected:
    for p,a in field(f,key,selected).items():data[step+'_'+key+'_'+p]=a
  u=read_field(f,'U',{inst(plate)},'node')[inst(plate)][1]
  data[step+'_plate_U']=u;data[step+'_RF']=base(f)
  print(step,'PT_MN',float(d[pt].sum())*.00112e-6,'maxU',float(np.linalg.norm(u,axis=1).max()),'PEEQ',data[step+'_PEEQ_'+plate].max(),flush=True)
 import re
 np.savez_compressed('initial.npz',**data)
 for step in info['common_steps']:
  st=db.steps[step];n=21000 if step=='E_D05' else 27000
  assert len(st.frames)==1+n//250
  resp=st.historyRegions['Node ASSEMBLY.1'].historyOutputs
  raw=[np.asarray(resp[k].data,float) for k in ['U1','U3','A1','A3']]
  assert all(a.shape==(n,2) and np.max(abs(a[:,0]-np.arange(n)*.005))<1.e-5 for a in raw)
  names=[];hs=[]
  for key in sorted(st.historyRegions.keys()):
   hh=st.historyRegions[key].historyOutputs
   keys=['S'+k for k in ['11','22','33','12','13','23']]
   if not all(k in hh for k in keys):continue
   a=np.asarray([hh[k].data for k in keys])
   assert np.max(abs(a[:,:,0]-np.r_[np.arange(n//10)*.05,(n-1)*.005]))<1e-5
   names.append(key);hs.append(a[:,:,1].T)
  assert len(hs)==64
  hh=np.array(hs)
  e1,i1=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',key).groups())) for key in names]).T-1
  assert len(set(zip(e1,i1)))==64
  reg=[plate,cc,ss,pt];saved={};NF=len(st.frames)
  arr=np.lib.format.open_memmap(step+'_dS.npy',mode='w+',shape=(NF,6912,8,6),dtype='<f4')
  local=dict(names=np.asarray(names),hist=hh.astype('f4'),RNA=np.column_stack([x[:,1] for x in raw]))
  for p in (cc,ss,pt):
   for k in ['S','E']:local[p+'_d'+k]=np.empty((NF,)+d[p].shape,'f4')
  for i,f in enumerate(st.frames):
   t=min(i*1.25,(n-1)*.005)
   assert abs(f.frameValue-t)<1.e-5
   s=field(f,'S',reg);strain=field(f,'E',reg[1:])
   assert np.array_equal(s[plate][e1,i1],hh[:,25*i])
   arr[i]=s[plate]
   for p in reg[1:]:
    local[p+'_dS'][i]=s[p];local[p+'_dE'][i]=strain[p]
   r=geo['rings']['R46_36_U']
   u=read_field(f,'U',{r['instance']},'node')
   for k,v in [('t',t),('ring',at_nodes(u,r['instance'],g['R46_36_U_ids']).mean(0)),('RF',base(f))]:saved.setdefault(k,[]).append(v)
  arr.flush();del arr
  local.update({k:np.asarray(v) for k,v in saved.items()})
  assert all(np.isfinite(a).all() for k,a in local.items() if k!='names')
  np.savez_compressed(step+'.npz',**local)
  print('verified',step,n,NF,len(hs),flush=True)
 print('READ_OK N100',flush=True)
finally:db.close()
