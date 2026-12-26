"""A100 NEW21 63-case screening. Reuses frozen inputs and native pulse arrays.
Run with python -B levels_analysis.py. All outputs are levels_* in stage1_20261226.
"""
from levels_wave import *
from collections import Counter
from itertools import combinations
import gzip
import scipy
from sys import version
def write(name,table,zipped=False):
    path='levels_'+name+'.csv'+('.gz' if zipped else '')
    with (io.TextIOWrapper(gzip.GzipFile(path,'wb',mtime=0),encoding='utf-8',newline='') if zipped else open(path,'w',encoding='utf-8',newline='')) as f:
        w=csv.DictWriter(f,list(table[0]))
        w.writeheader()
        for row in table:
            w.writerow({k:'%.12g'%v if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
def sha(path):
    with P(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def diff(a,b): return float(np.max(abs(a-b)))
def top(a): return float(np.max(abs(a)))
def relative(y,x):
    assert y.shape==x.shape and np.isfinite(x).all() and np.isfinite(y).all()
    d=y-x
    vals=dict(abs_max=top(d),Linf_normalized=top(d)/top(x),L2_relative=float(np.sqrt(np.sum(d*d)/np.sum(x*x))))
    assert max(vals['Linf_normalized'],vals['L2_relative'])<1.e-3
    return vals
def duration(g):
    v=np.linalg.norm(g,axis=1);sq=v*v
    cs=np.cumsum(np.r_[0.,(sq[1:]+sq[:-1])*DT/2])
    t=np.arange(len(v))*DT
    ta=np.interp([.05*cs[-1],.95*cs[-1]],cs,t)
    i=np.flatnonzero(v>=.1*v.max())
    return float(ta[1]-ta[0]),float(t[i[-1]]-t[i[0]])
def vm(y):
    a,b,c,d,e,f=np.moveaxis(y,-1,0)
    return np.sqrt(.5*((a-b)**2+(b-c)**2+(c-a)**2)+3*(d*d+e*e+f*f))
def principal(y):
    v=np.linalg.eigvalsh(y[...,[0,3,4,3,1,5,4,5,2]].reshape(y.shape[:-1]+(3,3)))
    return v[...,2],v[...,0]
def initial():
    audit=loadjs('audit_stage1.json')
    assert audit['matched_A100_screen_decks']==63
    assert sha('run.inp')==loadjs('pulse_manifest.json')['pulse_deck_sha256']==loadjs('native_evidence.json')['sha256']['run.inp']
    data=rows(K/'input_manifest63.csv')
    assert len(data)==len({r['case_id'] for r in data})==len({r['input_sha256'] for r in data})==63
    assert len({r['source_record'] for r in data})==21
    assert {r['coordinate'] for r in data}=={'X east; Z south; Y vertical not loaded'}
    src={x['record']:x for x in rows('source7.csv')}
    decks={x['case_id']:x for x in rows(K/'screen_receipts.csv') if x['model']=='A100'}
    prev={x['case_id']:x for x in rows('audit_inputs63.csv')}
    assert len(prev)==len(decks)==63
    b0=(P('..')/'NEW21_I8R_R01_A100/run.inp').read_bytes()
    i,j,k=map(b0.index,[b'*Amplitude, name=PE_X',b'*Step, name=PT_BALANCE',b'*Step, name=E_NEW21'])
    l=b0.index(b'*Output, field, op=NEW',k)
    pm=loadjs('pulse_manifest.json')
    assert digest(b0[:i].replace(b'\r\n',b'\n'))==pm['prefix_sha256']
    assert digest(b0[j:k].replace(b'\r\n',b'\n'))==pm['balance_gravity_modes_sha256']
    for r in data:
        cid=r['case_id'];d=decks[cid]
        assert prev[cid]['sha256']==d['source_input_sha256']==r['input_sha256']
        assert d['step']=='E_'+cid
        a=hashlib.sha256(b0[:i])
        a.update((K/r['input_file']).read_bytes())
        a.update(b0[j:k])
        a.update(b0[k:l].replace(b'E_NEW21_I8R_R01',d['step'].encode()).replace(b'0.005,71.895',('0.005,%.3f'%float(r['end_s'])).encode()))
        assert a.hexdigest()==d['physics_prefix_sha256']
        a.update(b0[l:])
        assert a.hexdigest()==d['deck_sha256']
        if r['scenario']=='I8R':assert d['deck_sha256']==src[r['record_id']]['INP']
    specs=rows(K/'modal_spectra630.csv')
    assert len(specs)==630
    T=max(float(r['period_s']) for r in specs)
    spec={r['case_id']:r for r in specs if float(r['period_s'])==T}
    assert len(spec)==63
    diag={r['scenario']:r for r in rows(K/'suite_diagnostics.csv')}
    assert len(diag)==9 and {r['formal_release'] for r in diag.values()}=={'HOLD'}
    mon=rows('monitors.csv')
    h=Basis()
    assert [int(r['index']) for r in mon]==list(range(119))
    assert h.keys['ids']==[[r['region'],int(r['element']),int(r['ip'])] for r in mon]
    assert len({tuple(v) for v in h.keys['ids']})==119
    assert set(h.plate)=={i for i,r in enumerate(mon) if r['wind_shared']=='True'}
    groups={label:[] for label in ['inner','outer','S01','C31']}
    for i,r in enumerate(mon):
        name={'CSEG_31':'C31','SSEG_01':'S01','FLANGE_SOLID':'inner' if float(r['r_m'])<2.35 else 'outer'}[r['region']]
        groups[name].append(i)
    assert [len(ids) for ids in groups.values()]==[40,24,48,7]
    return h,data,mon,src,T,spec,diag,groups
def inputs(batch,catalog):
    assert len(batch)==3 and len({r['source_record'] for r in batch})==1
    ref=batch[-1];rid=ref['record_id']
    assert [r['scenario'] for r in batch]==['I'+s+rid[0] for s in '678']
    g=pair(ref);n=len(g);pairset=[];qa=[]
    key=tuple(ref['source_record'].split('.')[:3])
    c,=[r for r in catalog if (r['esm_event_id'],r['network_code'],r['station_code'])==key]
    ang=np.deg2rad([float(c['u_azimuth_deg']),float(c['v_azimuth_deg'])])
    rot=np.column_stack([np.sin(ang),-np.cos(ang)])
    assert diff(rot@rot.T,np.eye(2))<1.e-12
    for r in batch:
        z=pair(r) if ref!=r else g
        assert z.shape==g.shape
        d90,d10=duration(z)
        k=float(r['scale'])/float(ref['scale'])
        assert abs(k-float(r['target_instrument_PGA_mps2'])/float(ref['target_instrument_PGA_mps2']))<1.e-12
        pgaerr=diff(abs(z).max(axis=0),np.array([float(r['PGA_X_mps2']),float(r['PGA_Z_mps2'])]))
        verr=abs(np.linalg.norm(z,axis=1).max()-float(r['PGA_vector_mps2']))
        ierr=abs(top(z@rot.T)-float(r['target_instrument_PGA_mps2']))
        err=diff(z,k*g);derr=max(abs(d90-float(r['D5_95_s'])),abs(d10-float(r['D10_s'])))
        assert err<1.e-12 and max(pgaerr,verr,ierr,derr)<1.e-8
        qa.append(dict(case_id=r['case_id'],n=n,err_scaled=err,err_pga=max(pgaerr,verr,ierr),err_duration=derr))
        pairset.append((r,k,z))
    return g,pairset,qa
def native(q,g,rid,zero,src):
    """Compare fresh I8R outputs to Abaqus signed histories and retained 119-IP frames."""
    h=q.h
    d=P('../NEW21_I8R_'+rid+'_A100')
    p=d/'verified/RNA_reference.csv'
    assert src['RNA']==sha(p) and src['motion']==sha(d/'base_motion.csv')
    assert np.array_equal(g,np.loadtxt(d/'base_motion.csv',skiprows=1,delimiter=',')[:,1:])
    raw=np.loadtxt(p,skiprows=1,delimiter=',')
    assert diff(raw[:,0],np.arange(q.n)*DT)<2.e-5 and diff(raw[:,7:9],raw[:,3:5]+raw[:,5:7])<1.e-5
    assert diff(raw[:,5:7],g)<.001
    checks=[]
    def check(kind,pred,ref):
        checks.append(dict(record=rid,quantity=kind,n=pred.size,**relative(pred,ref)))
    check('U_m',q.rna[:2],raw[:,1:3].T)
    check('A_abs_mps2',q.rna[2:],raw[:,7:9].T)
    with np.load(d/'verified/extra.npz') as z:
        assert list(z['components'])==COMP
        sel=[h.keys['ids'].index(['FLANGE_SOLID',*map(int,re.search(r'FLANGE_SOLID-1\.(\d+).*?Point (\d+)',str(v)).groups())]) for v in z['history_region']]
        assert np.array_equal(sel,h.plate) and diff(z['stress_time_s'],q.idx*DT)<2.e-5
        check('plate48_history_MPa',zero[sel],z['history_raw_Pa']/1.e6)
    with np.load(d/'joint_v1/joint.npz') as z:
        assert list(z['components'])==COMP
        ts=z['time_s']; jj=np.searchsorted(q.idx,np.rint(ts/DT).astype(int))
        assert diff(ts,q.idx[jj]*DT)<2.e-5
        G=np.empty_like(h.base)
        for reg in ['FLANGE_SOLID','CSEG_31','SSEG_01']:
            ids=[i for i,key in enumerate(h.keys['ids']) if key[0]==reg]
            els=z[reg+'_element'].tolist()
            a=[els.index(h.keys['ids'][i][1]) for i in ids]
            b=[h.keys['ids'][i][2]-1 for i in ids]
            G[ids]=z[reg+'_gravity_S_MPa'][a,b]
            ref=z[reg+'_delta_S_MPa'][:,a,b].transpose(1,0,2)
            check(reg+'_frames_MPa',zero[ids][:,jj],ref)
    gd=diff(G,h.base)
    assert gd<1.e-4
    with np.load('stress_'+rid+'.npz') as z:
        assert diff(z['zero'],zero)<1.e-9 and diff(z['ts'],q.idx*DT)<2.e-5
    return checks,gd
METRICS=['U_m','A_abs_mps2','inner_VM_MPa','outer_VM_MPa','S01_VM_MPa','C31_S1_MPa','C31_S3_MPa']
MAP=dict(zip(METRICS[2:],['inner','outer','S01','C31S1','C31S3']))
def stress_peaks(q,pairs,groups):
    """Scan 0.005 s for every IP. Also extract the 0.05 s grid plus exact record end."""
    zero=np.empty((119,len(q.idx),6))
    peaks={r['case_id']:{m:[] for m in MAP} for r,k,g in pairs}
    for label,ids in groups.items():
        for i in range(0,len(ids),6):
            part=ids[i:i+6];s=slice(part[0],part[-1]+1)
            if part!=list(range(s.start,s.stop)):s=part
            a=q.stress(s); zero[part]=a[:,q.idx]
            for r,k,_ in pairs:
                b=k*a+q.h.base[part,None,:]
                if label=='C31': vals=zip(METRICS[-2:],principal(b))
                else: vals=[(label+'_VM_MPa',vm(b))]
                for m,w in vals:
                    assert np.isfinite(w).all()
                    extreme=np.argmin if m=='C31_S3_MPa' else np.argmax
                    j=extreme(w,axis=1)
                    t=q.idx[extreme(w[:,q.idx],axis=1)]
                    for ip,p,f,c in zip(part,w,j,t):
                        peaks[r['case_id']][m].append((float(p[f]),int(f),ip,float(p[c]),int(c),float(p[-1]),float(p[0])))
                del b,vals,w
            del a
    return peaks,zero
def dot_test(q,k,g,zero,groups):
    """Independent direct convolution at selected times, using actual signed input for each case."""
    e=np.zeros(3)
    for j in [1,q.n//2,q.n-1]:
        y=sum(a[:,1:j+1]@g[j:0:-1,b] for b,a in enumerate(q.h.u))
        y[2:]+=g[j]
        d=abs(y-k*q.rna[:,j])
        e[:2]=np.maximum(e[:2],[max(d[:2]),max(d[2:])])
    for jj in [1,len(q.idx)//2,len(q.idx)-1]:
        j=q.idx[jj]
        for ids in groups.values():
            ip=ids[len(ids)//2]
            y=sum(a[ip,:,1:j+1].astype(float)@g[j:0:-1,b] for b,a in enumerate(q.h.s))
            e[2]=max(e[2],diff(k*zero[ip,jj],y))
    assert e.max()<1.e-8
    return e
def outputs(q,r,k,spec,peaks,mon,events,ips,T):
    rid=r['record_id'];cid=r['case_id'];sc=r['scenario']
    n=q.n; end=(n-1)*DT
    row=dict(case_id=cid,scenario=sc,record=rid,ratio_to_I8=k,n=n,end_s=end,
             D10_s=float(r['D10_s']),D10_short=int(float(r['D10_s'])<5*T),
             D5_95_s=float(r['D5_95_s']),instrument_PGA_mps2=float(r['target_instrument_PGA_mps2']),
             vector_PGA_mps2=float(r['PGA_vector_mps2']),RotD50_T1_mps2=float(spec['RotD50_global']),
             T1_PSA_ratio=float(spec['RotD50_global'])/float(spec['target_Tminus1']))
    for ind,m in enumerate(METRICS):
        if ind<2:
            y=k*np.hypot(*q.rna[ind*2:ind*2+2])
            j=int(np.argmax(y));v=float(y[j])
            e=float(y[-1]);reg='RNA_160m'
            loc=['']*6;coarse=['']*4;initial=0.
        else:
            ext=min if m=='C31_S3_MPa' else max
            pp=peaks[cid][m]
            v,j,i,*_=ext(pp,key=lambda x:x[0])
            _,_,ii,c,jj,*_=ext(pp,key=lambda x:x[3])
            loss=(abs(v)-abs(c))/abs(v)*100
            assert loss>=-1.e-10
            coarse=[float(c),jj*DT,ii,loss]
            e=ext(x[5] for x in pp);initial=ext(x[6] for x in pp)
            p=mon[i];reg=p['region']
            loc=[i,int(p['element']),int(p['ip']),float(p['r_m']),float(p['y_m']),float(p['theta_deg'])]
            for pv,pj,pi,*_ in pp:
                ips.append(dict(case_id=cid,metric=m,index=pi,peak_MPa=pv,t_s=pj*DT))
        row[m]=v
        ev=dict(case_id=cid,record=rid,metric=m,peak=v,t_s=j*DT,region=reg,
                **dict(zip(['index','element','ip','r_m','y_m','theta_deg'],loc)),
                margin_to_end_s=(n-1-j)*DT,initial_envelope=initial,end_envelope=e,end_abs_over_peak=abs(e/v),
                **dict(zip(['peak_50ms','t_50ms_s','index_50ms','loss_50ms_pct'],coarse)))
        events.append(ev)
    return row
def solve():
    h,data,mon,src,T,spec,diag,groups=initial()
    catalog=rows(K/'selected_catalog_metadata.csv')
    allrows=[];events=[];ips=[];quality=[];natives=[];gdev=[];spot=[];extra=[];cov=[]
    old={r['eq']:r for r in rows('angles_local7.csv') if int(r['deg'])==0}
    for letter in 'FDR':
        for i in range(1,8):
            rid=letter+'%02d'%i
            batch=sorted([r for r in data if r['record_id']==rid],key=lambda r:r['scenario'])
            g,pairs,checks=inputs(batch,catalog)
            quality.extend(checks)
            q=Series(h,g)
            peaks,zero=stress_peaks(q,pairs,groups)
            assert q.idx[-1]==len(g)-1 and np.all(np.diff(q.idx)>0)
            if (len(g)-1)%10:extra.append(rid)
            if letter=='R':
                detail,gd=native(q,g,rid,zero,src[rid]);natives.extend(detail);gdev.append(gd);cov.extend(coverage(q,rid,zero,groups))
            if rid in REP:
                p=P('levels_'+rid+'.npz')
                if p.exists():
                    with np.load(p) as z:
                        for label,v in [('rna',q.rna),('zero',zero),('ts',q.idx*DT),('plate',h.plate),('base',h.base)]:
                            assert diff(z[label],v)<1.e-9
                else:q.cache(rid,zero)
            for r,k,z in pairs:
                spot.append(dot_test(q,k,z,zero,groups))
                allrows.append(outputs(q,r,k,spec[r['case_id']],peaks,mon,events,ips,T))
                if r['scenario']=='I8R':
                    for ev in events[-5:]:
                        m=MAP[ev['metric']];ov=old[rid]
                        assert abs(ev['peak_50ms']-float(ov[m]))<1.e-6 and int(ov[m+'_index'])==ev['index_50ms']
                        assert abs(ev['t_50ms_s']-float(ov[m+'_t_s']))<2.e-5
            print(rid,' '.join('%.5g'%allrows[-1][m] for m in METRICS),flush=True)
    assert len(allrows)==len(quality)==63 and len(events)==441 and len(ips)==63*126 and len(natives)==42
    assert len(cov)==35
    write('coverage',cov)
    write('peaks',allrows);write('events',events);write('native',natives);write('ip',ips,True)
    ver=dict(model='A100',status='HOLD_RESEARCH_CANDIDATE',new_native_jobs=0,linear_cases=63,
             baselines_I8=21,native_reference='7 I8R records, 48 plate histories and retained frames at 119 IP',
             dt_s=DT,stress_peak_dt_s=DT,stress_coarse_check_s=.05,T1_for_duration_s=T,added_last_frame_50ms=extra,
             T1_reference='Frozen project spectral grid, not a separate fitted system period',
             components=COMP,group_counts={k:len(v) for k,v in groups.items()},n_input_pairs=sum(r['n'] for r in quality),
             n_screen_decks_sha256_matched=63,peak_events=len(events),ip_events=len(ips),
             max_input_residual_mps2=max(r['err_scaled'] for r in quality),max_PGA_residual_mps2=max(r['err_pga'] for r in quality),
             max_duration_residual_s=max(r['err_duration'] for r in quality),gravity_max_diff_MPa=max(gdev),
             direct_check='Three RNA times and three stress times at one IP per group for each signed pair vs scaled FFT',
             direct_check_max_abs=dict(zip(['U_m','A_abs_mps2','stress_MPa'],np.max(spot,axis=0))),
             native_acceptance_limit_Linf_and_L2=1.e-3,
             native_errors={m:{val:max(r[val] for r in natives if r['quantity']==m) for val in ['abs_max','Linf_normalized','L2_relative']} for m in sorted({t['quantity'] for t in natives})},
             versions=dict(python=version.split()[0],numpy=np.__version__,scipy=scipy.__version__,fft_workers=1),
             same_direction_50ms_7x5_match_existing=True)
    return h,data,mon,T,diag,allrows,events,ver
def coverage(q,rid,zero,groups):
    # Same case and same native field times. This isolates spatial coverage from time decimation.
    p=P('../NEW21_I8R_'+rid+'_A100/verified/PT_stress_frames.csv')
    ts=np.array([float(r['t_s']) for r in rows(p)])
    jj=np.searchsorted(q.idx,np.rint(ts/DT).astype(int))
    assert diff(ts,q.idx[jj]*DT)<2.e-5 and jj[-1]==len(q.idx)-1
    ref={t['metric']:t for t in rows('events7.csv') if t['record']==rid}
    out=[]
    for name,ids in groups.items():
        w=q.h.base[ids,None,:]+zero[ids][:,jj]
        vals=zip(METRICS[-2:],principal(w)) if name=='C31' else [(name+'_VM_MPa',vm(w))]
        for m,v in vals:
            r=ref[{'inner_VM_MPa':'in_VM_MPa','outer_VM_MPa':'out_VM_MPa'}.get(m,m)]
            f=float(r['value'])
            op=np.argmin if m=='C31_S3_MPa' else np.argmax
            i,j=np.unravel_index(op(v),v.shape)
            ip=ids[i];s=float(v[i,j])
            assert abs(s)<=abs(f)+.0001
            el,pt=map(int,re.search(r'el(\d+) ip(\d+)',r['location']).groups())
            seen=[q.h.keys['ids'][ip][0],el,pt] in q.h.keys['ids']
            if seen: assert abs(s-f)<.0001
            out.append(dict(record=rid,metric=m,frames=len(jj),full_region_MPa=f,
                            full_t_s=float(r['t_s']),full_element=el,full_ip=pt,full_point_monitored=int(seen),
                            monitor_MPa=s,monitor_t_s=q.idx[jj[j]]*DT,monitor_index=ip,
                            gap_abs_pct=100*(abs(f)-abs(s))/abs(f)))
    return out
def stats(h,data,mon,T,diag,rr,events,ver):
    series={'I'+k+c:[r for r in rr if r['scenario']=='I'+k+c] for c in 'FDR' for k in '678'}
    info={};table=[];summary=[];checks=[];pairs={}
    for sc,s in series.items():
        assert len(s)==7
        short=[x['record'] for x in s if x['D10_short']]
        keep=np.array([not x['D10_short'] for x in s])
        assert len(short)==int(diag[sc]['source_record_D10_lt_5T1'])
        def vals(m):return np.array([v[m] for v in s])
        order=np.argsort(vals('U_m'))
        assert np.array_equal(order,np.argsort(vals('RotD50_T1_mps2')))
        info[sc]=dict(target_instrument_PGA_mps2=s[0]['instrument_PGA_mps2'],ratio_to_I8=s[0]['ratio_to_I8'],
                      D10_short=short,T1_RotD50_order_equals_U_order=True,
                      mean_T1_spectral_ratio=float(vals('T1_PSA_ratio').mean()),
                      RotD50_project_screen=diag[sc]['global_rotD50_screen_20pct']=='True',
                      XZ_project_screen=diag[sc]['both_directions_screen_20pct']=='True')
        z=dict(scenario=sc,control=s[order[-1]]['record'],n=7,short_n=len(short),
               U_median_m=np.median(vals('U_m')),U_mean_m=np.mean(vals('U_m')),
               A_median_mps2=np.median(vals('A_abs_mps2')),A_mean_mps2=np.mean(vals('A_abs_mps2')))
        for m in METRICS:
            v=vals(m);pk=int(np.argmax(abs(v)))
            assert s[pk]['record']==z['control']
            z[m]=v[pk]
            mean=v.mean();sd=v.std(ddof=1)
            rec=dict(scenario=sc,metric=m,n=len(v),mean=mean,sample_sd=sd,cv_pct=100*sd/abs(mean),
                     median=np.median(v),min=v.min(),max=v.max(),envelope=v[pk],control=s[pk]['record'],
                     n_D10_ge_5T1=int(sum(keep)),mean_D10_ge_5T1=v[keep].mean(),
                     D10_subset_mean_change_pct=100*(v[keep].mean()/mean-1),
                     mean_excluding_control=np.delete(v,pk).mean())
            table.append(rec);pairs[sc,m]=rec
        summary.append(z)
    assert [info['I8'+c]['D10_short'] for c in 'FDR']==[['F03'],['D02','D03','D06'],['R01','R02','R06']]
    for mode,grids in [('same_record',[['I'+k+c for k in '678'] for c in 'FDR']),
                       ('different_records',[['I'+k+c for c in 'FDR'] for k in '678'])]:
        for grid in grids:
            for start,end in combinations(grid,2):
                for m in METRICS:
                    a,b=pairs[start,m],pairs[end,m]
                    x=dict(kind=mode,start=start,end=end,metric=m,mean_start=a['mean'],mean_end=b['mean'],
                           delta_mean_signed=b['mean']-a['mean'],ratio_of_means=b['mean']/a['mean'],
                           ratio_of_medians=b['median']/a['median'],ratio_of_envelopes=b['envelope']/a['envelope'])
                    lim=['','']
                    if mode=='same_record':
                        ratios=[]
                        for v,w in zip(series[start],series[end]):
                            assert v['record']==w['record']
                            ratios.append(w[m]/v[m])
                            if m in METRICS[:2]:
                                assert abs(w[m]/v[m]-w['ratio_to_I8']/v['ratio_to_I8'])<1.e-12
                        lim=[min(ratios),max(ratios)]
                    x['per_record_ratio_min'],x['per_record_ratio_max']=lim
                    checks.append(x)
    assert len(checks)==126
    write('stats',table);write('summary',summary);write('comparisons',checks)
    ver.update(scenarios=info,control_I8=REP,short_count_by_unique_record=7,short_rule='First to last crossing samples where |a_XZ| >= 0.1 max|a_XZ|, D10 < 5*T1',
               scenarios_count=len(summary),statistics_count=len(table),contrasts_count=len(checks),
               signed_compression='C31_S3_MPa is the signed minimum. Positive ratios correspond to compression magnitude.',
               same_source_record_across_FDR=0,distinct_event_ids=len({r['source_record'].split('.')[0] for r in data}),
               new_rotations=0,new_wind_combinations=0)
    late=[r['case_id']+' '+r['metric'] for r in events if r['margin_to_end_s']<T]
    ev=max((r for r in events if r['metric']=='U_m'),key=lambda r:r['end_abs_over_peak'])
    ver['end_check']=dict(peak_on_final_sample=sum(r['margin_to_end_s']==0 for r in events),peak_during_last_T1=late,
                           max_end_U_over_peak=ev['end_abs_over_peak'],record=ev['record'],after_end='no extrapolation')
    ver['max_loss_50ms_pct']={m:max(r['loss_50ms_pct'] for r in events if r['metric']==m) for m in METRICS[2:]}
    cv=rows('levels_coverage.csv')
    ver['coverage_250ms']={m:dict(max_gap_pct=max(float(r['gap_abs_pct']) for r in cv if r['metric']==m),
                                  missed_full_points=sum(r['full_point_monitored']=='0' for r in cv if r['metric']==m)) for m in METRICS[2:]}
    ver['initial_envelopes']={e['metric']:e['initial_envelope'] for e in events[:7]}
    ver['sha256']={str(p):sha(p) for p in [K/'input_manifest63.csv',K/'screen_receipts.csv',K/'modal_spectra630.csv',K/'suite_diagnostics.csv',K/'selected_catalog_metadata.csv',
                         'pulse_history.json','pulse_manifest.json','monitors.csv','source7.csv','events7.csv',
                         'rna_X.npy','rna_Z.npy','stress_X.npy','stress_Z.npy','levels_wave.py','levels_analysis.py',
                         *['levels_'+name+'.csv' for name in ['peaks','events','stats','summary','comparisons','native','coverage']],'levels_ip.csv.gz']}
    P('levels_checks.json').write_text(json.dumps(ver,indent=2,allow_nan=False),encoding='utf8')
    print('Validated: 63 cases, 441 response events, 7938 IP extrema, 126 contrasts.')
if __name__=='__main__':
    stats(*solve())
