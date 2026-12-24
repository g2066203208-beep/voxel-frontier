"""Complete V2 preflight of the six representative operating wind speed pairs.
No TurbSim, OpenFAST or Abaqus solver calls. Reconstruct historical loads from the
accepted independent audit or use the exact verified U15/U24 input package.
"""
from pathlib import Path as P
import argparse,hashlib,json,shutil,zipfile
import prepare_native as pn
import prepare_output_v2 as ov
def fsha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(speed,cores,exported,incoming,out):
    assert speed in ('9.343881','10','11.4','15','19.20214','24')
    if speed in ('15','24'):
        expected={'15':'543114a97ee840cb723f04d6ecc85411cba6aadf8199418e5b8b496e01200d95','24':'2f9d9bdc4835b46b8ae36fb48d00738a1fd9a9de5460701db2cc415d2f2a29c5'}[speed]
        hits=[p for p in incoming.rglob('*.zip') if fsha(p)==expected];assert len(hits)==1
        with zipfile.ZipFile(hits[0]) as z:
            assert z.testzip() is None
            z.extractall('verified_input')
        q=list(P('verified_input').rglob('queue.csv'));assert len(q)==1
        shutil.copytree(q[0].parent,out)
        assert len(pn.rows(out/'queue.csv'))==4
        provenance={'source_package_sha256':expected,'source':'verified synchronized NTM and existing ETM package'}
    else:
        out.mkdir(parents=True,exist_ok=False);pn.copy_core(cores,out);(out/'inputs').mkdir();(out/'source_audit').mkdir()
        q=[];provenance={}
        names=list(pn.js(cores/'mapping.json'))
        for kind in ('NTM','ETM'):
            src='U'+speed+'_'+kind
            report=pn.js(exported/(src+'.json'))
            assert report['case_id']==src and report['state'] in ('PASS_MAPPED_ARRAY_READBACK','PASS_RECONSTRUCTED_150_PEAKS','PASS_NATIVE_BTS_RECONSTRUCTED')
            assert report['solver_rerun'] is False and report['exported_values']==1800000
            p=exported/(src+'.npz');raw=p.read_bytes();assert fsha(p)==report['exported_load_npz_sha256']
            t,v=pn.wload(raw,names);block=pn.wind_block(t,v,names)
            cid='U'+speed.replace('.','P')+'_'+('1ETM' if kind=='ETM' else kind)+'_HIST'
            f='inputs/'+cid+'.npz';(out/f).write_bytes(raw)
            shutil.copy2(exported/(src+'.json'),out/'source_audit'/(src+'.json'))
            for model in pn.PARENTS:
                b=pn.assemble(cores,model,'wind','W_'+cid,float(t[-1]),block)
                q.append(dict(case_id=cid,model=model,kind='wind',step='W_'+cid,duration_s=f'{t[-1]:.3f}',input_file=f,input_sha256=pn.sha(raw),deck_sha256=pn.sha(b),deck_bytes=len(b),state='TEXT_AUDITED_NOT_NATIVE_CHECKED'))
            provenance[kind]={'state':report['state'],'exported_load_sha256':fsha(p),'scope':report['scope']}
        assert len(q)==4;pn.table(out/'queue.csv',q);pn.manual(out,'wind')
    for name in ('prepare_output_v2.py','extract_full_v2.py','RUN_CHECK.ps1'):
        shutil.copy2(P(__file__).parent/name,out/name)
    ov.batch(out,P('upgraded'))
    rec=pn.js(P('upgraded/completion.json'));assert rec['verified_candidates']==4
    for n in ('upgrade_receipts.csv','completion.json'):shutil.copy2(P('upgraded')/n,out/n)
    shutil.copytree('upgraded/geometry',out/'geometry',dirs_exist_ok=True)
    row=pn.rows(out/'queue.csv')[0]
    ov.materialize(out,row['case_id'],row['model'],P('verified_one'),'fine')
    assert pn.js(P('verified_one/job.json'))['native_solve'] is False
    shutil.rmtree('verified_one')
    rec.update(speed_mps=float(speed),verified_wind_cases=2,verified_values=3600000,provenance=provenance,solvers_rerun=0)
    pn.dump(out/'completion.json',rec)
    pn.pack(out,P('operating-wind-v2.zip'))
    receipt=P('receipts');receipt.mkdir()
    for n in ('completion.json','queue.csv','upgrade_receipts.csv'):shutil.copy2(out/n,receipt/n)
    pn.dump(receipt/'package_receipt.json',dict(file='operating-wind-v2.zip',bytes=P('operating-wind-v2.zip').stat().st_size,sha256=fsha(P('operating-wind-v2.zip'))))
    print(rec,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('speed');p.add_argument('cores',type=P);p.add_argument('exported',type=P);p.add_argument('incoming',type=P);p.add_argument('out',type=P);a=p.parse_args();main(a.speed,a.cores,a.exported,a.incoming,a.out)
