from pathlib import Path as P
import numpy as np, json, hashlib, csv
from PIL import Image
import pandas as pd
assert __debug__
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
p=P('../operating_20261226')
meta=json.load(open(p/'native_evidence.json',encoding='utf-8'))
hashes=meta['sha256']
for name in ['run.inp','run.odb','whole_frames.npz','native_frames.csv']:
    assert digest(p/name)==hashes[name]
proof={k:hashes[k]for k in ['run.inp','run.odb','whole_frames.npz','native_frames.csv']}
rpy=P('abaqus.rpy').read_text(encoding='utf-8',errors='replace')
assert 'Warning:' not in rpy and 'PASS_NATIVE 6' in rpy
P('viewer_receipt.txt').write_text('\n'.join(r for r in rpy.splitlines() if r.startswith('#: ') and ('PRINT_OK ' in r or 'PASS_NATIVE' in r or 'Number of ' in r))+'\n',encoding='utf8')
pics=json.loads(P('stress_view.json').read_text());assert len(pics)==6
a=np.load(p/'whole_frames.npz');t=pd.read_csv(p/'native_frames.csv');rows=[]
for rec in pics:
    part=rec['part'];fr=rec['frame'];f=P(rec['file'])
    j=part+'_'
    q=t[(t.step=='WE')&(t.frame==fr)].iloc[0]
    assert q.global_s==fr*.25==rec['t_s'] and rec['step']=='WE_114_D05'
    S=(a[j+'G_S_Pa'].astype(float)+a[j+'WE_%s_S_Pa'%fr].astype(float))*1.e-6
    E=np.linalg.eigvalsh(S[...,[0,3,4,3,1,5,4,5,2]].reshape(S.shape[:2]+(3,3)))
    if rec['invariant']=='Mises':
        d=np.sqrt(1.5*np.sum((E-E.mean(axis=-1,keepdims=True))**2,-1))
        exp=max(q.in_VM,q.out_VM) if part=='FLANGE_SOLID' else q.S01_VM
    else:
        assert rec['invariant']=='Max. Principal' and part=='CSEG_31'
        d=E[...,-1];exp=q.C31_P1
    i,k=np.unravel_index(d.argmax(),d.shape)
    assert rec['ip_count']==d.size and int(a[j+'elements'][i])==rec['element'] and k+1==rec['integration_point']
    assert abs(exp-d[i,k])<1e-6 and abs(1.e-6*rec['ip_peak_Pa']-d[i,k])<4e-5
    rgb=np.array(Image.open(f).convert('RGB'))
    assert rgb.shape==(1400,1800,3) and (np.ptp(rgb[:,560:,:],axis=2)>24).sum()>40000
    rows.append({**rec,'npz_MPa':float(d[i,k]),'history_MPa':exp,'delta_Pa':float(1e6*d[i,k]-rec['ip_peak_Pa'])})
    proof[f.name]=digest(f)
for fn in ['mesh_junction.png','mesh_core.png','mesh_model.png','viewer_fields.py','viewer_receipt.txt','stress_view.json']:
    proof[fn]=digest(fn)
assert len(set(proof.values()))==len(proof)
P('viewer_proof.json').write_text(json.dumps(dict(source=meta['version'],sha256=proof,checks=rows),allow_nan=False,indent=2)+'\n',encoding='utf8')
print(len(rows),'matches. Maximum difference Pa',max(abs(r['delta_Pa']) for r in rows))
