# coding: utf-8
"""Read-only recheck of W/E/WE native map times and integration points. Run in this D: directory."""
from pathlib import Path as P
import csv, io, hashlib, json
import numpy as np
from PIL import Image
def digest(src):
    with open(src,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,s):
    p=P(name)
    if p.exists():
        assert p.read_bytes()==s.encode('utf-8'), 'existing record differs: '+name
    else:
        with p.open('xb') as f: f.write(s.encode('utf-8'))
assert __debug__ and P.cwd().drive.upper()=='D:'
src=P('../operating_20261226')
loc=P('../stage2_transfer_20261229/locations.csv')
source=json.loads((src/'native_evidence.json').read_text('utf-8'))
assert source['model']=='A100' and source['analysis_errors']==0
replay=P('abaqus.rpy').read_text('utf8',errors='replace')
assert not any(k in replay for k in ['Warning:', 'Error:', 'Traceback'])
assert '#: PASS_NATIVE 7' in replay and '#: RT script done' in replay and replay.count('PRINT_OK ')==7
receipt='\n'.join(r for r in replay.splitlines() if r.startswith(('# Abaqus/Viewer Release','#: Number of ','#: PRINT_OK ','#: PASS_NATIVE ','#: RT script done')))+'\n'
save('viewer_receipt.txt',receipt)
meta=json.loads(P('stress_view.json').read_text('utf8'))
assert len(meta)==7
ref=json.loads(P('../paper_v18_20261227/viewer_proof.json').read_text('utf8'))
tags={'E':('E_D05',30.,421),'W':('W_114',0.,541),'WE':('WE_114_D05',0.,541)}
parts={'FLANGE_SOLID':('inner_MPa','Mises',[0.,420.e6]), 'SSEG_01':('steel_MPa','Mises',[0.,144.e6]), 'CSEG_31':('C31_t_MPa','Max. Principal',[-6.e6,30.e6])}
items={(t,p) for t in ('E','W') for p in parts}|{('WE','FLANGE_SOLID')}
assert {(x['load'],x['part'])for x in meta}==items
history=list(csv.DictReader((src/'native_frames.csv').open(encoding='utf-8-sig')))
locations=list(csv.DictReader(loc.open(encoding='utf-8-sig')))
fullpath=P('../stage2_transfer_20261229/history3.csv')
history_full=list(csv.DictReader(fullpath.open(encoding='utf-8-sig')))
assert len(history)==1263 and len(history_full)==1503
proof={} 
for fn in ['run.inp','native_frames.csv','whole_frames.npz','run.odb']:
    d=digest(src/fn)
    assert d==source['sha256'][fn]==ref['sha256'][fn]
    proof[fn]=d
    print('SHA-256 matched',fn,flush=True)
proof['locations.csv']=digest(loc)
proof['history3.csv']=digest(fullpath)
a=np.load(src/'whole_frames.npz',allow_pickle=False)
verified=[]
for rec in meta:
    t=rec['load'];part=rec['part'];fr=rec['frame'];f=P(rec['file'])
    step,shift,count=tags[t];key,ivar,limits=parts[part]
    assert step==rec['step'] and ivar==rec['invariant'] and limits==rec['limits_Pa']
    assert f.name=='stress_%s_%s_%03d.png'%(t,part,fr)
    assert '#: PRINT_OK '+f.stem+'\n' in replay
    group=[r for r in history if r['step']==t]
    assert len(group)==421
    full=[r for r in history_full if r['load']==t]
    assert len(full)==count and [int(q['frame']) for q in full]==list(range(count))
    def fullval(r):
        if part=='FLANGE_SOLID':return max(float(r['inner_MPa']),float(r['outer_MPa']))
        return float(r[key])
    true_peak=max(full,key=fullval)
    assert int(true_peak['frame'])==fr and float(true_peak['job_t_s'])==rec['t_s']
    assert float(true_peak['common_t_s'])==rec['common_s']
    def measure(r):
        if part=='FLANGE_SOLID': return max(float(r['in_VM']),float(r['out_VM']))
        return float(r['C31_P1' if part=='CSEG_31' else 'S01_VM'])
    q=max(group,key=measure)
    assert int(q['frame'])==fr and fr*.25==rec['t_s']
    assert float(q['global_s'])==rec['common_s']==rec['t_s']+shift
    kcommon=round(float(q['global_s'])*4)
    target=next(v for v in locations if v['load']==t and v['quantity']==key)
    assert float(target['t_s'])==float(q['global_s'])
    stem=part+'_'
    S=(a[stem+'G_S_Pa'].astype('f8')+a[stem+t+'_%d_S_Pa'%kcommon].astype('f8'))/1.e6
    if ivar=='Mises':
        x,y,z,xy,xz,yz=S.transpose(2,0,1)
        sc=np.sqrt(0.5*((x-y)**2+(y-z)**2+(z-x)**2)+3*(xy**2+xz**2+yz**2))
    else:
        A=S[...,[0,3,4,3,1,5,4,5,2]].reshape(S.shape[:2]+(3,3))
        sc=np.linalg.eigvalsh(A)[...,-1]
    i,j=np.unravel_index(sc.argmax(),sc.shape)
    assert int(a[stem+'elements'][i])==int(target['element'])==rec['element']
    assert j+1==int(target['ip'])==rec['integration_point']
    assert rec['ip_count']==sc.size
    peak=float(sc[i,j]);err=abs(peak*1.e6-rec['ip_peak_Pa'])
    assert abs(peak-fullval(true_peak))<1.e-6 and err<40. and abs(peak-measure(q))<1.e-6 and abs(peak-float(target['value_signed_MPa']))<1.e-6
    im=np.asarray(Image.open(f).convert('RGB'))
    assert im.shape==(1400,1800,3) and (np.ptp(im[:,560:,:],axis=2)>24).sum()>40000
    proof[f.name]=digest(f)
    assert proof[f.name] not in ref['sha256'].values()
    verified.append({**rec,'npz_MPa':peak,'history_MPa':measure(q),'viewer_error_Pa':err,'common_frame':kcommon,'frames_reviewed':count})
assert len(set(proof.values()))==len(proof)
for fn in ('viewer_single.py','viewer_receipt.txt','stress_view.json','check_single_v2.py'):
    proof[fn]=digest(fn)
save('viewer_proof.json',json.dumps({'source':source['version'],'model':source['model'],'sha256':proof,'checks':verified},indent=2,allow_nan=False)+'\n')
summary=io.StringIO(newline='')
cols='load part step frame t_s common_s common_frame invariant npz_MPa element integration_point ip_count viewer_error_Pa file'.split()
w=csv.DictWriter(summary,fieldnames=cols,extrasaction='ignore',lineterminator='\n')
w.writeheader();w.writerows(verified)
save('map_peaks.csv',summary.getvalue())
print('PASS',len(verified),'maximum difference Pa',max(r['viewer_error_Pa'] for r in verified))

