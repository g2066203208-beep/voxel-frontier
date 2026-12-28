"""Read only preloading displacements and strains from the same A100 ODB."""
import sys,os,numpy as np,json
from pathlib import Path as P
sys.dont_write_bytecode=True
from odbAccess import openOdb
h=P.cwd().resolve();op=h.parents[2]/'operating_20261226'
assert h.drive.upper()=='D:' and not (op/'run.lck').exists()
sys.path.insert(0,str(op))
from read_operating import read_field
fn=op/'run.odb';q=json.loads((h/'initial3.json').read_text())
assert fn.stat().st_size==q['odb_bytes'] and fn.stat().st_mtime_ns==q['odb_mtime_ns']
db=openOdb(path=str(fn),readOnly=True);out={}
try:
    for step in ['PT_BALANCE','Gravity']:
        print(step,len(db.steps[step].frames))
        fr=db.steps[step].frames[-1]
        for field,kind in [('U','node'),('E','element')]:
            sets={b.instance.name for b in fr.fieldOutputs[field].bulkDataBlocks if b.instance is not None}
            for inst in ['CSEG_31-1','FLANGE_SOLID-1','PT_36X15P2-1','SSEG_01-1']:
                if inst not in sets:continue
                (ids,v)=read_field(fr,field,{inst},kind)[inst]
                print(step,field,inst,v.shape)
                out[step+'_'+field+'_'+inst]=v
                out[step+'_'+field+'_'+inst+'_ids']=ids
finally:db.close()
assert fn.stat().st_mtime_ns==q['odb_mtime_ns']
with open('strain_and_displacements.npz','xb')as f:np.savez_compressed(f,**out)
