"""Abaqus Python. Check the independently entered wind and design-seismic steps against
R120 and A120. Do not change any input or ODB."""
import json, csv,sys,hashlib
from pathlib import Path as P
import numpy as np
from odbAccess import openOdb
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'solve'))
from extract import F,fields,site,vm,save
def sha(p):
    with p.open('rb') as fp:
        h=hashlib.sha256()
        for x in iter(lambda:fp.read(1024**2),b''):h.update(x)
        return h.hexdigest()
base=P(sys.argv[1]).resolve()
wd=base/'H120';r=base/'R120/post';e=base/'A120/post'
meta=json.loads((wd/'model.json').read_bytes())
assert sha(wd/'cont.inp')==meta['sha256']
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text()
out=here/'data';out.mkdir(exist_ok=True)
db=openOdb(path=str(wd/'cont.odb'),readOnly=True)
b=float(meta['ratio']);k=float(json.loads((r.parent/'model.json').read_bytes())['ratio'])
ref=np.load(str(r/'C11_reference.npz'))['rel'][6000:]
freq=np.load(str(r/'F11_reference.npz'))['rel'][6000:]
eq=np.load(str(e/'E07_reference.npz'))['rel']
split=(freq-k*ref)/(1-k)
ground=np.loadtxt(str(here.parent/'seismic/I7D_EQ07.csv'),delimiter=',',skiprows=1)
g=np.load(str(r/'gravity.npz'));s0=g[F];rr=np.hypot(g['xyz'][:,0],g['xyz'][:,2])
outer=np.flatnonzero(rr>=2.35)
assert ground.shape==(49800,3)
def rd(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f))
expected={'W11':[float(z['wind_MPa'])for z in rd(r/'wind_check.csv')],'D11':[float(z['plate_MPa'])for z in rd(r/'intensity11.csv') if z['scenario']=='I7D']}
rows=[];report={};pr={}
for name in ['W11','D11']:
    st=db.steps[name];o=st.historyRegions['Node ASSEMBLY.1'].historyOutputs
    t=np.asarray(o['U1'].data)[:,0]
    assert len(t)==55800 and max(abs(t-.005*np.arange(55800)))<.00002
    whole=np.stack([np.asarray(o[ch].data)[:,1]for ch in ['U1','U3','A1','A3']],axis=1)
    assert np.isfinite(whole).all() and len(st.frames)==280
    pr[name]=whole;arr=whole[6000:]
    err=np.max(abs(arr-(split+(b*eq if name=='D11'else 0))),axis=0)
    u=np.linalg.norm(arr[:,:2],axis=1)
    aa=np.linalg.norm(arr[:,2:]+(ground[:,1:]if name=='D11'else 0),axis=1)
    entry=dict(RP_component_difference=err.tolist(),RP_U_peak_m=float(max(u)),RP_Aabs_peak_ms2=float(max(aa)),n=len(u))
    diffs=[]
    for j,fr in enumerate(list(st.frames)[30:]):
        assert abs(fr.frameValue-(j+30 if j<249 else 278.995))<.0001
        x=fields(fr)[F];sigma=vm(x+s0);q=int(sigma.argmax());dr=float(abs(sigma[q]-expected[name][j]));diffs.append(dr)
        rows.append(dict(case=name,step_s=fr.frameValue,plate_MPa=sigma[q],outer_MPa=max(sigma[outer]),site=site(q),abs_peak_error_MPa=dr))
    entry['max_error_frame_peak_MPa']=max(diffs);entry['max_MPa']=float(max(l['plate_MPa']for l in rows if l['case']==name))
    report[name]=entry
    print(name,entry,flush=True)
db.close()
report['W_D_before_earthquake']=np.max(abs(pr['W11'][:6000]-pr['D11'][:6000]),axis=0).tolist()
report['independent_design_seismic_check']=np.max(abs(pr['D11'][6000:]-pr['W11'][6000:]-b*eq),axis=0).tolist()
report['I7D_I7R_ratio']=b
report['input_sha256']=meta['sha256']
report['verified']=all(max(report[n]['RP_component_difference'])<.00005 and report[n]['max_error_frame_peak_MPa']<.002 for n in ['W11','D11']) and max(report['W_D_before_earthquake'])<.00005 and max(report['independent_design_seismic_check'])<.00005
save(out/'independent.csv',rows)
(out/'independent.json').write_text(json.dumps(report,indent=2))
assert report['verified']
np.savez_compressed(str(out/'H120_reference.npz'),**pr)
