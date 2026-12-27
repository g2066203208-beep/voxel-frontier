"""Independent read-only audit of a restored seam_screen folder, no solver or external packages beyond NumPy.
python -B audit_1092.py <seam_screen>   prints JSON to stdout
Optional --odb-hashes checks the original local ODBs; archives intentionally omit ODBs.
"""
import csv,io,sys,hashlib,json,math,re,collections
from pathlib import Path as P
import numpy as np
def read(f):
    x=f.read_bytes();return x.decode('utf-16'if x.startswith((b'\xff\xfe',b'\xfe\xff'))else'utf-8-sig',errors='replace').replace('\r\n','\n')
def obj(f):return json.loads(read(f))
def rows(f):return list(csv.DictReader(read(f).splitlines()))
def sha(f):
    h=hashlib.sha256()
    with f.open('rb')as s:
        for x in iter(lambda:s.read(1<<20),b''):h.update(x)
    return h.hexdigest()
def close(a,b,eps=1e-7):
    if not math.isclose(float(a),float(b),rel_tol=eps,abs_tol=eps):raise ValueError((a,b))
def vm(x):
    a,b,c,u,v,w=x.T
    return np.sqrt(((a-b)**2+(b-c)**2+(a-c)**2)/2+3*(u*u+v*v+w*w))
def screening(b):
    s=rows(b/'seam_cases.csv');p=rows(b/'seam_peaks.csv');g=rows(b/'seam_geometry.csv')
    assert len(g)==60 and len(s)==75 and len(p)==4500
    assert [x['seam']for x in g[-2:]]==['J30_31','J30_31']
    assert all(abs(float(r['elev_m'])-109.2)<1e-5 for r in g[-2:])
    A=np.array([float(x['A_m2'])for x in g]);Z=np.array([float(x['W_m3'])for x in g])
    dyn=collections.Counter();stat=collections.Counter();frames=0;ref={}
    with np.load(b/'seam_signed_cuts.npz',allow_pickle=False)as z:
        assert len(z.files)==60
        for i,r in enumerate(s):
            q=p[60*i:60*(i+1)]
            assert [(a['seam'],a['side'])for a in q]==[(a['seam'],a['side'])for a in g]
            assert all((x['model'],x['case'])==(r['model'],r['case'])for x in q)
            if r['category']in('Wstatic','initial'):
                # The static file retains one signed peak row per side; raw external inputs are excluded.
                stat[r['category']]+=1
                N,Mx,Mz=np.array([[-float(x['P_MN']),float(x['Mx_MNm']),float(x['Mz_MNm'])]for x in q]).T[:,None,:]
            else:
                dyn[r['category']]+=1
                prefix=r['case']+'__'+r['model']
                t=z[prefix+'_t_s'];x=z[prefix+'_N_Mx_Mz']
                assert len(t)==int(r['frames']) and x.shape==(len(t),60,3)
                assert np.all(np.isfinite(x))and np.min(np.diff(t))>0
                N,Mx,Mz=np.moveaxis(x,-1,0);frames+=len(t)
            assert np.min(-N)>0
            M=np.hypot(Mx,Mz);mu=M*A/(-N*Z);edge=N/A+M/Z
            np.testing.assert_allclose(mu.max(0),[float(k['mu'])for k in q],rtol=1e-7,atol=1e-7)
            np.testing.assert_allclose(edge.max(0),[float(k['max_edge_MPa'])for k in q],rtol=1e-7,atol=1e-7)
            close(mu[:,-2:].max(),r['J30_max_mu'])
            close(edge[:,-2:].max(),r['J30_max_edge_MPa'])
            assert int(np.sum(np.all(edge[:,-2:]>0,axis=1)))==int(r['J30_both_same_frame'])
            if r['model']=='A100'and r['case']in ('S56_F_CONTROL','S70_F_CONTROL','S56_M_CONTROL','S70_M_CONTROL'):
                ref[r['case']]=dict(mu=float(r['J30_max_mu']),edge_MPa=float(r['J30_max_edge_MPa']))
    return dict(case_rows=len(s),time_history_rows=dict(dyn),time_history_frames=frames,static_rows=dict(stat),sources=len(rows(b/'seam_sources.csv')),
        side_sections=len(g),validated_peak_rows=len(p),screen_A100_J30=ref)
