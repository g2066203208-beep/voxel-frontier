"""Create exactly one A100 candidate INP, with no solver execution.

Usage:
 python build_single_native_case.py A100/run.inp OUTPUT eq SEISMIC_RESULTS I7R N01
 python build_single_native_case.py A100/run.inp OUTPUT wind WIND_RESULTS 40
The original A100 ZIP or its exact INP is required. No alternate parent admitted.
"""
from pathlib import Path as P
import argparse,csv,hashlib,json,re,zipfile
import numpy as np
PARENT='d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd'
ZIP_SHA='4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62'
CLOAD_SHA='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return sha('\n'.join(l.strip() for l in s.splitlines() if l.strip() and not l.startswith('**')).encode())
def readj(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def split_parent(p):
    b=p.read_bytes()
    if p.suffix.lower()=='.zip':
        assert sha(b)==ZIP_SHA
        with zipfile.ZipFile(p) as z:
            files=[n for n in z.namelist() if n.lower().endswith('run.inp')]
            assert len(files)==1
            b=z.read(files[0])
    assert sha(b)==PARENT,'wrong A100 parent SHA256'
    s=b.decode('ascii').replace('\r','')
    prefix,tail=s.split('*Step, name=E07, perturbation',1)
    clean,count=re.subn(r'(?im)^\*Amplitude, name=(?:PE_[XZ]|CE_[XZ]|V(?:19|09)_[^,\n]+),[^\n]*\n[^*]+','',prefix)
    assert count==304 and clean.count('*Step,')==3 and clean.count('*Equation')==108
    assert '*Step, name=PT_BALANCE' in clean and clean.count('*End Step')==3
    eq=tail.split('*End Step',1)[0]
    w=s.split('*Step, name=W09, perturbation',1)[1].split('*End Step',1)[0]
    assert '*Modal Dynamic, CONTINUE=NO' in eq and '*Modal Dynamic, CONTINUE=NO' in w
    c=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=V09_(.+)\n([^*]+)',w)
    assert len(c)==150 and len(set(x for x,_ in c))==150
    assert norm('\n'.join(x+'\n'+y for x,y in c))==CLOAD_SHA
    assert '*Cload' not in eq and '*Base Motion' not in w
    assert '*Base Motion, dof=1, type=ACCELERATION, amplitude=PE_X' in eq
    assert '*Base Motion, dof=3, type=ACCELERATION, amplitude=PE_Z' in eq
    return clean,eq,w,c
def duration(step,old,new):
    step,n=re.subn(r'(?m)^0\.005,'+re.escape(old)+r'\s*$',f'0.005,{new:.3f}',step)
    assert n==1
    return step
def read_amp(b,name):
    s=b.decode('ascii')
    m=re.search(r'(?mi)^\*Amplitude,[^\n]*\bname\s*=\s*'+name+r'(?:,|\s*$)[^\n]*\n([^*]+)',s)
    a=np.fromstring(','.join(x.strip().rstrip(',') for x in m[1].strip().splitlines()),sep=',').reshape(-1,2)
    return a
def prepare(parent,out,kind,result,selection,record=None):
    clean,eq,w,c=split_parent(parent)
    meta={'status':'INPUT PREPARED ONLY; no Abaqus run or Data Check','parent_deck_sha256':PARENT,'source_structure_without_old_external_amplitudes_sha256':sha(clean.encode('ascii')),'equations':108,'prior_steps':3,'old_amplitudes_removed':304,'analysis':'A100 original 30-mode perturbation model; inherited damping and output'}
    if kind=='eq':
        assert record is not None
        with (result/'63_input_manifest.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
        hit=[r for r in rows if r['scenario']==selection and r['record_id']==record];assert len(hit)==1
        r=hit[0];sc=next(x for x in readj(result/'exact_spectrum_summary.json')['groups'] if x['scenario']==selection)
        # Do not silently admit a frozen group which fails its updated direct spectrum check.
        assert sc['pass_20pct'],'HOLD: frozen seven-record modal spectrum no longer passes'
        p=result/r['archive'];assert sha(p.read_bytes())==sc['archive_sha256']
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None;b=z.read(r['member'])
        assert sha(b)==r['member_sha256']
        x,z=read_amp(b,'PE_X'),read_amp(b,'PE_Z');n=int(r['npts']);t=np.arange(n)*.005
        assert np.array_equal(x[:,0],z[:,0]) and np.max(abs(x[:,0]-t))<1e-8
        assert len(x)==len(z)==n and abs(t[-1]-float(r['end_time_s']))<1e-8
        assert abs(abs(x[:,1]).max()-float(r['PGA_X_mps2']))<1e-9
        assert abs(abs(z[:,1]).max()-float(r['PGA_Z_mps2']))<1e-9
        name='E_'+selection+'_'+record
        block=b.decode('ascii')
        step=duration(eq,'248.995',t[-1])
        assert step.count('*Base Motion')==2 and '*Cload' not in step
        meta.update(case=name,source=r,group_spectral_max_abs_pct=sc['ten_period_max_abs_pct'],duration_s=float(t[-1]),dt_s=.005)
    elif kind=='wind':
        assert record is None
        speed=int(selection);assert speed in (40,50)
        rep=readj(result/f'EWM_{speed}_report.json')
        p=result/f'EWM_{speed}_150ch.npz'
        assert sha(p.read_bytes())==rep['load_npz_sha256'] and rep['speed_mps']==speed
        wf=rep['wind_field']
        if wf['openfast_rerun']:
            assert wf['same_run_verified'] and wf['bts_sha256_before_openfast']==wf['bts_sha256_after_openfast']
        else:
            assert re.fullmatch('[0-9a-f]{64}',wf['original_bts_sha256'])
        assert rep['samples']==12000
        with np.load(p,allow_pickle=False) as q:
            t=q['time_s'];names=list(map(str,q['names']));v=q['values']
        assert set(names)=={x for x,_ in c} and v.shape==(150,12000) and np.isfinite(v).all()
        assert np.max(abs(t-np.arange(12000)*.05))<1e-8 and np.all(v[:,0]==0)
        block=''.join('*Amplitude, name=V09_'+nm+', time=STEP TIME\n'+''.join(f'{a:.3f},{b:.16e}\n' for a,b in zip(t,row)) for nm,row in zip(names,v))
        name='W_EWM'+str(speed)
        step=duration(w,'278.995',t[-1])
        assert step.count('*Cload')==150 and '*Base Motion' not in step
        meta.update(case=name,source_npz_sha256=sha(p.read_bytes()),duration_s=float(t[-1]),dt_s=.005,channel_count=150,notes='One-way historical fixed RNA reference, nominal hub offset; no tower aero double-counting. Native local precheck required.')
    else:raise ValueError(kind)
    p1=clean.replace('*Step, name=PT_BALANCE',block+'*Step, name=PT_BALANCE',1)
    assert p1.replace(block,'',1)==clean
    deck=(p1+'*Step, name='+name+', perturbation'+step+'*End Step\n').encode('ascii')
    assert deck.count(b'*Step,')==4 and deck.count(b'*End Step')==4 and deck.count(b'*Equation')==108
    assert deck.count(b'*Modal Dynamic')==1
    out.mkdir(parents=True,exist_ok=False)
    (out/'run.inp').write_bytes(deck)
    meta.update(deck_sha256=sha(deck),bytes=len(deck),native_data_check='NOT_RUN')
    (out/'input_receipt.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    assert sha((out/'run.inp').read_bytes())==meta['deck_sha256']
    print(json.dumps(meta,ensure_ascii=False,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('parent',type=P);a.add_argument('output',type=P)
    a.add_argument('kind',choices=['eq','wind']);a.add_argument('results',type=P)
    a.add_argument('selection');a.add_argument('record',nargs='?')
    q=a.parse_args();prepare(q.parent,q.output,q.kind,q.results,q.selection,q.record)
