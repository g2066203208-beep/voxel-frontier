"""Generate standalone, hash-checked native Abaqus input candidates from the exact A100/IR120 parents.
No native FE solver is called. Reuse verified 7-degree rare-earthquake pairs. All amplitudes retain SI and their original signs.
"""
from pathlib import Path as P
import argparse,csv,hashlib,io,json,os,re,shutil,zipfile
import numpy as np
PARENTS={
 'A100':('913205841','4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62','d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd','f20dcb42a3be510861cdaf20bddf62463a7a1e973747c183c33974f0249ab2fa'),
 'IR120':('913206837','2a00d452a38850b5bebdab3e47761511dbbfa23572f7ebbd740b75500ffa25e4','1487db866106b62d027538055bc8961c110e8c447276d5a35e5eda4d4684a2c0','a7952e85687b741b6f73c54da90a0921cde559cf63605b0b72f59f336ca69e27')
}
CLOAD_SHA='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
RINGS=['R46_%02d_U'%i for i in range(1,37)]
SC_ORDER=['I8R','I8D','I8F','I7R','I7D','I7F','I6R','I6D','I6F']
def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(s):return sha('\n'.join(x.strip() for x in s.splitlines() if x.strip() and not x.startswith('**')).encode())
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def table(p,rr):
    assert rr
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
def step(s,name):
    return s.split('*Step, name='+name+', perturbation',1)[1].split('*End Step',1)[0]
def stage(parents,out):
    out.mkdir(parents=True,exist_ok=False); mapping=None; receipt={}
    for model,(asset,zh,ih,ch) in PARENTS.items():
        p=parents/(model+'.zip')
        assert file_sha(p)==zh
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            n=[n for n in z.namelist() if n.lower().endswith('run.inp')];assert len(n)==1
            raw=z.read(n[0])
        assert sha(raw)==ih
        s=raw.decode('ascii').replace('\r','')
        prefix=s.split('*Step, name=E07, perturbation',1)[0]
        clean,n=re.subn(r'(?im)^\*Amplitude, name=(?:PE_[XZ]|CE_[XZ]|V(?:19|09)_[^,\n]+),[^\n]*\n[^*]+','',prefix)
        assert n==304 and clean.count('*Step,')==3 and clean.count('*Equation')==108
        assert sha(clean.encode('ascii'))==ch,(model,sha(clean.encode('ascii')),ch)
        assert '*Step, name=PT_BALANCE' in clean and '*Step, name=Gravity' in clean and '*Step, name=MODAL_30' in clean
        w=step(s,'W19'); e=step(s,'E07')
        c=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=V19_(.+)\n([^*]+)',w)
        assert len(c)==150 and len(set(x for x,_ in c))==150
        assert norm('\n'.join(x+'\n'+v for x,v in c))==CLOAD_SHA
        assert '*Base Motion' not in w and '*Cload' not in e and e.count('*Base Motion')==2
        assert '*Modal Dynamic, CONTINUE=NO' in w and '*Modal Dynamic, CONTINUE=NO' in e
        for n in RINGS:assert re.search(r'(?im)^\*Nset,\s*nset\s*=\s*'+n+r'(?=,|\s*$)',clean)
        if mapping is None:mapping=dict(c)
        else:assert mapping==dict(c)
        for fn,b in [(model+'_base.inp',clean),(model+'_wind.txt',w),(model+'_eq.txt',e)]: (out/fn).write_bytes(b.encode('ascii'))
        receipt[model]={'parent_zip_sha256':zh,'parent_inp_sha256':ih,'clean_initial_sha256':ch,'initial_steps':3,'removed_old_amplitudes':304}
    dump(out/'mapping.json',mapping);dump(out/'core_receipt.json',receipt)
    print('Both exact parent models verified; preserve PT, gravity and 30-mode extraction',flush=True)
def amplitude(b,name):
    m=re.search(rb'(?im)^\*Amplitude, name='+name.encode()+rb'(?=,|\s*$)[^\r\n]*\r?\n([^*]+)',b);assert m is not None,name
    a=np.fromstring(b','.join(l.strip().rstrip(b',') for l in m[1].strip().splitlines()),sep=',').reshape(-1,2)
    assert len(a)>1 and np.isfinite(a).all()
    return a
def wload(raw,names):
    with np.load(io.BytesIO(raw),allow_pickle=False) as q:
        t=np.asarray(q['time_s'],dtype=float);v=np.asarray(q['values'],dtype=float);ns=list(map(str,q['names']))
    assert len(ns)==150 and len(set(ns))==150 and set(ns)==set(names)
    assert t.shape==(12000,) and v.shape==(150,12000) and np.max(abs(t-np.arange(12000)*.05))<1e-8
    assert np.isfinite(v).all() and np.all(v[:,0]==0)
    return t,v[[ns.index(n) for n in names]]