def run(b,local=False):
    assert __debug__
    j=b/'single_joint';pair=j/'pair_results';mp=obj(j/'input_audit.json')
    check={r['case']:r for r in rows(pair/'case_check.csv')};details={};ends={};c_stat={};legacy={}
    screen=screening(b)
    for k,v in obj(b/'legacy_index.json').items():
        if local:assert sha(b/'input'/(k+'.odb'))==v['odb_sha256']
        legacy[k]=v['odb_sha256']
    xe=obj(pair/'extracted_sha.json');assert len(xe)==22
    for key,dig in xe.items():assert sha(j/key)==dig,key
    for name in ('TIE56','GAP56','TIE70','GAP70'):
        f=j/name;ramp=f/'ramp';q=obj(ramp/'details.json');a=obj(f/'audit_solved.json');dc=obj(f/'audit_dc.json')
        meta=mp['jobs'][name];tag=meta['case'];r=check[name]
        assert sha(f/'run.inp')==q['input_sha']==meta['sha256']==r['input']
        assert sha(f/'abaqus_v6.env')==mp['env']and a['input']==dc['input']==meta
        assert q['source_sha']==r['odb']
        if local:assert sha(f/'run.odb')==q['source_sha']
        inp=read(f/'run.inp');contact=name.startswith('GAP')
        assert inp.count('*Contact Pair,')==int(contact) and inp.count('*Tie, name=')==meta['tie_count']
        assert inp.count('*Cload')==1 and '*Step, name='+tag+', nlgeom=NO'in inp
        wind='*Cload\n'+inp.split('*Cload\n')[1].split('*')[0]
        assert hashlib.sha256(wind.encode()).hexdigest()==meta['wind_load_sha256']==r['load_channels']
        assert wind.count('SET_RNA_RP')==6 and wind.count('R46_')==144
        assert a['steps']['run_dc']==dc['steps']['run_dc']
        for key,step in a['steps'].items():
            for dest,h in step['files'].items():assert sha(f/dest)==h
            log=read(f/('dc.log'if key=='run_dc'else'solve.log'));dat=read(f/(key+'.dat'));msg=read(f/(key+'.msg'))
            assert 'Abaqus JOB '+key+' COMPLETED' in log and 'Abaqus 2025' in log and step['errors']==0
            assert ('ANALYSIS DATACHECK COMPLETE'if key=='run_dc'else'THE ANALYSIS HAS BEEN COMPLETED')in dat
            assert dat.count('***WARNING:')==step['input_warn_count']==int(r['warnings'])
            if key=='run':
                assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in read(f/'run.sta') and step['analysis_warnings']==0
                assert re.search(r'(?m)^\s*0\s+WARNING MESSAGES DURING ANALYSIS',msg) and re.search(r'(?m)^\s*0\s+ERROR MESSAGES',msg)
        w=[k for k in rows(ramp/'response.csv')if k['step']==tag];ends[name]=w[-1]
        assert len(w)==q['wind_frames']==22 and float(w[-1]['load_fraction'])==1 and np.min(np.diff([float(x['load_fraction'])for x in w]))>0
        for k in 'FM':
            peak=max(float(x[k+'_res'])for x in w);assert peak<1e-4;close(peak,r['peak_'+k+'rel'],1e-10)
        with np.load(ramp/'selected_tensors.npz',allow_pickle=False)as z:
            for part in ('CSEG_30-1','CSEG_31-1','SSEG_01-1','PT_36X15P2-1','FLANGE_SOLID-1'):
                pre=tag+'_'+part;S=z[pre+'_S_MPa']
                assert np.array_equal(z[pre+'_elements_ip'],z['Gravity_'+part+'_elements_ip']) and np.isfinite(S).all() and len(S)==22
                if part.startswith('PT'):
                    np.testing.assert_allclose(S[:,:,0].sum(1)*.00112,[float(x['PT_force_MN'])for x in w],rtol=1e-9)
                if part.startswith('FLANGE'):
                    np.testing.assert_allclose([vm(v).max()for v in S],[max(float(x['inner_VM_MPa']),float(x['outer_VM_MPa']))for x in w],rtol=1e-8)
                    pe=z[tag+'_PEEQ'];assert pe.shape==(22,55296)
                    np.testing.assert_allclose(pe.max(1),[float(x['flange_PEEQ'])for x in w],rtol=1e-6)
        details[name]=dict(native_dc=True,native_solve=True,input_warnings=int(r['warnings']),analysis_warnings=0,errors=0,wall_s=int(r['analysis_s']),
            wind_frames=len(w),final_fraction=1,force_rel_peak=float(r['peak_Frel']),moment_rel_peak=float(r['peak_Mrel']),
            gravity_PEEQ=float(r['initial_PEEQ']),final_PEEQ=float(r['final_PEEQ']),deck_sha256=r['input'],odb_sha256=r['odb'],wind_sha256=r['load_channels'])
        if not contact:continue
        nodes=rows(ramp/'contact_nodes.csv');groups=collections.defaultdict(list)
        for nt in nodes:groups[nt['step'],nt['frame']].append(nt)
        history=[x for x in rows(pair/'contact_history.csv')if x['case']==name];strict=[];flagged=0
        assert len(nodes)==q['raw_contact_rows']==9504 and len(groups)==len(history)==66
        for x in history:
            g=groups[x['step'],x['frame']]
            assert len(g)==len(set(r['node31']for r in g))==144
            pos=[r for r in g if float(r['COPEN_mm'])>0.]
            count=sum(float(r['CPRESS_MPa'])==0 for r in pos)
            extreme=sum(float(r['CSTATUS'])< -1.e30 for r in g)
            assert len(pos)==int(x['positive_gap_n']) and count==int(x['positive_gap_zero_pressure_n'])
            assert sum(float(r['CPRESS_MPa'])>0 for r in pos)==int(x['positive_gap_positive_pressure_n'])
            assert extreme==int(x['raw_status_extreme_negative_n'])
            flagged+=extreme
            a0=max(g,key=lambda v:float(v['COPEN_mm']))
            close(a0['COPEN_mm'],x['open_max_mm']);close(a0['CPRESS_MPa'],x['pressure_at_max_gap_MPa'])
            if x['step']==tag:strict.append((float(x['load_fraction']),count))
        final,=[x for x in rows(pair/'contact_summary.csv')if x['case']==name]
        first=next((n for n,v in enumerate(strict) if v[1]),None)
        assert strict[-1][1]==int(final['positive_gap_zero_pressure_n'])
        close(final['load_area_loss_pct'],100*(1-float(final['CAREA_m2'])/float(final['gravity_area_m2'])))
        if first is not None:
            close(final['positive_gap_zero_pressure_n_previous_lambda'],strict[first-1][0])
            close(final['positive_gap_zero_pressure_n_first_lambda'],strict[first][0])
        c_stat[name]=dict(contact_rows=len(nodes),stored_frames=len(history),status_fill_value_count=flagged,strict_at_end=strict[-1][1],
            positive_gap_end=int(final['positive_gap_n']),positive_with_pressure_end=int(final['positive_gap_positive_pressure_n']),
            first_observed_interval=None if first is None else [strict[first-1][0],strict[first][0]],first_observed_count=None if first is None else strict[first][1],
            max_gap_final_mm=float(final['open_max_mm']),pressure_at_max_gap_final_MPa=float(final['pressure_at_max_gap_MPa']),
            contact_area_loss_pct=float(final['load_area_loss_pct']))
    for r in rows(pair/'response_comparison.csv'):
        a,b0=[float(ends[q+r['speed']][r['metric']]) for q in ('TIE','GAP')]
        close(a,r['tie']);close(b0,r['gap']);close(b0-a,r['delta']);close(100*(b0/a-1),r['change_pct'])
    assert all(details['TIE'+v]['wind_sha256']==details['GAP'+v]['wind_sha256']for v in ['56','70'])
    return dict(screen=screen,cases=details,contacts=c_stat,extraction_hashes=len(xe),legacy_odb_sha256=legacy,
            original_production_and_legacy_odb_rehashed=local,
            contact_rule='same node and stored frame, COPEN_mm > 0 and CPRESS_MPa == 0. Legacy ramp n_open_unloaded invalid; CSTATUS contains fill values.',
            limitations='109.2 m C30-C31 segment seam, not the steel-concrete interface. Static force-controlled ramp. No claim of concrete cracking or paired wind speed trend.')
if __name__=='__main__':
    assert len(sys.argv)>1
    print(json.dumps(run(P(sys.argv[1]).resolve(),'--odb-hashes'in sys.argv),ensure_ascii=False,allow_nan=False,indent=2))