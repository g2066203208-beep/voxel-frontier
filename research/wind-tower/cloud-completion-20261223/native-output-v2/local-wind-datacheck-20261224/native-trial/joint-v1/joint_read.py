from pathlib import Path as P
import os,sys,json,csv
import numpy as np
sys.path.insert(0,str(P.cwd().parents[1]))
from wind_read import read_field,element_array,fsha,vm,principal_extrema,S_LABELS
from odbAccess import openOdb
assert __debug__ and not P('run.lck').exists()
j=json.load(open('job.json'));v=P('verified')
assert fsha('run.inp')==j['deck_sha256']
g=np.load('geometry/geometry.npz')
regs=json.load(open('geometry/geometry.json'))['regions']
parts=['FLANGE_SOLID','SSEG_01','CSEG_31'];pt='PT_36X15P2'
inst=lambda p:regs[p]['instance']
out=P('joint_v1');out.mkdir(exist_ok=True)
assert not (out/'receipt.json').exists()
rows=list(csv.DictReader(open(v/'critical_stress_peaks.csv')))
peaks=[x for x in rows if (x['region'].startswith('FLANGE_R_') and x['metric']=='VM_max_MPa') or (x['region']=='SSEG_01' and x['metric']=='VM_max_MPa') or (x['region']=='CSEG_31' and x['metric'] in ['S1_max_MPa','S3_min_MPa'])]
assert len(peaks)==5
db=openOdb('run.odb',readOnly=True)
try:
 st=db.steps[j['step']];gr=db.steps['Gravity'].frames[-1]
 ids=sorted(set(int(x['frame']) for x in peaks))
 t=np.array([st.frames[i].frameValue for i in ids])
 data=dict(frame=ids,time_s=t,components=S_LABELS)
 corners=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
 for p in parts+[pt]:
  obj=db.rootAssembly.instances[inst(p)]
  nodes={n.label:list(n.coordinates) for n in obj.nodes}
  con={e.label:list(e.connectivity) for e in obj.elements}
  labels=g[p+'_elements']
  conn=np.array([con[int(e)] for e in labels])
  xyz=np.array([[nodes[n] for n in line] for line in conn],float)
  data[p+'_element']=labels;data[p+'_connectivity']=conn
  if p==pt:
   assert len(labels)==36
   data['PT_endpoints_m']=xyz
   top=xyz[np.arange(len(xyz)),xyz[:,:,1].argmax(1)]
   data['PT_angle_deg']=np.degrees(np.arctan2(top[:,2],top[:,0]))%360
   with np.load(v/'extra.npz') as q:
    assert np.array_equal(labels,q['element'])
    for key in ['time_s','base_MPa','increment_MPa','total_kN']:data['PT_'+key]=q[key]
   continue
  nip=regs[p]['ip_per_element']
  nat=corners[[0,1,3,2,4,5,7,6]]/np.sqrt(3) if nip==8 else np.zeros((1,3))
  X=np.einsum('in,end->eid',np.prod(1+nat[:,None,:]*corners[None,:,:],axis=2)/8,xyz)
  data[p+'_ip_xyz_m']=X
  rad=np.hypot(X[:,:,0],X[:,:,2])
  if p=='FLANGE_SOLID':assert np.allclose(rad,g['FLANGE_IP_RADIUS'],atol=2e-6)
  data[p+'_node']=sorted(nodes);data[p+'_xyz_m']=np.array([nodes[n] for n in sorted(nodes)])
 names=set(map(inst,parts))
 for ii,f in enumerate([gr]+[st.frames[i] for i in ids]):
  for b in f.fieldOutputs['S'].bulkDataBlocks:
   if b.instance and b.instance.name in names:
    assert tuple(b.componentLabels)==S_LABELS
    assert b.localCoordSystem is None or not len(b.localCoordSystem)
  stress=read_field(f,'S',names,'element')
  u=read_field(f,'U',names,'node')
  for p in parts:
   a=element_array(stress,regs[p],data[p+'_element'])/1e6
   n,z=u[inst(p)]
   assert np.array_equal(n[:,0],data[p+'_node'])
   for k,x in [('S_MPa',a),('U_m',z)]:
    if not ii:data[p+'_gravity_'+k]=x
    else:data.setdefault(p+'_delta_'+k,[]).append(x)
 print('read',ids)
 np.savez_compressed(out/'joint.npz',**data)
finally:db.close()

