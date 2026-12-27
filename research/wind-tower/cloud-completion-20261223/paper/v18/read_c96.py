"""Read the missing axial history in Abaqus Python, without solving or writing the ODB."""
from pathlib import Path as P
import numpy as np, json,sys,time
from odbAccess import openOdb
sys.path.insert(0,str(P('../operating_20261226').resolve()))
from read_operating import read_field,element_array,fsha
d=P('../stage2_identification_20261226')
f=d/'run.odb'
meta=json.loads((d/'c31_evidence.json').read_text(encoding='utf-8'))
dst=P('c96_s22.npy')
assert __debug__ and P.cwd().drive.upper()=='D:' and not dst.exists() and not f.with_suffix('.lck').exists()
assert fsha(f)==meta['hashes']['run.odb']=='d8750a10014877a63a3f6220023686d5d0e36105dc32a5966177a54338c9a02c'
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
p='FLANGE_SOLID';name=p+'-1';k=13824;lab=np.arange(1,1+k)
ref=np.load(d/'C96'/'critical.npz')
region=dict(instance=name,elements=k,ip_per_element=8)
tic=time.perf_counter()
db=openOdb(str(f.resolve()),readOnly=True)
try:
    step=db.steps['WE_114_D05']
    assert len(step.frames)==541 and len(db.rootAssembly.instances[name].elements)==k
    m=np.lib.format.open_memmap(str(dst),mode='w+',shape=(421,k,8,1),dtype='<f4')
    anchors=[]
    for j in range(120,541):
        frame=step.frames[j]
        assert abs(frame.frameValue-min(.25*j,134.995))<1.e-5
        assert list(frame.fieldOutputs['S'].componentLabels)==['S11','S22','S33','S12','S13','S23']
        values=read_field(frame,'S',{name},'element')
        a=element_array(values,region,lab)
        assert a.shape==(k,8,6) and np.isfinite(a).all()
        if j in [237,240,242,374]:
            assert np.array_equal(a.astype('f4'),ref[p+'_'+str(j)+'_dS_Pa'])
            anchors.append(j)
        m[j-120,:,:,0]=a[:,:,1]
        if (j-120)%70==0:print(j,round(time.perf_counter()-tic,1),flush=True)
    m.flush();del m
finally:
    db.close()
proof=dict(input_odb=meta['hashes']['run.odb'],step='WE_114_D05',frames=[120,540],n=421,sites_per_frame=k*8,component='dS22 Pa',checked=anchors,sha256=fsha(dst),elapsed_s=round(time.perf_counter()-tic,2))
P('c96_s22.json').write_text(json.dumps(proof,indent=2)+'\n')
print('PASS',proof)
