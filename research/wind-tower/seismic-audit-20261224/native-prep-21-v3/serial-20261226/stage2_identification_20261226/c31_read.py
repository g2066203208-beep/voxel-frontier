"""Read-only native field extraction. The original 3-layer transient is reused from the completed pilot."""
from pathlib import Path as P
import os,sys,io,json,numpy as np
from odbAccess import openOdb
pilot=P('../operating_20261226')
sys.path.insert(0,str(pilot.resolve()))
from read_operating import vm,read_field,element_array,at_nodes,fsha
assert __debug__ and P.cwd().drive.upper()=='D:'
levels=6
src=pilot if levels==3 else P('.')
info=json.loads(P('c31_input.json').read_text())
assert fsha(src/'run.inp')==info['new_sha256'] and not (src/'run.lck').exists()
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (src/'run.sta').read_text()
assert 'Abaqus JOB run COMPLETED' in (src/'solve.log').read_text(encoding='utf8',errors='ignore')
out=P('C96');out.mkdir(exist_ok=True)
path=P('../NEW21_I8R_R05_A100/geometry')
geo=json.loads((path/'geometry.json').read_text())
g=np.load(path/'geometry.npz')
regs=geo['regions'];plate='FLANGE_SOLID';pt='PT_36X15P2';cc='CSEG_31';ss='SSEG_01'
regs[plate]['elements']=levels*2304;regs[ss]['elements']=192;regs[cc]['elements']=768
parts=[plate,pt,cc,ss,'CSEG_01','CSEG_17']
def inst(p):return regs[p]['instance']
def labels(p):return np.arange(1,regs[p]['elements']+1) if p in [plate,cc,ss] else g[p+'_elements']
def field(f,key,parts):
 d=read_field(f,key,set(inst(p) for p in parts),'element')
 return {p:element_array(d,regs[p],labels(p)) for p in parts}
def base(f):
 rf=read_field(f,'RF',set(rr['instance'] for rr in geo['supports'].values()),'node')
 return sum(at_nodes(rf,rr['instance'],g['SUP'+j+'_ids']).sum(0) for j,rr in geo['supports'].items())
db=openOdb(path=str(src/'run.odb'),readOnly=True)
try:
 st=db.steps['WE_114_D05']
 assert len(st.frames)==541
 obj=db.rootAssembly.instances[inst(plate)]
 e=sorted(obj.elements,key=lambda e:e.label)
 assert all(x.type=='C3D8I' for x in e) and np.array_equal([x.label for x in e],labels(plate))
 nd=sorted(obj.nodes,key=lambda n:n.label)
 assert np.array_equal([n.label for n in nd],np.arange(1,len(nd)+1))
 data={'plate_xyz':np.array([n.coordinates for n in nd]),'plate_conn':np.array([list(x.connectivity) for x in e]),'freq':np.array([float(f.frequency) for f in db.steps['MODAL_30'].frames if f.mode>0])}
 assert len(data['freq'])==30
 steel=db.rootAssembly.instances[inst(ss)]
 data['steel_nodes']=np.array([n.coordinates for n in sorted(steel.nodes,key=lambda n:n.label)])
 data['steel_conn']=np.array([list(x.connectivity) for x in sorted(steel.elements,key=lambda e:e.label)])
 assert data['steel_nodes'].shape==(480,3) and data['steel_conn'].shape==(192,8)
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
 h=st.historyRegions['Node ASSEMBLY.1'].historyOutputs
 sig=[np.asarray(h[k].data,float) for k in ['U1','U3','A1','A3']]
 assert all(np.max(abs(a[:,0]-np.arange(27000)*.005))<1.e-5 for a in sig)
 data['response']=np.column_stack([a[:,1] for a in sig])
 hs=[];names=[]
 for key in sorted(st.historyRegions.keys()):
  h=st.historyRegions[key].historyOutputs
  if not all('S'+k in h for k in ['11','22','33','12','13','23']):continue
  a=np.array([h['S'+k].data for k in ['11','22','33','12','13','23']])
  assert np.max(abs(a[:,:,0]-np.r_[np.arange(2700)/20,134.995]))<1e-5
  names.append(key);hs.append(a[:,:,1].T)
 assert len(hs)==48
 data.update(hist=np.array(hs),names=np.array(names))
 np.savez_compressed(out/'initial.npz',**data)
 if levels==6:
  # Only control case, no additional field requests or new analysis steps.
  full={};frames=[237,240,242,374];allframes={}
  ccobj=db.rootAssembly.instances[inst(cc)]
  full['C31_nodes']=np.array([nd.coordinates for nd in sorted(ccobj.nodes,key=lambda n:n.label)])
  full['C31_conn']=np.array([list(el.connectivity) for el in sorted(ccobj.elements,key=lambda e:e.label)])
  assert full['C31_nodes'].shape==(1440,3)
  zone=np.tile(g['FLANGE_IP_RADIUS']<2.35,(2,1))
  sampled=[]; hot=[]; fine_rows=np.r_[np.arange(0,2700,5),2700]
  import re
  elx,ipx=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',key).groups())) for key in names]).T-1
  for p in parts:
   if p==plate: continue
   allframes[p]=np.lib.format.open_memmap(str(out/(p+'_dS.npy')),mode='w+',shape=(541,)+d[p].shape,dtype='<f4')
  resp=[]
  for i,f in enumerate(st.frames):
   assert abs(f.frameValue-min(i*.25,134.995))<1.e-5
   s=field(f,'S',parts)
   for p in allframes:allframes[p][i]=s[p]
   assert np.array_equal(s[plate][elx,ipx],data['hist'][:,fine_rows[i],:])
   v=vm((d[plate]+s[plate])/1e6)
   peaks=[int(np.where(mask,v,-1).argmax()) for mask in (zone,~zone)]
   hot.append([i,min(.25*i,134.995)]+[float(v.flat[ii]) for ii in peaks]+peaks)
   sampled.append(s[plate][elx,ipx])
   r=geo['rings']['R46_36_U'];fields=read_field(f,'U',{r['instance']},'node')
   resp.append(at_nodes(fields,r['instance'],g['R46_36_U_ids']).mean(0))
   if i in frames:
    vals=read_field(f,'U',set(inst(p) for p in parts),'node')
    for p in parts:
     full[p+'_'+str(i)+'_dU_m']=vals[inst(p)][1]
     full[p+'_'+str(i)+'_dS_Pa']=s[p].astype('f4')
   if i%100==0:print('saved',i,flush=True)
  for a in allframes.values():a.flush()
  full['ring']=np.array(resp);full['plate_peaks']=np.array(hot);full['samples']=np.array(sampled)
  np.savez_compressed(out/'critical.npz',**full)
 print('READ_OK',levels,flush=True)
finally:db.close()



