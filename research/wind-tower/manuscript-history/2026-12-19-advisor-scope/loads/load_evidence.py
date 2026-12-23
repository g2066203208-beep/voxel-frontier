"""Reuse archived signed motions. Run with a PR #65 checkout as the only argument."""
import csv, hashlib, json, math, pathlib, sys
import numpy as np
P=pathlib.Path
here=P(__file__).resolve().parent
archive=P(sys.argv[1])/'research/wind-tower/manuscript-history'
s=archive/'2026-12-18-followup/spec'
p=archive/'2026-12-18-original-advisor-response'
v=archive/'2026-12-18-followup/independent-review'
sources={}
def digest(f):
    h=hashlib.sha256(f.read_bytes()).hexdigest()
    sources[str(f.relative_to(archive)).replace(chr(92),'/')]=h
    return h
def read(f):
    digest(f)
    with f.open(encoding='utf-8-sig', newline='') as r:
        return list(csv.DictReader(r))
def write(f,rows):
    with (here/f).open('w',encoding='utf-8',newline='') as out:
        w=csv.DictWriter(out,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def maxdiff(a,b):
    return float(np.max(np.abs(a-b)))
assert digest(s/'histories.npz')=='c84893421e1b77a65662c7be446a3c449ccff2dc9ca131e7acbb1bb2622075ce'
data=np.load(s/'histories.npz')
h,t=data['T1_CD'],data['t_s']
assert h.shape==(49800,13) and maxdiff(t,30+np.arange(len(t))*.005)<1e-9
levels={r['scenario']:r for r in read(s/'site.csv')}
anchor={r['scenario']:r for r in read(s/'anchors.csv') if r['eq']=='EQ07' and r['branch']=='CD'}
raw={float(r['T_s']):float(r['RotD50']) for r in read(s/'raw_spectra.csv') if r['eq']=='EQ07'}
old={(r['scenario'],r['case']):r for r in read(s/'levels/peaks.csv')}
targets=read(s/'targets.csv')
# U x,z and absolute A x,z are signed, in the same reference axes.
# Wind already includes the initialization and its 30 s history.
W,E=h[:,2:6],h[:,6:10]
assert maxdiff(np.linalg.norm((W+E)[:,:2],axis=1),h[:,10])<1e-9
assert maxdiff(np.linalg.norm((W+E)[:,2:],axis=1),h[:,11])<1e-9
rows=[]; times=[]; errors=[]
for key in ('I7F','I7D','I7R'):
    a=anchor[key]; g=levels[key]; k=float(a['raw_scale'])
    ratio=k/float(anchor['I7R']['raw_scale'])
    t1=float(g['T1_s']);tg=float(g['tg_s'])
    assert .5<=k<=5 and abs(raw[t1]*k-float(g['CD_at_T1']))<1e-9
    target={float(z['T_s']):float(z['CD_target']) for z in targets if z['scenario']==key}
    assert len(target)==83
    assert abs(raw[tg]*k/target[tg]-float(a['at_Tg_over_target']))<1e-10
    eq=E*ratio
    assert maxdiff(eq,h[:,6:10]*float(g['CD_at_T1'])/float(levels['I7R']['CD_at_T1']))<1e-9
    # Existing cases are read back as numerical controls. No response solver called.
    for case,y in [('EQ07',eq),('1ETM+EQ07',W+eq)]:
        row=dict(scenario=key,case=case,origin='new_signed_sum' if key=='I7F' else 'archive_check',
                 alpha_max=g['alpha_max'],Tg_s=tg,raw_scale=k,T1_s=t1,T1_target_ms2=target[t1],
                 T1_fit_ms2=raw[t1]*k,Tg_fit_over_target=raw[tg]*k/target[tg],
                 PGA_X_ms2=np.abs(h[:,0]).max()*ratio,PGA_Z_ms2=np.abs(h[:,1]).max()*ratio)
        for u,i in [('U_m',0),('A_ms2',2)]:
            r=np.linalg.norm(y[:,i:i+2],axis=1)
            loc=int(np.argmax(r)); col=u[0]+'_time_s'
            row[u],row[col]=r[loc],t[loc]
            if key!='I7F':
                errors.append(abs(float(old[key,case][u])-r[loc]))
                assert abs(float(old[key,case][col])-t[loc])<1e-9
            if case=='1ETM+EQ07':
                w=W[loc,i:i+2]; e=eq[loc,i:i+2]
                assert abs(np.dot(w,w)+np.dot(e,e)+2*np.dot(w,e)-r[loc]**2)<1e-9
                times.append(dict(scenario=key,response=u,t_s=t[loc],W_X=w[0],W_Z=w[1],E_X=e[0],E_Z=e[1],
                                   W_norm=np.linalg.norm(w),E_norm=np.linalg.norm(e),twice_dot=2*np.dot(w,e),
                                   combined_norm=r[loc]))
        rows.append(row)
assert max(errors)<1e-9
write('I7_levels.csv',rows); write('I7_peak_vectors.csv',times)
# Quantify nested exceedance vs mutually exclusive intensity bands.
inp=read(p/'conditional_probabilities.csv')
rates=[-math.log1p(-x)/50 for x in (.632,.1,.02,0.)]
bins=['F_to_D','D_to_R','R_and_above']
x=[]
for j,level in enumerate(('frequent','design','rare')):
    band=rates[j]-rates[j+1]
    line=[r for r in inp if r['seismic_exceedance_level']==level]
    assert len(line)==6 and sum(int(a['hours']) for a in line)==184080
    for a in line:
        q=int(a['hours'])/184080.
        assert abs(float(a['p_at_least_once_20y'])+math.expm1(-20*rates[j]*q))<1e-11
        x.append(dict(intensity_band=bins[j],wind_lower=a['wind_lower_m_s'],wind_upper_exclusive=a['wind_upper_exclusive_m_s'],
                      n_hours=a['hours'],q_background=q,band_rate_yr=band,band_share_given_ge_F=band/rates[0],
                      joint_rate_yr=band*q,joint_share_given_ge_F=band*q/rates[0],
                      scenario_p20=-math.expm1(-20*band*q)))
assert abs(sum(a['joint_rate_yr'] for a in x)-rates[0])<1e-12
assert abs(sum(a['joint_share_given_ge_F'] for a in x)-1)<1e-12
write('joint_weights.csv',x)
ret=read(p/'return_levels.csv')
for r in ret:assert abs(float(r['p_exceed_20y'])-(1-(1-1/int(r['return_years']))**20))<1e-9
# Distinguish scenarios, independent records and fitted candidate groups.
fit=read(v/'minimax_screen.csv')
assert len(fit)==9 and [r['scenario'] for r in fit if float(r['minimax_error'])<=.2]==['I6D','I6R','I7D','I8F']
assert all(r['period_points']=='81' for r in fit)
digest(v/'verification.json')
review=json.loads((v/'verification.json').read_text('utf8'))
assert review['suite_count']==52 and review['records']==11
assert len(read(v/'spectrum_screen.csv'))==len(fit)==9
c=read(p/'time-domain/combined_cases.csv')
e=read(p/'time-domain/pure_earthquake_cases.csv')
assert len(c)==len(set(tuple(r[k] for k in ('scenario','damping','onset_s','wind','eq')) for r in c))==252
assert len(e)==len(set(tuple(r[k] for k in ('scenario','damping','record')) for r in e))==42
summary=dict(source_commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a',model='BF8, 30 modes, 1%, EQ07, 11.4 m/s 1ETM, CD extension',
             direct_integration=False,abaqus_solver=False,samples=len(t),start_s=t[0],end_s=t[-1],dt_s=.005,
             check_prior_peaks_max_abs_diff=float(max(errors)),new_cases=['I7F EQ07','I7F 1ETM+EQ07'],
             phase_rule='horizontal X,Z sums before norm and maximum; absolute acceleration contains ground motion once',
             scale_limit=[.5,5],nested_rate_per_year=rates[:3],band_rate_per_year=[rates[j]-rates[j+1] for j in range(3)],
             sum_of_weighted_band_rates=sum(r['joint_rate_yr'] for r in x),conditional_weights_sum=sum(r['joint_share_given_ge_F'] for r in x),
             wind_probability_model='random hourly background; independent of earthquake arrivals; no operating-state model',
             source_sha256=sources)
(here/'checks.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(rows[0],rows[1], x[7], summary['band_rate_per_year'])
