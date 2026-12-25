"""Site-informed local shear refinement: reuse exact baseline input and output, solve only alpha=.183/.217."""
from pathlib import Path
import csv, json, os, sys
import numpy as np
def main(prepared,method,data,out,code,base,refdir,seed):
    prepared,method,data,out,code,base,refdir=(p.resolve() for p in (prepared,method,data,out,code,base,refdir))
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(code),str(method),str(method/'new21/wind'),str(code.parents[1])]
    import run_shear11p4_screen as shear
    import run_batch_shard as batch
    import transfer_new_wind as transfer
    sha=shear.sha;dump=shear.dump
    row=next(r for r in csv.DictReader((prepared/'candidate_matrix.csv').open(newline='')) if float(r['speed_mps'])==11.4 and r['model']=='NTM' and int(r['sample_index'])==seed)
    old=json.loads((refdir/f'S{seed:02d}'/f'U11p4_NTM_S{seed:02d}_A20.json').read_text())
    assert old['state']=='VERIFIED_TRANSFER' and old['alpha']==.2 and old['seed']==int(row['seed'])
    assert old['source_run_id']=='51790914326' and old['recovery_run_id']=='51799221014'
    original=old['BTS_preflight']['shear_transform']['base_bts_sha256']
    assert sha(base/'case.bts')==original==old['BTS_preflight']['bts_sha256']
    basepre=json.loads((base/'BTS_preflight.json').read_text())
    assert basepre['bts_sha256']==original and sha(base/'case.inp')==sha(prepared/'inputs'/(row['field_id']+'.inp'))
    assert sha(base/'case.sum')==old['recovered_case_sum_sha256']
    assert int(row['yaw_deg'])==0 and float(row['inflow_angle_deg'])==8 and float(row['profile_exp'])==.2
    out.mkdir();scratch=out/'scratch';scratch.mkdir();results=out/'bundles';results.mkdir();receipts=out/'receipts';receipts.mkdir()
    dump(receipts/'baseline_reference.json',old)
    for alpha in (.183,.217):
        cid=f'U11p4_NTM_S{seed:02d}_A{round(alpha*1000):03d}';root=scratch/cid
        try:
            shear.run(prepared,method,data,root,row['id'],base,alpha)
            os.chdir(out)
            rep=json.loads((root/'pilot_receipt.json').read_text());rep['case_id']=cid;rep['alpha']=alpha;rep['seed_index']=seed;rep['seed']=int(row['seed'])
            rep['scope']='Site-informed local wind-shear screening, ERA5 10-100m proxy; not IEC certification or Morris global ranking. Original baseline reused, only new side angles.'
            rep['baseline_recovery_run_id']='51799221014';rep['baseline_outb_sha256']=old['source_native_output_sha256'];rep['baseline_mapped_npz_sha256']=old['mapped_npz_sha256']
            rep['normalization_range']=[.140179554767,.311299512633];rep['normalized_step']=.017/(.311299512633-.140179554767)
            w=root/Path(rep['mapped_npz']).stem
            assert rep['BTS_preflight']['shear_transform']['base_bts_sha256']==original
            assert rep['BTS_preflight']['shear_transform']['derived_bts_sha256']==rep['BTS_preflight']['bts_sha256']
            assert rep['controller_state']=='CONDITIONAL_CONTINUOUS_GENERATION'
            assert sha(base/'case.bts')==original
            src=transfer.drag.load_functions();z,v,dup=src.read(w/'case.bts',rep['BTS_preflight']['bts_sha256'])
            np.savez_compressed(root/'tower_wind_centerline.npz',height_m=z,velocity_uv_mps=v,time_s=np.arange(12000)*.05+100,source_bts_sha256=rep['BTS_preflight']['bts_sha256'])
            with np.load(root/rep['mapped_npz'],allow_pickle=False) as q:
                names=list(q['names']);ix=[names.index('R55_RNA_'+k) for k in ('FX','FY','FZ','MX','MY','MZ')]
                vals=q['values'][ix];assert vals.shape==(6,12000)
                rep['mapped_rna_abs_peak']=np.max(abs(vals),axis=1).tolist()
                rep['mapped_rna_mean']=vals.mean(1).tolist();rep['mapped_rna_std']=vals.std(1).tolist()
            rep=batch.pack(root,w,rep,results,base)
            assert rep['state']=='VERIFIED_TRANSFER'
        except Exception as exc:
            os.chdir(out)
            rep=batch.error_record(dict(id=cid),exc,root,results);print(rep,flush=True)
        dump(receipts/(cid+'.json'),rep)
    assert sha(base/'case.bts')==original
    assert all(json.loads(p.read_text())['state']=='VERIFIED_TRANSFER' for p in receipts.glob('*.json'))
if __name__=='__main__':main(*map(Path,sys.argv[1:8]),int(sys.argv[8]))
