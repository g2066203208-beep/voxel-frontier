"""Read-only cross-check of legacy EQ05. Run from D:/WT52/I8R with abaqus python."""
from pathlib import Path
import numpy as np
import hashlib, json, csv, re, io
from odbAccess import openOdb

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as stream:
        for buf in iter(lambda: stream.read(4194304), b''):
            h.update(buf)
    return h.hexdigest()

def pair(p):
    txt=p.read_text(encoding='latin1')
    assert txt.count('*Base Motion')==2
    a=[]
    for axis, dof in [('X',1),('Z',3)]:
        label=re.search(r'(?im)^\*Base Motion, dof=%s, type=ACCELERATION, amplitude=(\w+)' % dof,txt)[1]
        assert label.endswith('_'+axis)
        dat=re.search(r'(?im)^\*Amplitude, name='+label+r', time=STEP TIME\s*\n([^*]+)',txt)[1]
        a.append(np.loadtxt(io.StringIO(dat),delimiter=','))
    for b in a:
        assert b.shape==(17000,2) and np.allclose(b[:,0],np.arange(17000)*.005,rtol=0,atol=1e-8)
    return np.stack([b[:,1] for b in a],axis=1)

def rel(a,b):
    return float(np.linalg.norm(a-b)/np.linalg.norm(b))

results=[]
for model in ['A100','IR120']:
    case='I8R_EQ05_'+model
    folder=Path(case)
    ref=Path('../I7R6')/('EQ05_'+model)
    d=folder/'run.inp'
    p=folder/'run.odb'
    old=next(t for t in csv.DictReader(open('../I7R6/verified.csv')) if t['record']=='EQ05' and t['model']==model)
    new=next(t for t in csv.DictReader(open('jobs.csv')) if t['case_id']=='I8R_EQ05' and t['model']==model)
    assert sha(ref/'run.inp')==old['deck_sha256'] and sha(d)==new['screen_sha256']
    assert not (folder/'run.lck').exists()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (folder/'run.sta').read_text()
    assert 'Abaqus JOB run COMPLETED' in (folder/'solve.txt').read_text(encoding='latin1')
    msg=(folder/'run.msg').read_text(encoding='latin1')
    for tag in ['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS']:
        assert re.search(r'(?m)^\s*0\s+'+tag,msg)
    a,b=pair(ref/'run.inp'),pair(d)
    k=float((a*b).sum()/(a*a).sum())
    assert rel(b,k*a)<1e-8
    rr=np.loadtxt(str(ref/'extracted/RNA_reference.csv'),delimiter=',',skiprows=1)
    assert rr.shape==(17000,11) and abs(float(old['U_m'])-rr[:,9].max())<1e-7
    db=openOdb(path=str(p.resolve()),readOnly=True)
    try:
        st=db.steps['E_I8R_EQ05']
        keys=['U1','U3']
        regions=[(n,h.historyOutputs) for n,h in st.historyRegions.items() if all(f in h.historyOutputs for f in keys)]
        assert len(regions)==1
        name,h=regions[0]
        arr=np.asarray([h[f].data for f in keys])
        assert arr.shape==(2,17000,2) and np.isfinite(arr).all()
        assert np.allclose(arr[:,:,0],rr[:,0],atol=1e-5,rtol=0)
        u8=arr[:,:,1].T
        un=np.linalg.norm(u8,axis=1)
        j=int(un.argmax())
        row=dict(case=case,raw_step=st.name,rna_region=name,samples=len(un),frames=len(st.frames),
            deck8_sha256=sha(d),deck7_sha256=sha(ref/'run.inp'),odb7_sha256=old['odb_sha256'].lower(),
            factor_8_over_7=k,relative_L2_input=rel(b,k*a),relative_L2_U=rel(u8,k*rr[:,1:3]),
            U7_peak_m=float(rr[:,9].max()),U8_peak_m=float(un[j]),U8_peak_s=float(arr[0,j,0]),
            U8_over_U7=float(un[j]/rr[:,9].max()),scope='Historical paired EQ05 only. Horizontal relative RNA displacement. Excluded from NEW21.')
    finally:
        db.close()
    row['odb8_sha256']=sha(p)
    print(json.dumps(row),flush=True)
    results.append(row)
with open('review19/legacy_EQ05_RNA.json','x') as f:
    json.dump(results,f,indent=2)

