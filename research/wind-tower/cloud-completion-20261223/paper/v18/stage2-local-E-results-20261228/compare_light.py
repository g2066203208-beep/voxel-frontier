"""A100 joint comparison, using the original 48 flange histories only.

python -B compare_light.py --check-old     # no file output
python -B compare_light.py [--tag summary] # append-only after all four out/ receipts

P100 has no archived dynamic reactions. Their signed components and peak base
moments are reported for available cases only. P99 and P101 lack kappa.
"""
import os, sys, argparse, re, json
from pathlib import Path
here = Path(__file__).resolve().parent
if not __debug__ or here.drive.upper() != 'D:':
    raise RuntimeError('Use unoptimized Python on D:')
sys.dont_write_bytecode = True
os.environ.update(TEMP=str(here), TMP=str(here), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
sys.path.insert(0, str(here.parent / 'readback'))
import numpy as np
import compare as orig
from joint_common import ref, ptref, cc, ss, pt, fsha, check_reference, check_file
from joint_metrics import metrics, save_rows
from plate_fields import Plate
from compare import rows, close, load, old_check, audit_input

def j(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def base_arrays():
    f = ref / 'C48'
    h = load(f / 'initial.npz')
    q = load(orig.here / 'baseline_rings.npz')
    with np.load(f / 'critical.npz', allow_pickle=False) as z:
        close(q['ring'], z['ring'])
    for p in (ss, cc, pt):
        q[p+'_dS'] = np.load(f/(p+'_dS.npy'), mmap_mode='r', allow_pickle=False)
    # The full 1.34 GiB field contributes no matched measure. Cross-check the
    # 48 histories at the saved 541 field times using one mapped frame at a time.
    field = f / 'FLANGE_SOLID_dS.npy'
    if field.is_file():
        m = np.load(field, allow_pickle=False, mmap_mode='r')
        assert m.shape == (541,13824,8,6)
        e, ip = orig.ids48(h['names']).T
        for i in range(541):
            assert np.array_equal(m[i,e,ip,:], h['hist'][:,5*i,:]), i
        del m
        print('Reference history/field match: 541 x 48 x 6', flush=True)
    else:
        print('No full reference file. Using histories only; overlap not tested.', flush=True)
    return h,q,Plate(h)

def light_metrics(name, h, q, pg, reference=None):
    assert h['hist'].shape == (48,2701,6)
    assert h['response'].shape == (27000,4) and len(h['freq']) == 30
    # The shared implementation only looks up indices that exist in P100.
    # It returns a blank fixed-reference value for a new-only base moment.
    env, frames, selected = metrics(name, h, q, pg, reference)
    assert len(frames)==421 and all(k not in env for k in
        ('inner_field_total_VM_MPa','outer_field_total_VM_MPa','M125_norm_MNm'))
    if name.startswith('E'):
        assert np.asarray(q['kappa']).shape==(541,2)
        assert np.asarray(q['base_M_Nm']).shape==(541,3)
        assert env['support_M_norm_MNm']['at_reference']==''
        assert np.asarray(q['RF_by_node_N']).shape==(541,180,3)
        assert np.allclose(q['RF_by_node_N'].sum(axis=1),q['RF'],rtol=1e-7,atol=1e-5)
    for field,label,unit in [('RF','RF','MN'),('base_M_Nm','base_M','MNm')]:
        if field in q:
            a=q[field]
            assert a.shape==(541,3) and np.isfinite(a).all()
            for n,frame in enumerate(frames):
                for k,axis in enumerate('XYZ'):
                    frame[f'{label}_{axis}_{unit}']=float(a[120+n,k])*1.e-6
    return env,frames,selected

def check_new(folder, info, record, manifest):
    code,level,audit=audit_input(folder)
    assert (code,level,audit['E_Pa']) == (record['parameter'], record['level'],record['E_Pa'])
    assert audit['history_block_sha256']==manifest['history_sha256']
    assert record['reverted_sha256']==manifest['reference_sha256']
    assert info['run_inp_sha256']==audit['run_inp_sha256']==record['sha256']
    assert info['job']==folder.name==f'{code}_{level}'
    assert info['common_field_frames']==421 and info['stress_overlap_max_abs_diff_Pa']==0.
    assert not (folder/'run.lck').exists()
    rec = j(folder/'verified_solve.json')
    assert rec['case']==folder.name and rec['input_sha256']==record['sha256']
    assert not rec['errors'] and not rec['warnings_during_analysis']
    for z in ('initial','local'):
        assert info[z+'_sha256']==fsha(folder/'out'/(z+'.npz'))
    return code,level,audit

def driver():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-old',action='store_true',help='verify original case + both prestress variants, no file output')
    parser.add_argument('--tag',default='summary',help='new output directory under localE_20261228')
    args=parser.parse_args()
    check_reference()
    assert re.fullmatch(r'[A-Za-z0-9_-]+',args.tag)
    target=here/args.tag
    if not args.check_old:check_file(target)
    h0,q0,pg0=base_arrays()
    tables={};peak_rows=[];field_rows=[];audits=[];input_hashes={}
    tables['P100'],frames,which=light_metrics('P100',h0,q0,pg0)
    field_rows.extend(frames)
    ref_report=rows(ref/'circ_frames.csv')
    for k,oldkey in [('S01_VM_MPa','S01_MPa'),('C31_tension_MPa','C31_tension_MPa'),('C31_compression_MPa','C31_compression_MPa'),('PT_max_MN','PT_MN'),('U158_m','U158_m')]:
        close([row[k] for row in frames],[float(v[oldkey])for v in ref_report],2.e-6)
    def add_case(name,folder):
        h=load(folder/'initial.npz');q=load(folder/'local.npz')
        for k in ('names','plate_xyz','plate_conn','steel_nodes','steel_conn'):
            assert np.array_equal(h[k],h0[k]),(name,k)
        table,t,_=light_metrics(name,h,q,Plate(h),which)
        tables[name]=table
        field_rows.extend(t)
        input_hashes[name]={k:fsha(folder/(k+'.npz'))for k in ['initial','local']}
    for k in ['P99','P101']:
        assert fsha(ptref/k/'run.inp')==j(ptref/'pt_input.json')['jobs'][k]['sha256']
        add_case(k,ptref/k)
    n=old_check(tables)
    print('Existing results matched',n,flush=True)
    print('Reference ring gradient:',tables['P100']['K_norm_1pm'],flush=True)
    variables={'PT':{99:'P99',101:'P101'}}
    if not args.check_old:
        manifest = j(here/'inputs.json')
        assert manifest['reference_sha256']==fsha(ref/'run.inp')
        assert sorted(x['job'] for x in manifest['jobs'])==sorted(['ES01_99','ES01_101','EC31_99','EC31_101'])
        for record in manifest['jobs']:
            name=record['job']
            folder=here/name
            report=folder/'out/readback.json'
            assert report.is_file(), 'Expected completed '+str(report)
            code,scale,audit=check_new(folder,j(report),record,manifest)
            audits.append(audit)
            assert scale not in variables.setdefault(code,{})
            variables[code][scale]=name
            add_case(name,report.parent)
            for r in rows(report.parent/'envelope.csv'):
                z=tables[name][r['metric']]
                close(float(r['value']),z['value'])
                if r['t_s']:close(float(r['t_s']),z['t_s'])
                assert z['point']==r['point']
        assert set(variables)=={'PT','ES01','EC31'},variables
    diff=[]
    for code,pair in variables.items():
        assert set(pair)=={99,101},pair
        lo,hi=pair[99],pair[101]
        for key,z in tables['P100'].items():
            if key not in tables[lo] or key not in tables[hi]:continue
            a=tables[lo][key];b=tables[hi][key];y0=z['value']
            x1=a['value'];x2=b['value']
            valid=abs(y0)>1.e-12
            sm=(1-x1/y0)/.01 if valid else None
            sp=(x2/y0-1)/.01 if valid else None
            sc=(x2-x1)/(.02*y0)if valid else None
            sf=None
            if valid and a['at_reference']!=''and b['at_reference']!='':
                sf=(b['at_reference']-a['at_reference'])/(.02*y0)
            diff.append(dict(variable=code,metric=key,low_job=lo,high_job=hi,
                  value_minus=x1,baseline=y0,value_plus=x2,minus_pct=-sm if valid else None,plus_pct=sp,
                  S_minus=sm,S_plus=sp,S_center=sc,S_fixed=sf,
                  slope_gap=abs(sp-sm)if valid else None,
                  t_minus_s=a['t_s'],t0_s=z['t_s'],t_plus_s=b['t_s'],location_minus=a['point'],location0=z['point'],location_plus=b['point'],
                  time_switch=int(a['t_s']!=z['t_s'] or b['t_s']!=z['t_s'])if z['t_s']is not None else None,
                  point_switch=int(a['point']!=z['point'] or b['point']!=z['point'])if z['point']else None))
    old={r['metric']:r for r in rows(ptref/'pt_sensitivity.csv')}
    matched=0
    for r in diff:
        if r['variable']=='PT' and r['metric']in old:
            v=old[r['metric']]
            for k in ('S_center','S_minus','S_plus'):close(r[k],float(v[k]),1e-7)
            if v['fixed_frame_point_S']:close(r['S_fixed'],float(v['fixed_frame_point_S']),1.e-7)
            matched+=1
    assert matched==len(old)==48
    print('Matched prestress sensitivities',matched,flush=True)
    if args.check_old:return
    common=sorted(set.intersection(*(set(t.keys())for t in tables.values())))
    width=[]
    for k in common:
        row=dict(metric=k,baseline=tables['P100'][k]['value'])
        for code in ('PT','ES01','EC31'):
            r=next(x for x in diff if x['variable']==code and x['metric']==k)
            row[code+'_S']=r['S_center'];row[code+'_slope_gap']=r['slope_gap']
            row[code+'_S_fixed']=r['S_fixed']
        width.append(row)
    for key,t in tables.items():peak_rows.extend(t.values())
    framekeys=sorted({k for z in field_rows for k in z}-{'job','frame','t_s'})
    cols=['job','frame','t_s']+framekeys
    assert all('support_' not in row['metric'] for row in diff)
    assert [r['variable'] for r in diff if r['metric']=='K_norm_1pm']==['ES01','EC31']
    assert 'K_norm_1pm' not in common
    assert all('support_' not in key for key in common)
    target.mkdir()
    save_rows(target/'sensitivity.csv',diff)
    save_rows(target/'common.csv',width)
    save_rows(target/'peaks.csv',peak_rows)
    save_rows(target/'frames.csv',[{k:r.get(k,'')for k in cols}for r in field_rows])
    save_rows(target/'identity.csv',audits)
    (target/'verify.json').write_text(json.dumps(dict(all_cases=list(tables.keys()),inputs=variables,field_rows_per_case=421,
        field_comparison_window_s=[30.,134.995],field_interval_s=.25,history_interval_s=.05,RNA_interval_s=.005,
        baseline_sha256=fsha(ref/'run.inp'),matched_old_peaks=n,matched_prior_sensitivity=matched,
        flange_dynamic_scope="48 histories, no full field or middle-plane resultants",
        exclusions="P100 lacks dynamic RF and support moment. P99/P101 lack kappa and support moment. Missing values are blank.",
        n_common=len(width),n_sensitivity=len(diff),result_hashes=input_hashes),indent=2),encoding='utf-8')
    print('JOINT_COMPARISON_OK',target,len(width),len(diff),flush=True)
if __name__=='__main__':driver()

