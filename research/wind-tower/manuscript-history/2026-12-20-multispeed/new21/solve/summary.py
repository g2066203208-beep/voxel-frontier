"""Convert checked motion results to common-window trends and an explicit record of interpolation error."""
from pathlib import Path as P
import numpy as np
import csv,sys,json,hashlib,shutil,re
here=P(__file__).resolve().parent;root=here.parent
sys.path.insert(0,str(here))
from compare_results import sha,save,dump,num,series
def summary(a,group):
    out=root/('results'+group)
    qa=json.loads((out/'checks.json').read_bytes())
    recs=series(out/'peaks.csv')
    levels=[];cmp=[];trial=[]
    for label,thick in [(group,'100'),(group+'120','120')]:
        wd=a/label
        for k,ck in qa.items():
            if '_' in k:
                assert ck['pre_U_m']<1e-4 and ck['pre_S_MPa']<.005 and ck['S']['relative']<.001,k
        assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text(errors='replace')
        t=(wd/'cont.msg').read_text(errors='replace')
        st=(wd/'cont.sta').read_text(errors='replace').strip().splitlines()
        assert len(st)>200000
        count={};ends={}
        for ln in st:
            w=ln.split()
            if not w or not w[0].isdigit() or len(w)<8:continue
            if int(w[0])<4:continue
            assert int(w[1])==count.get(w[0],0)
            count[w[0]]=count.get(w[0],0)+1
            ends[w[0]]=ln.strip()
        assert sum(count.values())==4*55800+(49800 if group=='A' else 0)
        proof=dict(solver='Abaqus/Standard 2025',tag=label,thickness_mm=int(thick),model_sha256=sha(wd/'run.inp'),restart_input_sha256=sha(wd/'cont.inp'),
            sta_sha256=sha(wd/'cont.sta'),msg_sha256=sha(wd/'cont.msg'),dat_sha256=sha(wd/'cont.dat'),gravity_odb_sha256=sha(wd/'run.odb'),
            dynamic_odb_sha256=sha(wd/'cont.odb'),dynamic_odb_bytes=(wd/'cont.odb').stat().st_size,step_samples_including_zero=count,final_sta_lines=ends,sta_exit=st[-1],
            completion=(wd/'cont.log').read_text(errors='replace').strip().splitlines()[-1],messages=[s.strip() for s in t.splitlines()[-35:] if ('WARNING' in s or 'ERROR' in s)],history_sha256={f.name:sha(f)for f in sorted((wd/'post').glob('*.npz'))})
        assert 'COMPLETED' in proof['completion']
        dump(out/(thick+'_completion.json'),proof)
        cp=wd/'post/intensity_check.csv'
        shutil.copyfile(cp,out/(thick+'_intensity_check.csv'))
        rows=series(wd/'post/intensity.csv')
        save(out/(thick+'_intensity.csv'),rows)
        for code in sorted({r['wind_id']for r in rows}):
            for name in ['I7F','I6D','I7D','I8D','I7R']:
                rr=[v for v in rows if v['wind_id']==code and v['scenario']==name]
                assert len(rr)==250
                v=dict(mm=thick,wind=code,scenario=name,scale=rr[0]['relative_scale'])
                for zone in ['all','outer','anchor']:
                    ix=int(np.argmax(num(rr,zone+'_MPa')))
                    v[zone+'_MPa']=float(rr[ix][zone+'_MPa']);v[zone+'_phase_s']=rr[ix]['phase_s'];v[zone+'_site']=rr[ix][zone+'_site']
                v['ratio']=v['all_MPa']/(315 if thick=='100' else 295)
                levels.append(v)
                if name=='I7R':
                    case='E07'if code=='00'else 'C'+code
                    direct=next(r for r in recs if r['mm']==thick and r['case']==case)
                    assert abs(float(direct['plate_MPa'])-v['all_MPa'])<.005
        for row in [r for r in recs if r['mm']==thick]:
            if row['case'][0]!='C':continue
            wind=next(r for r in recs if r['mm']==thick and r['case']=='W'+row['case'][1:])
            params=['plate_MPa','selected_MPa','anchor_MPa','outer_MPa','U_m','Aa_m_s2','c31_Smax_MPa','s01_vm_MPa']
            cmp.append(dict(mm=thick,case=row['case'],**{k:100*(float(row[k])/float(wind[k])-1) for k in params}))
    save(out/'strength_response.csv',levels)
    save(out/'added_quake_change_pct.csv',cmp)
    for code in sorted({r['wind']for r in levels}):
        for name in ['I7F','I6D','I7D','I8D','I7R']:
            b,i=[next(v for v in levels if v['mm']==mm and v['wind']==code and v['scenario']==name)for mm in ['100','120']]
            trial.append(dict(wind=code,scenario=name,base=b['all_MPa'],IR120=i['all_MPa'],base_site=b['all_site'],IR120_site=i['all_site'],change_pct=100*(i['all_MPa']/b['all_MPa']-1),r100=b['ratio'],r120=i['ratio'],ratio_change_pct=100*(i['ratio']/b['ratio']-1),outer_change_pct=100*(i['outer_MPa']/b['outer_MPa']-1)))
    save(out/'strength_comparison.csv',trial)
    print('Verified',group,len(recs),len(levels),len(trial))
if __name__=='__main__':summary(P(sys.argv[1]),sys.argv[2])
