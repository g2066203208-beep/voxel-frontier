"""Recover original native shear results from immutable diagnostic artifacts. No solver invocation."""
from pathlib import Path as P
import os, sys, json, zipfile, shutil
import numpy as np
def main(method,data,code,base,source,prior,out,seed):
    method,data,code,base,source,prior,out=(p.resolve() for p in (method,data,code,base,source,prior,out))
    sys.path[:0]=[str(P(__file__).resolve().parent),str(code),str(method),str(method/'new21/wind'),str(code.parents[1])]
    import run_shear11p4_screen as shear
    import run_batch_shard as batch
    import native
    import transfer_new_wind as transfer
    sha=shear.sha;dump=shear.dump
    bts=base/'case.bts';basepre=json.loads((base/'BTS_preflight.json').read_text())
    assert sha(bts)==basepre['bts_sha256'] and (base/'case.sum').is_file()
    out.mkdir();scratch=out/'scratch';scratch.mkdir();results=out/'bundles';results.mkdir();receipts=out/'receipts';receipts.mkdir()
    for alpha in (.1,.2,.3):
        cid=f'U11p4_NTM_S{seed:02d}_A{int(alpha*100):02d}';root=scratch/cid;root.mkdir()
        old=json.loads((prior/(cid+'.json')).read_text())
        diag=source/(cid+'_diagnostic.zip')
        assert old['state']=='FAILED_OR_HELD' and 'case.sum' in old['traceback']
        assert sha(diag)==old['diagnostic_sha256']
        batch.safezip(diag,root);key='native-full-11.4-NTM';w=root/key;case=w/'case'
        original=json.loads((w/'fast.json').read_text());wind=json.loads((w/'wind.json').read_text());pre=json.loads((w/'BTS_preflight.json').read_text());tr0=pre['shear_transform']
        assert original['samples']==12001 and original['channels']==1387 and original['first_s']==100
        assert sha(case/'DTU_10MW_RWT.outb')==original['outb_sha256']
        assert sha(w/'case.inp')==sha(base/'case.inp')==wind['input_sha256']
        assert sha(w/'TurbSim.log')==sha(base/'TurbSim.log')
        assert sha(w/'openfast.log')==original['log_sha256']
        assert tr0['base_bts_sha256']==sha(bts)
        for name,value in json.loads((w/'input.json').read_text())['inputs'].items():assert sha(case/name)==value
        tr=shear.shear_transform(bts,w/'case.bts',alpha)
        assert tr['derived_bts_sha256']==tr0['derived_bts_sha256']==original['bts_sha256']==wind['bts_sha256']==pre['bts_sha256']
        assert sha(w/'case.bts')==sha(bts) if alpha==.2 else sha(w/'case.bts')!=sha(bts)
        os.link(w/'case.bts',case/'new_wind.bts')
        shutil.copyfile(base/'case.sum',w/'case.sum')
        os.chdir(root)
        native.audit(key)
        fresh=json.loads((w/'fast.json').read_text())
        assert fresh==original,(fresh,original)
        transfer.compute(data,root,key)
        a=json.loads((w/'transfer.json').read_text())
        assert a['time_count']==12000 and a['name_count']==150 and a['bts_sha256']==wind['bts_sha256']
        assert sha(root/(key+'.npz'))==a['loads_sha256']
        assert a['controller']['power_nonpositive_count']==0
        src=transfer.drag.load_functions()
        z,v,dup=src.read(w/'case.bts',wind['bts_sha256'])
        np.savez_compressed(root/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=np.arange(12000)*.05+100,source_bts_sha256=wind['bts_sha256'])
        rep=dict(case_id=cid,alpha=alpha,seed_index=seed,seed=wind['seed'],source_run_id='51790914326',recovery_run_id=os.environ['GITHUB_RUN_ID'],
            source_diagnostic_sha256=sha(diag),source_native_output_sha256=original['outb_sha256'],
            recovered_case_sum_sha256=sha(w/'case.sum'),BTS_preflight=pre,transfer=a,mapped_npz=key+'.npz',
            mapped_npz_sha256=a['loads_sha256'],controller_state='CONDITIONAL_CONTINUOUS_GENERATION',
            scope='Recovered verified actual 51790914326 native output; only missing archival case.sum restored from original base artifact and exact BTS reconstructed, no new solver.')
        with np.load(root/(key+'.npz'),allow_pickle=False) as q:
            names=list(q['names']);v=q['values'][[names.index('R55_RNA_'+j) for j in ('FX','FY','FZ','MX','MY','MZ')]]
            assert v.shape==(6,12000)
            rep['mapped_rna_abs_peak']=np.max(abs(v),axis=1).tolist();rep['mapped_rna_mean']=v.mean(1).tolist();rep['mapped_rna_std']=v.std(1).tolist()
        os.chdir(out)
        rep=batch.pack(root,w,rep,results,base)
        assert rep['state']=='VERIFIED_TRANSFER'
        dump(receipts/(cid+'.json'),rep)
        print('RECOVERED ORIGINAL NATIVE SOLVER OUTPUT',cid,rep['mapped_rna_abs_peak'],flush=True)
    assert len(list(receipts.glob('*.json')))==3
if __name__=='__main__':main(*map(P,sys.argv[1:8]),int(sys.argv[8]))
