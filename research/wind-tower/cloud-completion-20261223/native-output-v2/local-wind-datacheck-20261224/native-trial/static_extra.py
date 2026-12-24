import sys,json,csv
from pathlib import Path
from odbAccess import openOdb
import numpy as np
sys.path.insert(0,str(Path('17735565958').resolve()))
from read_static import blocks
from extract_full_v2 import read_field,at_nodes,element_array,fit_ring,resultant
m=sys.argv[1];p=Path('17735565958/geometry')/m
geo=json.loads((p/'geometry.json').read_text());g=dict(np.load(p/'geometry.npz'))
d=Path('static/strain/DMP')/(m+'_SOLVE')
db=openOdb(path=str(next(d.glob('*.odb')).resolve()),readOnly=True)
regs=geo['regions'];rings=geo['rings'];cuts=geo['cuts']
assert len(cuts)==143 and len(rings)==72
for k,r in rings.items():
 nodes={n.label:n.coordinates for n in db.rootAssembly.instances[r['instance']].nodes}
 assert np.max(abs(np.array([nodes[i] for i in g[k+'_ids']])-g[k+'_xyz']))<2e-5
def tensor(fr,key,parts):
 if key=='S':
  z=blocks(fr);data={n:(ids,a*1e6) for n,(ids,a) in z.items()}
 else:data=read_field(fr,key,set(regs[k]['instance'] for k in parts),'element')
 return {k:element_array(data,regs[k],g[k+'_elements']) for k in parts}
base=tensor(db.steps['Gravity'].frames[-1],'S',regs)
R=[];C=[];E={}
for step in list(db.steps.keys())[-4:]:
 fr=db.steps[step].frames[-1];ds=tensor(fr,'S',regs)
 strain=tensor(fr,'E',[k for k in regs if k.startswith(('CSEG','SSEG'))])
 assert len(strain)==35
 for k,x in strain.items():E[step+'_'+k]=x
 u=read_field(fr,'U',set(r['instance'] for r in rings.values()),'node')
 for k,r in rings.items():
  a,b,res=fit_ring(g[k+'_xyz'],at_nodes(u,r['instance'],g[k+'_ids']))
  R.append([step,k,*a,*b,res])
 for c in cuts:
  k=c['key'];part=c['part'];pt='PT_36X15P2'
  def section(key,j):
   ids=g[key+'_elements'];ix=np.searchsorted(ids,g[k+j]);assert np.array_equal(ids[ix],g[k+j]);return ix
  i=section(part,'_element_ids');j=section(pt,'_pt_ids')
  def force(f):
   return resultant(f[part][i].mean(1),g[k+'_area'],g[k+'_r'],f[pt][j,0,0],g[k+'_pt_dir_area'],g[k+'_pt_r'])[-6:]
  q=force(ds);C.append([step,k,part,c['height_m'],*(force(base)+q),*q])
db.close()
for name,rows,header in [('ring72',R,'step,ring,dUx,dUy,dUz,dthetaX,dthetaZ,rms_m'),('cut143',C,'step,cut,part,height_m,Fx,Fy,Fz,Mx,My,Mz,dFx,dFy,dFz,dMx,dMy,dMz')]:
 with (d/(name+'.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(header.split(','));w.writerows(rows)
np.savez_compressed(d/'strain_increment.npz',**E)
print(len(R),len(C),len(E))


