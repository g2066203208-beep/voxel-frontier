"""abaqus python read_initial.py. Read two existing equilibrium states, no job submission."""
import sys,json,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
from odbAccess import openOdb
root=Path.cwd().resolve()
pilot=root.parents[2]
op=pilot/'operating_20261226'
assert root.drive.upper()=='D:' and root.name=='balanceA100' and __debug__
assert not (op/'run.lck').exists()
sys.path.insert(0,str(op))
from read_operating import read_field,element_array,fsha
gdir=pilot/'NEW21_I8R_R05_A100/geometry'
g=json.loads((gdir/'geometry.json').read_text(encoding='utf8'))
z=np.load(gdir/'geometry.npz')
assert g['model']=='A100'
parts=['CSEG_31','FLANGE_SOLID','SSEG_01','PT_36X15P2']
fn=op/'run.odb';start=(fn.stat().st_size,fn.stat().st_mtime_ns)
out={};record={'inp_sha256':fsha(op/'run.inp'),'odb_bytes':start[0],'odb_mtime_ns':start[1]}
db=openOdb(path=str(fn),readOnly=True)
try:
    for name in ('PT_BALANCE','Gravity'):
        fr=db.steps[name].frames[-1];print(name,fr.frameValue,list(fr.fieldOutputs.keys()),flush=True)
        assert abs(fr.frameValue-1)<1.e-6
        raw=read_field(fr,'S',{g['regions'][k]['instance'] for k in parts},'element')
        record[name]=dict(last_increment=fr.incrementNumber,time=fr.frameValue,fields=list(fr.fieldOutputs.keys()))
        for k in parts:
            v=element_array(raw,g['regions'][k],z[k+'_elements'])
            out[name+'_'+k]=v
            if name=='Gravity' and k!='PT_36X15P2':
                copy=np.load(op/'WE_114_D05'/(k+'_G.npy'))
                print(k,v.shape,copy.shape,'gap',float(abs(v-copy).max()))
                assert np.array_equal(v,copy)
finally:db.close()
assert start==(fn.stat().st_size,fn.stat().st_mtime_ns)
record['odb_sha256']=fsha(fn)
with open('initial3.npz','xb')as f:np.savez_compressed(f,**out)
record['initial3_sha256']=fsha(root/'initial3.npz')
with open('initial3.json','x')as f:json.dump(record,f,indent=2)
print('read only verified',record['odb_sha256'])
