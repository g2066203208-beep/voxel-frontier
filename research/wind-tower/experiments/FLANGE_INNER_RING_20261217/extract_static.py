from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT,ON
import sys,csv,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import part,SH
from flange_section_postprocess import decompose,mises,tensor
out=Path('research/wind-tower/manuscript-history/2026-12-17-inner-ring-study/static_result');out.mkdir(exist_ok=True)
F,C,T,P='FLANGE_SOLID-1','CSEG_31-1','SSEG_01-1','PT_36X15P2-1'
def save(name,rows):
 with (out/(str(t)+'_'+name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def get(fr,ins,k='S'):
 q=fr.fieldOutputs[k].getSubset(region=db.rootAssembly.instances[ins],position=INTEGRATION_POINT,readOnly=ON)
 blocks=q.bulkDataBlocks;assert len(blocks)==1;v=blocks[0];d=np.array(v.data,dtype=float);el=np.array(v.elementLabels);ip=np.array(v.integrationPoints);order=np.lexsort((ip,el));idx=np.column_stack([el,ip])[order];assert np.array_equal(idx,keys.setdefault(ins,idx));assert np.isfinite(d).all()
 return d[order]*1e-6 if k=='S' else d[order].ravel()
def peak(row,key,ins,v):
 i=int(v.argmax());e,ip=keys[ins][i];row.update({key:float(v[i]),key+'_el':int(e),key+'_ip':int(ip)});return i
outrows=[]
for t in [100,120,140]:
 file=Path('native/S%d/run.odb'%t);db=openOdb(path=str(file.resolve()),readOnly=True);keys={};assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in file.with_suffix('.sta').read_text(errors='ignore')
 try:
  g=db.steps['Gravity'].frames[-1];f=db.steps['STATIC_28'].frames[-1];assert g.frameValue==f.frameValue==1
  m=part(file.with_name('static.inp').read_text(),'FLANGE_SOLID');xyz=(SH@np.array([[m['nodes'][n] for n in m['elements'][i]] for i in range(1,6913)])).reshape(-1,3);r=np.hypot(xyz[:,0],xyz[:,2]);outer=r>=2.35
  a=get(g,F,'PEEQ');b=get(f,F,'PEEQ');i=(6734-1)*8+6;assert tuple(keys[F][i])==(6734,7);assert (b-a).min()>-1e-9
  z=dict(t_mm=t,ODB_SHA256=hashlib.sha256(file.read_bytes()).hexdigest(),PT_MN=get(g,P)[:,0].sum()*.00112,outer_IPs=int(outer.sum()),p_gravity=a[i],p_static=b[i],p_increment=b[i]-a[i],p_outer_max_base=a[outer].max(),p_outer_max_end=b[outer].max(),p_outer_max_inc=(b-a)[outer].max(),inc_ip_count=int((b>a).sum()))
  peak(z,'max_increment',F,b-a);peak(z,'Mises_MPa',F,mises(get(f,F)));outrows.append(z);print(z)
 finally:db.close()
with (out/'increment.csv').open('w',newline='') as fp:
 w=csv.DictWriter(fp,fieldnames=list(outrows[0]));w.writeheader();w.writerows(outrows)