def wind_block(t,v,names):
    stream=io.StringIO()
    for k,y in zip(names,v):
        stream.write('*Amplitude, name=V19_'+k+', time=STEP TIME\n')
        np.savetxt(stream,np.c_[t,y],fmt=['%.3f','%.16e'],delimiter=',')
    b=stream.getvalue().encode('ascii')
    # Independent numeric readback of every channel and every row.
    check=list(re.finditer(rb'(?m)^\*Amplitude, name=V19_(\w+), time=STEP TIME\n([^*]+)',b))
    assert len(check)==150
    for i,m in enumerate(check):
        assert m[1].decode()==names[i]
        a=np.fromstring(b','.join(m[2].strip().splitlines()),sep=',').reshape(-1,2)
        assert np.max(abs(a[:,0]-t))<1e-8 and np.array_equal(a[:,1],v[i])
    return b
def assemble(core,model,kind,name,duration,block):
    base=(core/(model+'_base.inp')).read_text('ascii')
    assert sha(base.encode('ascii'))==PARENTS[model][3]
    body=(core/(model+'_'+kind+'.txt')).read_text('ascii')
    old='248.995' if kind=='eq' else '278.995'
    body,n=re.subn(r'(?m)^0\.005,'+re.escape(old)+r'\s*$',f'0.005,{duration:.3f}',body);assert n==1
    # Same verified native output basis as I7R, 36 ring means, four local material regions.
    # Wind field .25s for storage control, RNA .005s and selected plate history .05s.
    at=body.lower().find('*output, history');assert at>=0
    body=body[:at]+''.join('*Node Output, nset='+n+'\nU,A\n' for n in RINGS)+body[at:]
    body=body.replace('frequency=200','frequency='+('10' if kind=='eq' else '50'))
    if kind=='eq':body=body.replace('*Output, history, frequency=10','*Output, history, frequency=1')
    if kind=='wind':
        c=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=V19_(.+)\n([^*]+)',body)
        assert len(c)==150 and norm('\n'.join(x+'\n'+y for x,y in c))==CLOAD_SHA
        assert '*Base Motion' not in body and block.count(b'*Amplitude,')==150
    else:assert body.count('*Base Motion')==2 and '*Cload' not in body and block.count(b'*Amplitude,')==2
    assert '*Modal Dynamic, CONTINUE=NO' in body
    p=base.encode('ascii').replace(b'*Step, name=PT_BALANCE',block+b'*Step, name=PT_BALANCE',1)
    assert p.replace(block,b'',1)==base.encode('ascii')
    out=p+('*Step, name='+name+', perturbation'+body+'*End Step\n').encode('ascii')
    assert out.count(b'*Step,')==4 and out.count(b'*End Step')==4 and out.count(b'*Equation')==108
    assert b'*Include' not in out and out.count(b'*Modal Dynamic')==1
    return out
def copy_core(core,out):
    shutil.copytree(core,out/'core')
    shutil.copy2(P(__file__),out/'prepare_native.py')
