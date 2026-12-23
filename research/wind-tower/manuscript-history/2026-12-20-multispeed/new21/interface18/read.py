"""Abaqus Python: read-only displacement histories and material fields for two equilibria."""
from pathlib import Path
from odbAccess import openOdb
import sys,json,numpy as np,hashlib
names=dict(C='CSEG_31-1',S='SSEG_01-1',F='FLANGE_SOLID-1',T='PT_36X15P2-1')
def read(file,out,parent):
 db=openOdb(str(file),readOnly=True)
 meta=dict(source=file.name,bytes=file.stat().st_size,frames={},cuts={})
 values={};hist={}
 for part in 'CS':
  ns=db.rootAssembly.instances[names[part]].nodes
  xyz=np.asarray([node.coordinates for node in ns])
  labels=np.asarray([node.label for node in ns])
  assert np.array_equal(labels,np.arange(1,1+len(ns)))
  level=(min if part=='C' else max)(xyz[:,1])
  sel=labels[abs(xyz[:,1]-level)<.00002]
  meta['cuts'][part]={'y':float(level),'labels':sel.tolist()}
  print(part,level,len(sel))
 for key,step in [('P','PT_BALANCE'),('G','Gravity')]:
  fs=db.steps[step].frames
  assert abs(fs[-1].frameValue-1.)<1.e-7
  meta['frames'][key]=[float(fr.frameValue) for fr in fs]
  for num,fr in enumerate(fs):
   for b in fr.fieldOutputs['U'].bulkDataBlocks:
    if not b.instance or b.instance.name not in (names['C'],names['S']):continue
    part='C' if b.instance.name==names['C'] else 'S'
    labels=np.asarray(b.nodeLabels);order=np.argsort(labels)
    assert np.array_equal(labels[order],np.arange(1,len(order)+1))
    data=np.asarray(b.data)[order]
    hist[key+str(num)+part]=data[np.array(meta['cuts'][part]['labels'])-1].copy()
  for fld in ('S','PEEQ'):
   for b in fs[-1].fieldOutputs[fld].bulkDataBlocks:
    if not b.instance or b.instance.name not in names.values():continue
    part=next(k for k,v in names.items() if v==b.instance.name)
    el=np.asarray(b.elementLabels);ip=np.asarray(b.integrationPoints);order=np.lexsort((ip,el))
    assert np.all(((el-1)*(8 if part in 'SF' else 1)+ip-1)[order]==np.arange(len(order)))
    val=key+fld+part
    assert val not in values
    values[val]=np.asarray(b.data)[order].copy()
 db.close()
 np.savez_compressed(str(out/'boundary.npz'),**hist)
 if parent:
  for k,v in hist.items(): print(k,v.min(),v.max())
 np.savez_compressed(str(out/'fields.npz'),**values)
 (out/'frames.json').write_text(json.dumps(meta,indent=2))
 print(out,meta['frames'],values['GSC'][137,1],flush=True)
if __name__=='__main__':
 for folder in sys.argv[1:]:
  out=Path(folder)
  parent=out.name in ('A','A120')
  out.mkdir(exist_ok=True)
  src=out.parent.parent/'FE21'/out.name if parent else out
  read(src/'run.odb',out,parent)
