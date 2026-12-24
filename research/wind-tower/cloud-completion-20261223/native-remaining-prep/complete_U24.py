"""Recalculate only the missing U24 NTM load record, then pair with verified U24 ETM.
Use the exact archived TurbSim parameters and pinned OpenFAST source setup.
No change to old results, no reuse of historical rotor loads with a new BTS.
"""
from pathlib import Path as P
import csv,hashlib,io,json,os,re,shutil,struct,subprocess,sys,zipfile
import numpy as np
import prepare_native as pn

def sha(p):return pn.file_sha(p)
def readj(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def canonical(p,h):
    b=p.read_bytes()
    for a in (b,b.replace(b'\r\n',b'\n'),b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')):
        if hashlib.sha256(a).hexdigest()==h:return a
    raise ValueError(('Cannot restore exact historical input bytes',str(p),h))
def solve(exe,args,cwd,log,timeout,marker):
    with log.open('xb') as f:
        q=subprocess.run([str(exe),*args],cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    assert q.returncode==0 and marker in log.read_text(errors='replace'),str(log)
def main(data,method,history,core,etm,root,out):
    data,method,history,core,etm,root,out=[x.resolve() for x in (data,method,history,core,etm,root,out)]
    root.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    key='native-full-24-NTM';w=root/key;w.mkdir()
    sys.path[:0]=[str(method),str(method/'new21/wind')]
    import native
    import transfer_new_wind as tx
    old=readj(history/'wind.json');oldfast=readj(history/'fast.json');oldtx=readj(history/'transfer.json')
    assert old['key']==oldfast['key']==oldtx['key']==key
    assert old['URef_mps']==24 and old['seed']==20261124 and old['model']=='NTM'
    for name,(_,_,h) in native.binaries.items():
        p=root/'bin'/('alt_'+name);p.parent.mkdir(exist_ok=True)
        shutil.copyfile(data/'bin'/p.name,p);assert sha(p)==h
    for n in ('original-inputs.zip','source_receipt.json'):
        p=root/'sources/blade-aero'/n;p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(data/'sources/blade-aero'/n,p)
    inp=canonical(history/'case.inp',old['input_sha256'])
    assert re.search(rb'(?m)^24\s+URef\s',inp)
    (w/'case.inp').write_bytes(inp)
    os.chdir(root)
    solve(root/'bin/alt_TurbSim_x64.exe',['case.inp'],w,w/'TurbSim.log',3600,'TurbSim terminated normally')
    bts=w/'case.bts';h=sha(bts)
    with bts.open('rb') as f:head=struct.unpack('<h4i6f6fi',f.read(70))
    assert head[:5]==(8,51,51,16,14000) and abs(head[7]-.05)<1e-7 and abs(head[8]-24)<2e-6
    assert bts.stat().st_size==70+head[-1]+head[4]*3*(head[1]*head[2]+head[3])*2
    dump(w/'wind.json',dict(key=key,input_sha256=sha(w/'case.inp'),bts_sha256=h,binary_sha256=sha(root/'bin/alt_TurbSim_x64.exe'),URef_mps=24.,seed=old['seed'],model='NTM',historical_bts_sha256=old['bts_sha256'],same_as_historical_bytes=h==old['bts_sha256']))
    native.prep(key);case=w/'case'
    os.link(bts,case/'new_wind.bts');assert sha(case/'new_wind.bts')==h
    solve(root/'bin/alt_openfast_x64.exe',['DTU_10MW_RWT.fst'],case,w/'openfast.log',5400,'OpenFAST terminated normally')
    assert sha(bts)==sha(case/'new_wind.bts')==h
    native.audit(key);tx.compute(data,root,key)
    fast=readj(w/'fast.json');transfer=readj(w/'transfer.json')
    assert fast['bts_sha256']==transfer['bts_sha256']==h
    assert sha(case/'DTU_10MW_RWT.outb')==fast['outb_sha256']==transfer['outb_sha256']
    loads=root/(key+'.npz');assert sha(loads)==transfer['loads_sha256']
    assert transfer['name_count']==150 and transfer['time_count']==12000
    assert sha(w/'paired_endpoint_loads.npz')==transfer['endpoint_sha256']
    # New, synchronized replacement; retain old history and compare statistics, not pointwise identity.
    hist={r['channel']:r for r in pn.rows(history/'columns.csv')}
    new=pn.rows(w/'columns.csv');assert len(hist)==len(new)==150
    comparison=[]
    for r in new:
        n=r['channel'];before=float(hist[n]['peak_abs']);after=float(r['peak_abs'])
        comparison.append(dict(channel=n,old_peak_abs=before,new_peak_abs=after,change_pct=(100*(after/before-1) if before else None)))
    pn.table(out/'historical_peak_comparison.csv',comparison)
    # Prepare both NTM and existing ETM using already validated parent cores.
    rep=next(x for x in readj(etm/'verified_reports.json') if x['speed_mps']==24)
    ep=etm/'raw_transfer_24_mps.zip';assert sha(ep)==rep['raw_archive_sha256']
    with zipfile.ZipFile(ep) as z:
        assert z.testzip() is None
        hits=[n for n in z.namelist() if n.endswith('.npz')]
        eraw=None
        for n in hits:
            b=z.read(n)
            if hashlib.sha256(b).hexdigest()==rep['transfer']['loads_sha256']:eraw=b;break
        assert eraw is not None
    package=out/'native_package';package.mkdir();pn.copy_core(core,package);(package/'inputs').mkdir()
    names=list(pn.js(core/'mapping.json'));q=[];screens=[]
    from bf8_pair import BF8,ROM,peaks,wind_data
    rom=method.parents[1]/'simplified-study/2026-12-03'
    for fn,digest in ROM.items():assert sha(rom/fn)==digest
    mdl=BF8(rom/'inputs')
    for cid,raw in [('U24_NTM_S01_SYNC',loads.read_bytes()),('U24_1ETM_S01_REUSE',eraw)]:
        t,v=pn.wload(raw,names);block=pn.wind_block(t,v,names)
        f='inputs/'+cid+'.npz';(package/f).write_bytes(raw)
        for md in pn.PARENTS:
            b=pn.assemble(core,md,'wind','W_'+cid,float(t[-1]),block)
            q.append(dict(case_id=cid,model=md,kind='wind',step='W_'+cid,duration_s=f'{t[-1]:.3f}',input_file=f,input_sha256=hashlib.sha256(raw).hexdigest(),deck_sha256=hashlib.sha256(b).hexdigest(),deck_bytes=len(b),state='TEXT_AUDITED_NOT_NATIVE_CHECKED'))
        fw=mdl.wind_force(wind_data(mdl.names,t,v,names));y=mdl.solve(fw);y2=mdl.solve(fw,independent=True)
        err=float(np.max(abs(y-y2)/np.maximum(1,np.max(abs(y),axis=0))));assert err<1e-6
        vals,ti,pt=peaks(y)
        screens.append(dict(case_id=cid,BF8_U_m=vals[0],BF8_A_mps2=vals[1],BF8_PT_increment_MPa=vals[2],U_peak_s=ti[0]*.005,A_peak_s=ti[1]*.005,PT_peak_s=ti[2]*.005,PT_index=pt,dual_algorithm_relative_error=err))
    pn.table(package/'queue.csv',q);pn.table(out/'BF8_24_screen.csv',screens);shutil.copyfile(out/'BF8_24_screen.csv',package/'BF8_24_screen.csv')
    pn.manual(package,'wind')
    # Materialize one candidate and hash-check; no native solver invoked.
    pn.materialize(package,q[0]['case_id'],q[0]['model'],out/'readback')
    shutil.rmtree(out/'readback')
    pn.pack(package,out/'R52_U24_NTM_ETM_native_inputs.zip')
    # Retain full BTS once, native inputs and OUTB, solver logs, tower arrays and receipts.
    # Do not duplicate the hard-linked BTS or controller/debug binaries in the evidence zip.
    bundle=out/'R52_U24_NTM_synchronized_evidence.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for p in sorted(w.rglob('*')):
            if p.is_file() and p.name not in ('new_wind.bts','libdiscon.dll') and p.suffix.lower() not in ('.dbg','.dll','.exe','.hh','.twr','.ech'):
                z.write(p,'native/'+p.relative_to(w).as_posix())
        z.write(loads,'loads.npz')
        z.write(out/'historical_peak_comparison.csv','historical_peak_comparison.csv')
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None
        for n,d in [('native/case.bts',h),('native/case/DTU_10MW_RWT.outb',fast['outb_sha256']),('loads.npz',transfer['loads_sha256'])]:
            with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==d
    rec=dict(status='U24_NTM_SYNCHRONIZED_TRANSFER_VERIFIED',new_openfast_solves=1,new_turbsim_solves=1,
        original_ntm_result_preserved=True,original_bts_sha256=old['bts_sha256'],actual_bts_sha256=h,
        historical_input_sha256=old['input_sha256'],actual_input_sha256=sha(w/'case.inp'),
        old_outb_sha256=oldfast['outb_sha256'],actual_outb_sha256=fast['outb_sha256'],
        load_npz_sha256=transfer['loads_sha256'],wind=readj(w/'wind.json'),fast=fast,transfer=transfer,tower=readj(w/'tower.json'),
        ETM_reused=True,ETM_input_npz_sha256=rep['transfer']['loads_sha256'],verified_cases=2,
        verified_values=3600000,candidate_decks=4,native_datacheck=False,native_solve=False,
        artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (bundle,out/'R52_U24_NTM_ETM_native_inputs.zip')},
        scope='One new synchronized 24 m/s NTM sample from unchanged historical inputs, existing 24 m/s ETM reused. New realization distinct from old if hash differs. One-way aero + stationary tower drag; conditional generation, not certified cut-out or complete IEC certification. BF8 screening is not Abaqus response.')
    dump(out/'completion.json',rec);pn.table(out/'queue.csv',q)
    print(json.dumps(rec,indent=2,ensure_ascii=False),flush=True)
if __name__=='__main__':main(*map(P,sys.argv[1:]))