def pack(out,zipout):
    with zipfile.ZipFile(zipout,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(zipout) as z:assert z.testzip() is None
def manual(out,kind):
    (out/'README.txt').write_text('Native Abaqus/Standard candidate preparation only. No Abaqus solve or Data Check was invoked in CI. On the D: drive extract this package. Use Python 3.11 + NumPy (no -O): python prepare_native.py materialize --package . --case CASE_ID --model A100 --dest D:/WT52/new_job . Replace CASE_ID with queue.csv case_id; repeat IR120 only as justified. The script writes one standalone run.inp and verifies its exact generated SHA256. Use Abaqus Data Check first, review .dat/.msg, then use licensed Abaqus on your machine. Preserve old results. The seven I7R pairs are reused by numerical input equivalence, not resubmitted. Initial state and mode extraction inherited; all candidate steps independent, linear perturbation. Wind loads use 0.05 s input and 0.005 s analysis steps, 599.95 s interval; .25 s field output is storage-conscious screening, not guaranteed .05 s stress extrema. Earthquake fields use .05 s. Full tower 36 rings U,A and local C31/steel01/flange/PT stress, not full-field stress at every segment. Native data check and full field/nonlinear controller verification remain. A100/IR120 fixed orientation, same CLOAD projection, no fatigue. Do not multiply the existing wind ramp again. No normative design or failure certification.\n',encoding='utf8')
def seismic(src,core,proof,out):
    out.mkdir(parents=True,exist_ok=False);copy_core(core,out)
    (out/'inputs').mkdir();(out/'priority').mkdir()
    mm=rows(src/'63_input_manifest.csv'); assert len(mm)==63
    group={g['scenario']:g for g in js(src/'exact_spectrum_summary.json')['groups']}
    reuse={r['frozen_sha256'] for r in rows(proof)}
    assert len(reuse)==7 and all(float(r['max_actual_difference_mps2'])<1e-6 for r in rows(proof))
    records={}; aliases=[]; q=[]; data={}
    for sc in SC_ORDER:
        grp=[r for r in mm if r['scenario']==sc];assert len(grp)==7 and group[sc]['pass_20pct']
        p=src/grp[0]['archive'];assert file_sha(p)==group[sc]['archive_sha256']
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            for r in grp:
                raw=z.read(r['member']);h=sha(raw);assert h==r['member_sha256']
                a=amplitude(raw,'PE_X');b=amplitude(raw,'PE_Z');n=int(r['npts']);t=np.arange(n)*.005
                assert len(a)==len(b)==n and np.max(abs(a[:,0]-t))<1e-8 and np.array_equal(a[:,0],b[:,0])
                assert abs(t[-1]-float(r['end_time_s']))<1e-8
                assert abs(np.max(abs(a[:,1]))-float(r['PGA_X_mps2']))<1e-8 and abs(np.max(abs(b[:,1]))-float(r['PGA_Z_mps2']))<1e-8
                cid=records.setdefault(h,sc+'_'+r['record_id'])
                state='REUSE_VERIFIED_I7R' if h in reuse else 'PREPARE_NATIVE'
                aliases.append(dict(scenario=sc,record_id=r['record_id'],source_record=r['source_record_key'],input_sha256=h,case_id=cid,state=state,end_s=r['end_time_s']))
                if h not in reuse and h not in data:
                    data[h]=(cid,raw,r)
    assert len(records)==41 and len(data)==34 and reuse<=set(records)
    for h,(cid,raw,r) in data.items():
        f='inputs/'+cid+'.inc';(out/f).write_bytes(raw)
        for model in PARENTS:
            deck=assemble(core,model,'eq','E_'+cid,float(r['end_time_s']),raw)
            rec=dict(case_id=cid,model=model,kind='eq',step='E_'+cid,duration_s=r['end_time_s'],input_file=f,input_sha256=h,deck_sha256=sha(deck),deck_bytes=len(deck),state='TEXT_AUDITED_NOT_NATIVE_CHECKED')
            q.append(rec)
            if cid.startswith('I8R_'):
                (out/'priority'/(cid+'_'+model+'.inp')).write_bytes(deck)
    assert len(q)==68 and sum(r['case_id'].startswith('I8R_') for r in q)==12
    table(out/'aliases63.csv',aliases);table(out/'queue.csv',q)
    for n in ['63_input_manifest.csv','exact_spectrum_summary.json','BF8_nine_scenarios_summary.csv']:shutil.copy2(src/n,out/n)
    shutil.copy2(proof,out/'I7R_reuse_verified.csv')
    dump(out/'completion.json',dict(frozen_rows=63,unique_input_hashes=41,reused_input_hashes=7,reused_native_results=14,new_unique_input_hashes=34,candidate_decks=68,ready_priority_I8R_decks=12,native_datacheck=False,native_solver=False))
    manual(out,'eq');print('Seismic complete: 63 rows, 41 unique, 34 remaining, 68 exact text candidates, 12 I8R standalone INPs',flush=True)
def read_bundle(rep,incoming):
    aid=rep['source_artifact'];p=incoming/aid['name']/(rep['case_id']+'.zip')
    if not p.is_file():
        hits=list((incoming/aid['name']).rglob(rep['case_id']+'.zip'));assert len(hits)==1,(p,hits);p=hits[0]
    assert file_sha(p)==rep['bundle_sha256']
    assert rep['state']=='VERIFIED_TRANSFER' and rep['transfer']['name_count']==150 and rep['transfer']['time_count']==12000
    with zipfile.ZipFile(p) as z:
        b=z.read('loads.npz');assert sha(b)==rep['mapped_npz_sha256']==rep['member_sha256']['loads.npz']
    return b
def wind_cases(src,incoming,speed):
    e=src/'openfast/iec-expanded'
    old=e/'priority-results/51299767705'
    if speed==25:
        for kind in ['NTM','1ETM']:
            for i in range(1,7):
                cid='U25_'+kind+'_S%02d'%i
                rep=js(old/'old-sweep-receipts'/(cid+'.json'))
                assert rep['case_id']==cid and rep['controller_state']=='BOUNDARY_CONDITIONAL_REVIEW'
                yield cid,kind,0,i,read_bundle(rep,incoming),rep['source_artifact']['id'],rep['BTS_preflight']['bts_sha256']
    else:
        model,yaw=('1EWM1',20) if speed==40 else ('1EWM50',8)
        for i in range(1,7):
            for sign in [-1,1]:
                cid='U%d_%s_S%02d_Y%s%d'%(speed,model,i,'M' if sign<0 else 'P',yaw)
                if i==1 and sign==1:
                    p=src/'iec-wind-audit/parked-supplement-results'/str(speed)
                    rep=js(p/('EWM_%d_report.json'%speed));f=p/('EWM_%d_150ch.npz'%speed)
                    b=f.read_bytes();assert sha(b)==rep['load_npz_sha256'] and rep['samples']==12000
                    wf=rep['wind_field'];assert wf['same_run_verified'] and wf['bts_sha256_before_openfast']==wf['bts_sha256_after_openfast']
                    aid=17626597283 if speed==40 else 17626588654
                    h=wf['bts_sha256_before_openfast']
                elif i==1:
                    p=old/cid;rep=js(p/'report.json');b=(p/'loads.npz').read_bytes()
                    assert sha(b)==rep['mapped_npz_sha256'] and rep['state']=='VERIFIED_TRANSFER'
                    h=rep['BTS_preflight']['bts_sha256'];aid=17651400708 if speed==40 else 17651735789
                else:
                    rep=js(e/'sixseed-results/51336939541'/cid/'report.json')
                    b=read_bundle(rep,incoming);h=rep['BTS_preflight']['bts_sha256'];aid=rep['source_artifact']['id']
                yield cid,model,sign*yaw,i,b,aid,h
def wind(src,core,incoming,speed,rom,method,out):
    import sys
    sys.path.insert(0,str(method))
    from bf8_pair import BF8,ROM,peaks,wind_data
    for n,h in ROM.items():assert file_sha(rom/n)==h
    model=BF8(rom/'inputs')
    out.mkdir(parents=True,exist_ok=False);copy_core(core,out);(out/'inputs').mkdir()
    names=list(js(core/'mapping.json'));assert set(names)==set(model.names)
    mapping=rows(src/'abaqus-highwind-preparation/results/51351267642/channel_mapping.csv')
    m=[r for r in mapping if r['model']=='A100'];assert len(m)==150 and {r['channel'] for r in m}==set(names)
    meta={r['channel']:r for r in m}; rows_out=[];q=[];pairs={}
    for cid,kind,yaw,seed,raw,aid,h in wind_cases(src,incoming,speed):
        t,v=wload(raw,names);b=wind_block(t,v,names)
        # Actual reference-section external actions (mapped loads after original ramp; not internal forces).
        F=np.zeros((len(t),3));M=np.zeros_like(F);Fj=F.copy();Mj=M.copy()
        for k,y in zip(names,v):
            r=meta[k];d=int(r['dof']);w=float(r['resultant_multiplier'])
            pos=np.array([float(r['centroid_'+axis+'_m']) for axis in 'XYZ'])
            a=np.zeros_like(F);a[:,(d-1)%3]=w*y
            upper=k.startswith('R55_') or int(k.split('_')[1])>=32
            if d<=3:
                F+=a;M+=np.cross(pos,a)
                if upper:Fj+=a;Mj+=np.cross(pos-np.array([0.,112.,0.]),a)
            else:
                M+=a
                if upper:Mj+=a
        fw=model.wind_force(wind_data(model.names,t,v,names));resp=model.solve(fw);other=model.solve(fw,independent=True)
        err=float(np.max(np.abs(resp-other)/np.maximum(1,np.max(np.abs(resp),axis=0))))
        assert err<1e-6
        vpk,ti,pt=peaks(resp)
        f='inputs/'+cid+'.npz';(out/f).write_bytes(raw)
        for md in PARENTS:
            deck=assemble(core,md,'wind','W_'+cid,float(t[-1]),b)
            q.append(dict(case_id=cid,model=md,kind='wind',step='W_'+cid,duration_s=f'{t[-1]:.3f}',input_file=f,input_sha256=sha(raw),deck_sha256=sha(deck),deck_bytes=len(deck),state='TEXT_AUDITED_NOT_NATIVE_CHECKED'))
        rows_out.append(dict(case_id=cid,speed_mps=speed,wind_model=kind,yaw_deg=yaw,seed_index=seed,input_npz_sha256=sha(raw),bts_sha256=h,source_artifact_id=aid,base_Fh_peak_N=float(np.hypot(F[:,0],F[:,2]).max()),base_Mh_peak_Nm=float(np.hypot(M[:,0],M[:,2]).max()),joint_Fh_peak_N=float(np.hypot(Fj[:,0],Fj[:,2]).max()),joint_Mh_peak_Nm=float(np.hypot(Mj[:,0],Mj[:,2]).max()),BF8_U_m=vpk[0],BF8_A_mps2=vpk[1],BF8_PT_increment_MPa=vpk[2],BF8_U_peak_s=ti[0]*.005,BF8_A_peak_s=ti[1]*.005,BF8_PT_peak_s=ti[2]*.005,BF8_PT_index=pt,independent_solution_error=err))
        if speed in (40,50):pairs.setdefault(seed,[]).append(h)
        print(cid,'verified 150x12000 values and 2 candidate decks, BF8',vpk,flush=True)
    assert len(rows_out)==12 and len(q)==24 and len({r['input_npz_sha256'] for r in rows_out})==12
    if speed in (40,50):assert len(pairs)==6 and all(len(x)==2 and x[0]==x[1] for x in pairs.values())
    controls=[]
    for key in sorted({(r['wind_model'],r['yaw_deg']) for r in rows_out}):
        members=[r for r in rows_out if (r['wind_model'],r['yaw_deg'])==key]
        assert len(members)==6
        for metric in ['BF8_U_m','BF8_A_mps2','BF8_PT_increment_MPa','joint_Mh_peak_Nm','joint_Fh_peak_N']:
            best=max(members,key=lambda x:x[metric]);controls.append(dict(wind_model=key[0],yaw_deg=key[1],metric=metric,case_id=best['case_id'],peak=best[metric],sample_count=len(members)))
    table(out/'wind_screen.csv',rows_out);table(out/'controls.csv',controls);table(out/'queue.csv',q)
    dump(out/'completion.json',dict(speed_mps=speed,verified_input_cases=12,verified_value_count=12*150*12000,candidate_decks=24,selected_union=len({r['case_id'] for r in controls}),BF8_damping=0.01,native_datacheck=False,native_solver=False,model_scope='BF8 is screening only; 25 m/s conditional continuous generation, 40/50 locked parked; rotor+separate tower drag one-way loads. No new OpenFAST solve or native FE solve.'))
    manual(out,'wind')
def materialize(package,cid,model,dest):
    hit=[r for r in rows(package/'queue.csv') if r['case_id']==cid and r['model']==model];assert len(hit)==1
    r=hit[0];raw=(package/r['input_file']).read_bytes();assert sha(raw)==r['input_sha256']
    core=package/'core';kind=r['kind']
    if kind=='wind':
        names=list(js(core/'mapping.json'));t,v=wload(raw,names);block=wind_block(t,v,names)
    else:block=raw
    b=assemble(core,model,kind,r['step'],float(r['duration_s']),block)
    assert sha(b)==r['deck_sha256'],('generated SHA mismatch',sha(b),r['deck_sha256'])
    dest.mkdir(parents=True,exist_ok=False);(dest/'run.inp').write_bytes(b);dump(dest/'input_receipt.json',r)
    print('Standalone INP text verified:',dest/'run.inp',sha(b))
def main():
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('stage');p.add_argument('parents',type=P);p.add_argument('out',type=P)
    p=sub.add_parser('seismic');p.add_argument('source',type=P);p.add_argument('core',type=P);p.add_argument('proof',type=P);p.add_argument('out',type=P);p.add_argument('zip',type=P)
    p=sub.add_parser('wind');p.add_argument('source',type=P);p.add_argument('core',type=P);p.add_argument('incoming',type=P);p.add_argument('speed',type=int,choices=[25,40,50]);p.add_argument('rom',type=P);p.add_argument('method',type=P);p.add_argument('out',type=P);p.add_argument('zip',type=P)
    p=sub.add_parser('materialize');p.add_argument('--package',type=P,required=True);p.add_argument('--case',required=True);p.add_argument('--model',choices=list(PARENTS),required=True);p.add_argument('--dest',type=P,required=True)
    q=a.parse_args()
    if q.cmd=='stage':stage(q.parents,q.out)
    elif q.cmd=='seismic':seismic(q.source,q.core,q.proof,q.out);pack(q.out,q.zip)
    elif q.cmd=='wind':wind(q.source,q.core,q.incoming,q.speed,q.rom,q.method,q.out);pack(q.out,q.zip)
    else:materialize(q.package,q.case,q.model,q.dest)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not use -O')
    main()
