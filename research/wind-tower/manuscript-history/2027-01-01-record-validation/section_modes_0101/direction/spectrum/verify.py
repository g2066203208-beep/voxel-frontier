"""Independent readback of the public summary, intervals and strongest counterexample.
From the root of this study run python section_modes_0101/direction/spectrum/verify.py.
Only NumPy and the files in this folder are needed. No external input package.
"""
from pathlib import Path as P
import csv,io,gzip,json,collections,hashlib,itertools,math
import numpy as np
here=P(__file__).resolve().parent
def read(n):
    with (here/n).open(encoding='utf-8-sig')as fp:return list(csv.DictReader(fp))
def H(n):return hashlib.sha256((here/n).read_bytes()).hexdigest()
def save(name,z):
    with (here/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(z[0]),lineterminator='\n')
        w.writeheader();w.writerows(z)
models=['A90','B90','S90','T90'];methods=['frequency','mass','section']
groups={z['scenario']:z['group']for z in read('groups.csv')}
arc=collections.defaultdict(list)
for r in read('intervals.csv'):
    arc[r['scenario']].append((float(r['left_deg']),float(r['right_deg'])))
def inside(sc,z):
    t=z%90.
    return any(l-1e-9<=t<=h+1e-9 for l,h in arc[sc])
def hulls():
    dat=collections.defaultdict(lambda:collections.defaultdict(lambda:collections.defaultdict(list)))
    with gzip.open(here/'hulls.csv.gz','rt',encoding='ascii')as fp:
        for r in csv.DictReader(fp):
            dat[r['scenario']][int(r['mode'])][r['record']].append([float(r['px'])/float(r['target']),float(r['pz'])/float(r['target'])])
    assert len(dat)==9 and all(len(v)==10 for v in dat.values())
    return dat
def levels(data,angles):
    t=np.deg2rad(angles)
    R=np.stack((np.concatenate([np.cos(t),np.sin(t)]),np.concatenate([-np.sin(t),np.cos(t)])))
    out=[]
    for mode,sub in sorted(data.items()):
        assert len(sub)==7
        y=np.array([(np.asarray(g)@R).max(0) for g in sub.values()])
        out.append(y.mean(0).reshape(2,len(angles)))
    return np.array(out)
def spectrum():
    a=hulls();tab=read('recheck_spectra.csv')
    assert len(tab)==620
    d=0.;allangles=0;ms=0.;mismatch=0
    for sc,dat in sorted(a.items()):
        grid=np.arange(9000)/100.
        lev=np.concatenate([levels(dat,q) for q in np.array_split(grid,24)],axis=2)
        D=100*np.max(abs(lev-1.),axis=(0,1))
        assert all((e<=20.)==inside(sc,t)or abs(e-20.)<=1e-8 for e,t in zip(D,grid))
        cv=[r for r in read('curves.csv') if r['scenario']==sc]
        assert max(abs(D[::25]-np.array([float(r['maximum_pct'])for r in cv])))<1e-8
        l=[x for pair in arc[sc]for x in pair if x>0.00001 and x<89.99999]
        if l:
            e=100*np.max(abs(levels(dat,l)-1.),axis=(0,1))
            assert np.max(abs(e-20))<1e-8
        m=[r for r in tab if r['scenario']==sc]
        theta=sorted(set(float(r['theta'])for r in m));allangles+=len(theta)
        if not theta:continue
        z=levels(dat,theta)
        for r in m:
            val=100*(z[sorted(dat).index(int(r['mode'])),'XZ'.index(r['axis']),theta.index(float(r['theta']))]-1.)
            mean=np.mean([float(r['pair'+str(j)])for j in range(1,8)])
            assert abs(mean-float(r['mean']))<1e-10
            assert abs(100*(mean/float(r['target'])-1)-float(r['signed_pct']))<1e-8
            d=max(d,abs(val-float(r['signed_pct'])))
            ms=max(ms,abs(val))
    assert ms<=20+1.e-7 and d<1.e-7
    return dict(scenarios=len(a),grid_angles_per_scenario=9000,checked_common_rotations=allangles,
        seven_pair_axis_period_values=len(tab),max_independent_spectrum_gap_pp=d,largest_checked_pct=ms)
