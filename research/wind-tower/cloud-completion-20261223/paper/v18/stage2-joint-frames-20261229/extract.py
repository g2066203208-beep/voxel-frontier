"""No solution. Read-only S, selected nodal U; original Abaqus Python 2025."""
import os,sys,json,hashlib,re
from pathlib import Path as P
import numpy as np
from odbAccess import openOdb
sys.dont_write_bytecode=True
h=P(__file__).resolve().parent
q=h.parent
assert h.drive.upper()=='D:' and h.name=='stage2_transfer_20261229'
sys.path.insert(0,str(q/'operating_20261226'))
from read_operating import read_field,fsha
def js(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def load_odb(k):
    if k in ('E7','WE7'):
        d=q/('WE_114_D07_A100' if k=='WE7' else 'NEW21_I7D_D07_A100')
        a=js(d/'job.json');step=a['step'];dy=a['duration_s'];n=a['expected_max_frames']
        assert fsha(d/'run.inp')==a['deck_sha256'];job='run'
        dest=h/k;dest.mkdir(exist_ok=True)
    else:
        assert k in ('I2','R4','I4','R8','S4','S4I4')
        d=dest=h/k;job='cont';a=js(d/'cont_review.json')
        assert a['complete'] and a['errors']==0 and fsha(d/'restart.inp')==a['input']
        step='WE_114_D05';dy=134.995;n=541
    file=d/(job+'.odb')
    assert not file.with_suffix('.lck').exists() and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in file.with_suffix('.sta').read_text()
    before=(file.stat().st_size,file.stat().st_mtime_ns)
    di=fsha(file)
    if job=='cont':assert di==a['odb_sha256']
    dst=dest/'field.npz'
    assert not dst.exists()
    db=openOdb(path=str(file),readOnly=True)
    parts={'C':'CSEG_31-1','S':'SSEG_01-1'}
    result={}
    try:
        print('steps',list(db.steps.keys()),flush=True)
        for tag,v in parts.items():
            part=db.rootAssembly.instances[v];nodes=sorted(part.nodes,key=lambda x:x.label);el=sorted(part.elements,key=lambda x:x.label)
            assert all(x.label==i+1 for i,x in enumerate(nodes))and all(x.label==i+1 for i,x in enumerate(el))
            result[tag+'_x']=np.array([x.coordinates for x in nodes],float)
            result[tag+'_e']=np.array([x.connectivity for x in el],'i4')-1
            kinds=set(x.type for x in el);assert len(kinds)==1 and kinds.issubset({'C3D8R','C3D8I'}),kinds
            result[tag+'_etype']=np.array(list(kinds))
        result['frequency']=np.array([f.frequency for f in db.steps['MODAL_30'].frames if f.mode>0])
        assert len(result['frequency'])==30
        st=db.steps[step];assert len(st.frames)==n,(step,len(st.frames),n)
        result['time']=np.array([f.frameValue for f in st.frames],float)
        assert np.max(abs(result['time']-np.minimum(np.arange(n)*.25,dy)))<2.e-5
        meta={}
        def field(frame,label,num=None):
            a=read_field(frame,'S',set(parts.values()),'element')
            for tag,v in parts.items():
                ids,z=a[v];ec=len(result[tag+'_e'])
                m=8 if result[tag+'_etype'][0]=='C3D8I' else 1
                if tag not in meta:
                    assert np.array_equal(ids[:,0],np.repeat(np.arange(1,ec+1),m))
                    assert np.array_equal(ids[:,1],np.tile(np.arange(1,m+1),ec))
                    assert z.shape==(ec*m,6);meta[tag]=ids
                    result[tag+'_d']=np.empty((n,ec,m,6),'f4')
                else:assert np.array_equal(meta[tag],ids)
                if num is not None:result[tag+'_d'][num]=z.reshape(ec,m,6)
                else:result[tag+'_'+label]=z.reshape(ec,m,6)
        if 'PT_BALANCE' in db.steps:field(db.steps['PT_BALANCE'].frames[-1],'P')
        field(db.steps['Gravity'].frames[-1],'G')
        for i,f in enumerate(st.frames):
            field(f,'d',i)
            if i%100==0:print(k,i,round(f.frameValue,5),flush=True)
        print('f1',result['frequency'][0], 'last',result['time'][-1],'max',np.abs(result['C_d']).max(),flush=True)
        assert np.isfinite(result['C_d']).all() and np.max(np.abs(result['C_d'][0]))<1e4
    finally:db.close()
    assert before==(file.stat().st_size,file.stat().st_mtime_ns)
    with dst.open('xb')as fp:np.savez_compressed(fp,**result)
    receipt=dict(name=k,job=job,odb_sha256=di,size_odb=before[0],array_sha256=fsha(dst),step=step,frames=n,final_s=dy,fields=list(result),input_sha256=a.get('deck_sha256',a.get('input')))
    (dest/'extraction.json').write_text(json.dumps(receipt,indent=2))
    print('verified',receipt['array_sha256'],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:load_odb(k)