def main():
    mom=read('recheck_peaks.csv');spectrum_rows=read('recheck_spectra.csv')
    keys={r['key'] for r in mom}
    assert len(keys)==7 and len(mom)==43
    for r in mom:
        dev=[abs(float(x['signed_pct']))for x in spectrum_rows if x['scenario']=='I'+r['key'].split('_')[-1][:2]and x['theta']==r['theta']]
        assert len(dev)==20 and abs(max(dev)-float(r['max_spectrum_pct']))<1e-9
        delta=float(r['M90'])-float(r['M39'])
        assert abs(delta-(float(r['wind_proj'])+float(r['quake_proj'])-float(r['direction_gap'])-float(r['time_gap'])))<1e-8
        assert abs(abs(delta)/float(r['M90'])*100.-float(r['freq_abs_pct']))<1e-9
        assert float(r['max_direct_difference_MNm'])<1.e-8
    rows=[];missed=[];details=[];eps=0
    for model in models:
        tab=read(model+'_valid.csv')
        assert len(tab)==756 and len(set((z['key'],z['method'])for z in tab))==756
        assert len(set(z['key']for z in tab))==252
        for z in tab:
            assert groups[z['scenario']]==z['group']!='none'
            assert 'I'+z['key'].split('_')[-1][:2]==z['scenario']
            for measure in ('peak','trace'):
                lo=float(z[measure+'_lo_pct']);hi=float(z[measure+'_hi_pct'])
                assert 0<=hi-lo<=.000040001 and (lo<=1)==(hi<=1)
                eps=max(eps,hi-lo)
                assert inside(z['scenario'],float(z['theta_'+measure]))
            assert abs((1-float(z['M39_MNm'])/float(z['M90_MNm']))*100-float(z['signed_pct']))<1e-8
            assert abs(abs(float(z['signed_pct']))-float(z['peak_lo_pct']))<1e-8
            both=max(float(z[k+'_hi_pct']) for k in ('peak','trace'))<=1
            assert both==bool(int(z['both_pass']))
            if z['group']=='oblique':
                assert not z['missed'] and not z['four_peak_pct']
            else:
                assert int(z['missed'])==int(float(z['peak_lo_pct'])>1 and float(z['four_peak_pct'])<=1)
                if z['missed']=='1':
                    missed.append(z)
                    if model=='A90':
                        assert z['method']=='frequency' and z['key']in keys
                        chk=[r for r in mom if r['key']==z['key']]
                        get=lambda f:max(float(r['freq_abs_pct'])for r in chk if f(float(r['theta'])))
                        assert abs(get(lambda t:t%90==0)-float(z['four_peak_pct']))<1.e-8
                        assert abs(get(lambda t:True)-float(z['peak_lo_pct']))<1.e-8
        for mk in methods:
            for g,n in [('cardinal',168),('oblique',84)]:
                a=[z for z in tab if z['method']==mk and z['group']==g]
                assert len(a)==n and len({z['key']for z in a})==n
                n1=sum(float(r['peak_lo_pct'])>1 for r in a)
                n4=sum(float(r['four_peak_pct'])>1 for r in a) if g=='cardinal'else ''
                nm=sum(int(r['missed'])for r in a)if g=='cardinal'else ''
                if g=='cardinal':assert nm==n1-n4
                tr=sum(float(r['trace_lo_pct'])>1 for r in a)
                summary=dict(model=model,method=mk,group=g,n=n,records=len({r['record']for r in a}),events=len({r['event']for r in a}),
                    four_gt1=n4,peak_gt1=n1,missed=nm,trace_gt1=tr,joint_pass=sum(int(r['both_pass'])for r in a))
                for m in ('peak','trace'):
                    for ext in ('lo','hi'):
                        k=m+'_'+ext+'_pct';summary[k]=max(float(r[k])for r in a)
                rows.append(summary)
                if mk=='section': assert n1==tr==0
        for sc in groups:
            a=[z for z in tab if z['method']=='frequency'and z['scenario']==sc]
            if not a:continue
            assert len(a)==42
            b=groups[sc]=='cardinal'
            details.append(dict(model=model,scenario=sc,n=42,four_gt1=sum(float(r['four_peak_pct'])>1 for r in a)if b else '',
              spectral_gt1=sum(float(r['peak_lo_pct'])>1 for r in a),missed=sum(int(r['missed'])for r in a) if b else ''))
    save('summary.csv',rows);save('missed.csv',missed);save('by_scenario.csv',details)
    A=[r for r in missed if r['model']=='A90']
    assert len(A)==7
    worst=max(A,key=lambda r:float(r['peak_lo_pct']))
    key=worst['key'];assert key=='W50_30_8F03'
    z=np.load(here/'paired_moments.npz');M=z['MNm'];assert M.shape==(4,2,21278)
    y=np.hypot(M[:,0],M[:,1]);t=z['shift_s']+np.arange(y.shape[1])*z['dt']
    peak=y.max(1);idx=y.argmax(1);ratio=100*abs(1-peak/peak[0])
    u=next(r for r in mom if float(r['theta'])==float(z['direction']) and r['key']==key)
    for i,k in enumerate(('freq_abs_pct','mass_abs_pct','section_abs_pct'),1):
        assert abs(ratio[i]-float(u[k]))<1.e-8
    assert abs(t[idx[0]]-float(u['t90']))<1e-9 and abs(t[idx[1]]-float(u['t39']))<1e-9
    assert idx[0]==idx[2]==idx[3]!=idx[1]
    at=[dict(method=str(z['method'][i]),t_early=t[idx[1]],t_late=t[idx[0]],
        M_early=y[i,idx[1]],M_late=y[i,idx[0]],peak=peak[i],time=t[idx[i]],gap_pct=ratio[i])for i in range(4)]
    save('two_peaks.csv',at)
    ints=sorted([r for r in mom if r['key']==key and 155.6<float(r['theta'])<164],key=lambda r:float(r['theta']))
    assert [float(r['theta'])for r in ints]==list(range(156,164))and all(float(r['freq_abs_pct'])>1 and float(r['max_spectrum_pct'])<20 for r in ints)
    act=read('omitted_modes.csv')
    for r in mom:
        v=[q for q in act if q['key']==r['key'] and q['theta']==r['theta']]
        if not v:continue
        assert len(v)==51
        for h,k in [('wind_proj','wind'),('quake_proj','seismic')]:
            assert abs(sum(float(q[k])for q in v)-float(r[h]))<1.e-8
    windows=read('peak_windows.csv');local=read('window_maxima.csv')
    assert len(windows)==82 and len(local)==4
    for v in windows:
        i=round((float(v['time_s'])-float(z['shift_s']))/float(z['dt']))
        for j,n in enumerate(z['method']):assert abs(y[j,i]-float(v[str(n)]))<1.e-9
    for v in local:
        focus=max([r for r in windows if r['window']==v['window']],key=lambda r:float(r[v['method']]))
        assert float(focus['time_s'])==float(v['local_time_s']) and float(focus[v['method']])==float(v['local_MNm'])
    for r in rows:
        g=[q for q in details if q['model']==r['model']and groups[q['scenario']]==r['group']]
        if r['method']=='frequency':
            assert sum(z['spectral_gt1'] for z in g)==r['peak_gt1']
            if r['group']=='cardinal':assert sum(z['four_gt1'] for z in g)==r['four_gt1']
    assert len({r['key'] for r in missed if r['model']=='A90'})==len(A)
    value=spectrum()
    val=dict(checked_rows=4*756,max_bound_width_pp=eps,spectrum=value,verified_rotations=len(mom),
        missed_original=len(A),distinct_missed_pairs=len({q['record']for q in A}),distinct_missed_events=len({q['event']for q in A}),
        max_input_rebuild_MNm=max(float(z['max_direct_difference_MNm'])for z in mom),
        example=key,example_direction=int(z['direction']),angular_samples=len(ints),time_samples=len(t),
        files={f.name:H(f.name) for f in here.iterdir()if f.suffix in ('.csv','.gz','.npz','.json') and f.name!='verified.json'})
    print(json.dumps({k:x for k,x in val.items()if k!='files'},indent=1))
    (here/'verified.json').write_text(json.dumps(val,sort_keys=True,indent=1)+'\n','utf8')
if __name__=='__main__':main()
