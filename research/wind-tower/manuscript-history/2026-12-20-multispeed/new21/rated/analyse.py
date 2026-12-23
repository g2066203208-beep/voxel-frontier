"""Reduce the two rated-wind combinations. No solver, interpolation or scalar-peak superposition.
python -B analyse.py D:/WT52/FE21
Times in *_t_s are on the original step clock (offset +30 s unless E07).
RP = 160 m. Ring values are unweighted means of signed horizontal components
at one time, then ground motion is added, then the norm and the peak are taken.
W11 is reconstructed. A/* and A120/* supply independent E07 results except rings.
"""
from pathlib import Path
import sys
import csv
import json
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OUT = HERE/'results'
sys.path[:0] = [str(BASE/'sections'), str(BASE/'solve')]
from section import geometry, integrate, manufactured, stats, sha, mag, NAMES, table
from compare_results import mises, num, site

C, F, W, E = 'C11', 'F11', 'W11', 'E07'
CASES = (W, E, F, C)
SOURCE = {W: 'signed_combination', E: 'A_native', F: 'F11_step', C: 'C11_step'}
SPEED = {'09':9.343881, '11':11.4, '15':15., '19':19.20214, '24':24.}
KEYS = ['S11', 'S22', 'S33', 'S12', 'S13', 'S23']
RP = ['U1', 'U3', 'A1', 'A3']
NOMINAL = {100:315., 120:295.}
AX = 'FLANGE_SOLID-1'
# The last frame is the actual end of the record, not an extra full interval.
TICK = np.arange(49800)
def grid(every):
    return np.unique(np.r_[TICK[::every], TICK[-1]])
def clock(case, every):
    return grid(every)/200. + (0. if case == E else 30.)
def check_time(t, case, every):
    expect = clock(case, every)
    if case != E:
        expect = np.r_[np.arange(0, 6000, every)/200., expect]
    assert t.shape == expect.shape and mag(t-expect) < 2.e-5, (case, every, t.shape, expect.shape)
def load(path):
    return json.loads(path.read_bytes())
def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def split(c, f, k):
    return (f-k*c)/(1.-k), (c-f)/(1.-k)
def relcheck(calc, ref):
    return dict(max_abs=mag(calc-ref), relative_abs_max=mag(calc-ref)/mag(ref) if mag(ref)>0 else None)
def peak(x, t):
    i = int(x.argmax())
    return float(x[i]), float(t[i])
def pct(a, b):
    return 100.*(float(b)/float(a)-1.) if abs(a)>1.e-12 else None
def scenario(case):
    return {W:'none', E:'I7R', F:'I7F', C:'I7R'}[case]
def motion(k, audit):
    d = BASE/'seismic'
    entries = {r['output']:r for r in load(d/'inputs.json')['inputs']}
    ground = {}
    for case in (C, F):
        path = d/(scenario(case)+'_EQ07.csv')
        assert sha(path) == entries[path.name]['sha256']
        v = np.loadtxt(path, delimiter=',', skiprows=1)
        assert v.shape == (49800, 3) and mag(v[:,0]-clock(E, 1)) < 1.e-8
        ground[case] = v[:,1:]
    ground[E] = ground[C]
    ground[W] = np.zeros_like(ground[C])
    audit['max_ground_error_ms2'] = mag(k*ground[C]-ground[F])
    assert 0 < k < 1 and audit['max_ground_error_ms2'] < 1.e-9
    return ground

def history(src, case, kind):
    with np.load(src/(case+'_'+kind+'.npz'), allow_pickle=False) as z:
        out = {key:z[key] for key in z.files}
    assert all(np.all(np.isfinite(x)) for x in out.values())
    return out

def acceleration(mm, src, eq, meta, ground, audit, answer):
    k = meta['ratio']
    rp, ring, data = {}, {}, []
    for case in (C, F, E):
        h = history(eq if case==E else src, case, 'reference')
        check_time(h['t'], case, 1)
        assert h['rel'].shape == (len(h['t']), 4)
        rp[case] = h['rel']
        if case == E:
            continue
        g = history(src, case, 'rings')
        check_time(g['t'], case, 5)
        assert g['rel'].shape == (8, len(g['t']), 2)
        ring[case] = g['rel']
        detail = load(src/(case+'_geometry.json'))
        assert [r['name'] for r in detail] == meta['rings']
        assert [r['points'] for r in detail] == [48]*5+[24]*3
        assert mag(num(detail,'height_m')-g['h']) < 1.e-5 and np.all(np.diff(g['h'])>0)
        assert abs(g['h'][-1]-158.) < 1.e-3
        if data:
            assert detail == data
        data = detail
    audit['prequake_max_rp_U_A'] = np.max(abs(rp[C][:6000]-rp[F][:6000]),axis=0).tolist()
    audit['prequake_max_ring_ms2'] = mag(ring[C][:,:1200]-ring[F][:,:1200])
    for case in (C, F):
        rp[case] = rp[case][6000:]
        ring[case] = ring[case][:,1200:]
    rp[W], estimate = split(rp[C],rp[F],k)
    audit['E07_RP'] = {name:relcheck(estimate[:,i],rp[E][:,i]) for i,name in enumerate(RP)}
    ring[W], ring[E] = split(ring[C],ring[F],k)
    for case in CASES:
        x = rp[case]
        u = np.linalg.norm(x[:,:2],axis=1)
        a = np.linalg.norm(x[:,2:]+ground[case],axis=1)
        entry = answer[case]
        entry['reference_samples'] = len(u)
        entry['U_m'], entry['U_t_s'] = peak(u,clock(case,1))
        entry['Aa_m_s2'], entry['Aa_t_s'] = peak(a,clock(case,1))
        # Subsample RP only for the comparison of elevations.
        ix = grid(5)
        vals = np.concatenate((ring[case],x[ix,2:][None,:,:]),axis=0)
        accel = vals + ground[case][ix][None,:,:]
        levels = data+[dict(name='ASSEMBLY.1', instance='ASSEMBLY', height_m=160., points=1)]
        for i, level in enumerate(levels):
            q = np.linalg.norm(accel[i],axis=1)
            j = int(q.argmax())
            source = 'signed_combination' if case==E and i<8 else SOURCE[case]
            yield_row = dict(mm=mm, case=case, source=source, eq=scenario(case), ring=level['name'],
                     height_m=round(level['height_m'],5), nodes=level['points'], samples=len(q),
                     Aa_m_s2=q[j], Aa_t_s=clock(case,5)[j], phase_s=ix[j]/200.,
                     Arel1=vals[i,j,0], Arel3=vals[i,j,1], ag1=ground[case][ix[j],0],
                     ag3=ground[case][ix[j],1], Aa1=accel[i,j,0], Aa3=accel[i,j,1],
                     Arel_max_m_s2=np.linalg.norm(vals[i],axis=1).max())
            HEIGHT.append(yield_row)
        entry['Aa_RP_025_m_s2'] = float(a[ix].max())
        assert abs(entry['Aa_RP_025_m_s2'] - HEIGHT[-1]['Aa_m_s2']) < 1.e-10
    return rp[W]

def fields(mm, src, eq, meta, audit, answer):
    k = meta['ratio']
    with np.load(src/'gravity.npz') as z, np.load(eq/'gravity.npz') as z0:
        s0, xyz = z[AX], z['xyz']
        assert s0.shape==(55296,6) and mag(z0[AX]-s0)<1.e-6 and mag(xyz-z0['xyz'])<1.e-6
    radii = np.hypot(xyz[:,0],xyz[:,2])
    frame, probe, idx = {}, {}, None
    for case in (C, F, E):
        path = eq if case==E else src
        rs = rows(path/(case+'_frames.csv'))
        check_time(num(rs,'t_s'),case,200)
        pts = history(path,case,'points')
        hist = history(path,case,'hist')
        check_time(hist['t'],case,10)
        if idx is None:
            idx = hist['ip_index']
        assert idx.shape==(48,) and np.array_equal(idx,hist['ip_index']) and np.array_equal(idx,pts['probes'])
        assert mag(s0[idx]-hist['s0'])<1.e-6
        table0 = pts['top']
        assert mag(table0[:,0]-num(rs,'t_s'))<1.e-7
        assert mag(s0[table0[:,1].astype(int)]-table0[:,2:8])<1.e-6
        assert mag(mises(table0[:,2:8]+table0[:,8:])-num(rs,'plate_MPa'))<1.e-6
        frame[case] = rs[-250:]
        probe[case] = hist['ds']
        hit = np.searchsorted(np.rint(hist['t']*200),np.rint(num(rs,'t_s')*200))
        assert mag(hist['t'][hit]-num(rs,'t_s'))<2.e-5
        answer[case]['matched_maxdiff_MPa'] = mag(hist['ds'][:,hit].transpose(1,0,2)-pts['ds'])
        assert answer[case]['matched_maxdiff_MPa']<.002
    audit['prequake_max_probe_MPa'] = mag(probe[C][:,:600]-probe[F][:,:600])
    for case in (C, F):
        probe[case] = probe[case][:,600:]
    probe[W], est = split(probe[C],probe[F],k)
    audit['E07_probe_MPa'] = relcheck(est,probe[E])
    wind = rows(src/'wind_check.csv')
    assert len(wind)==250 and mag(num(wind,'t_s')-clock(W,200))<2.e-5
    assert mag(num(wind,'phase')-clock(E,200))<2.e-5
    assert mag(mises(np.stack([num(wind,key) for key in KEYS],axis=1))-num(wind,'wind_MPa'))<1.e-6
    audit['E07_flange_MPa'] = dict(frames=250, ip_per_frame=55296,
          max_abs=mag(num(wind,'eq_max_component_err_MPa')),
          relative_abs_max=mag(num(wind,'eq_max_component_err_MPa'))/mag(num(wind,'eq_component_max_MPa')),
          F11_vm_recovery_error=mag(num(wind,'freq_from_rare_MPa_maxdiff')))
    frame[W] = []
    for row in wind:
        el, ip = map(int,row['wind_ip'].split('/IP'))
        j = (el-1)*8+ip-1
        frame[W].append(dict(t_s=row['t_s'], plate_MPa=row['wind_MPa'], plate_site=row['wind_ip'],
                            plate_r_m=radii[j], outer_MPa=row['wind_outer_MPa']))
    for case in CASES:
        entry = answer[case]
        rs = frame[case]
        entry['plate_fields'] = len(rs)
        entry.setdefault('matched_maxdiff_MPa',None)
        for tag in ('plate','outer'):
            column = tag+'_MPa'
            p = num(rs,column)
            entry[column], entry[tag+'_t_s'] = peak(p,clock(case,200))
            entry[tag+'_site'] = rs[p.argmax()].get(tag+'_site')
            entry[tag+'_r_m'] = rs[p.argmax()].get(tag+'_r_m')
        v = mises(s0[idx,None,:]+probe[case])
        assert v.shape == (48,4981)
        i,j = np.unravel_index(v.argmax(),v.shape)
        entry.update(selected_MPa=v[i,j],selected_t_s=clock(case,10)[j],selected_site=site(idx[i]),
                     selected_times=v.shape[1],plate_ratio=entry['plate_MPa']/NOMINAL[mm],
                     over_nominal_frames=int(np.sum(num(rs,'plate_MPa')>NOMINAL[mm])))
        for key in ('c31_Smax_MPa','c31_Smin_MPa','s01_vm_MPa','pt_dS11_max_MPa'):
            entry[key] = (np.min if 'min' in key else np.max)(num(rs,key)) if key in rs[0] else None
        for j in range(len(rs)):
            FRAMES.append(dict(mm=mm,case=case,source=SOURCE[case],t_s=clock(case,200)[j],
                          phase_s=clock(E,200)[j],plate_MPa=rs[j]['plate_MPa'],plate_site=rs[j]['plate_site'],
                          outer_MPa=rs[j]['outer_MPa'],outer_site=rs[j].get('outer_site')))
    return frame, wind

def overlap(mm, rp, wind, audit):
    model='W100' if mm==100 else 'W'
    def old(kind):
        records=[r for r in rows(HERE/'input'/('legacy_'+kind+'.csv')) if r['model']==model]
        assert np.array_equal(num(records,'step_s'),np.arange(30,111))
        return records
    history_old, fields_old = old('rp'), old('fields')
    agreement = []
    for i,(h,r,w) in enumerate(zip(history_old,fields_old,wind)):
        expected = r['flange_el']+'/IP'+r['flange_ip']
        same = expected==w['wind_ip']
        row = dict(mm=mm, legacy=model, t_s=30+i,
                  **{key+'_diff':rp[i*200,j]-float(h[key]) for j,key in enumerate(RP)},
                  legacy_MPa=r['flange'], wind_MPa=w['wind_MPa'],
                  flange_diff_MPa=float(w['wind_MPa'])-float(r['flange']),
                  outer_diff_MPa=float(w['wind_outer_MPa'])-float(r['outer']),
                  legacy_ip=expected,wind_ip=w['wind_ip'],same_ip=int(same),
                  max_abs_tensor_diff_MPa=max(abs(float(w[key])-float(r[key])) for key in KEYS) if same else None)
        agreement.append(row)
    LEGACY.extend(agreement)
    matched = [r for r in agreement if r['same_ip']]
    audit['old_wind'] = dict(model=model,integer_times=len(agreement), same_ip=len(matched),
          max_abs_errors={key:mag(num(agreement,key)) for key in
              ['U1_diff','U3_diff','A1_diff','A3_diff','flange_diff_MPa','outer_diff_MPa']},
          max_abs_matched_tensor_MPa=mag(num(matched,'max_abs_tensor_diff_MPa')) if matched else None)

def sections(mm,src,eq,meta,audit,frame):
    cuts, geo = geometry(eq.parent/'run.inp')
    audit['manufactured'] = manufactured(cuts,geo)
    k = meta['ratio']
    delta = {}
    with np.load(src/'section_fields.npz') as z, np.load(eq/'section_fields.npz') as a:
        g = {p:z['g_'+p][None,:,:] for p in 'CST'}
        assert max(mag(g[p]-a['g_'+p]) for p in g)<1.e-6
        initial = integrate(cuts,g)
        for case in (C, F, E):
            data = a if case==E else z
            check_time(data[case+'_t'],case,200)
            ds = {p:data[case+'_'+p][-250:] for p in 'CST'}
            delta[case] = integrate(cuts,ds)
            assert mag(initial['T'][0,1]+delta[case]['T'][:,1]-num(frame[case],'pt_force_MN'))<1.e-6
    delta[W] = {}
    audit['E07_sections_max_abs'] = {}
    for part in initial:
        delta[W][part],est = split(delta[C][part],delta[F][part],k)
        audit['E07_sections_max_abs'][part] = np.max(abs(est-delta[E][part]),axis=0).tolist()
    for case in CASES:
        t = clock(case,200)
        plate = num(frame[case],'plate_MPa')
        total = {p:initial[p]+delta[case][p] for p in initial}
        v = {p:a[:,[3,5]] for p,a in total.items()}
        norm = lambda x: np.linalg.norm(x,axis=1)
        j, i, h = (int(np.argmax(a)) for a in [plate,norm(v['CT']),norm(v['S'])])
        qct,mct = stats(total['CT'])
        qs,ms = stats(total['S'])
        TRANSFER.append(dict(case=case,thickness_mm=mm,plate_max_MPa=plate[j],plate_t_s=t[j],
           CT_M_at_plate_MNm=mct[j],S_M_at_plate_MNm=ms[j],C_M_at_plate_MNm=norm(v['C'])[j],
           T_M_at_plate_MNm=norm(v['T'])[j],T_projection_on_CT_MNm=(v['T'][j]@v['CT'][j])/mct[j],
           CT_M_max_MNm=mct[i],CT_M_t_s=t[i],S_M_max_MNm=ms[h],S_M_t_s=t[h],
           CT_Q_max_MN=qct.max(),S_Q_max_MN=qs.max(),max_M_vector_diff_MNm=norm(v['CT']-v['S']).max()))
        if case in (C,F):
            for loc in sorted({j,i,h,96,101}):
                wind = delta[W]['CT'][loc,[3,5]]
                quake = delta[E]['CT'][loc,[3,5]]*(k if case==F else 1.)
                base = initial['CT'][0,[3,5]]
                err = np.linalg.norm(base+wind+quake-v['CT'][loc])
                q = np.linalg.norm(quake)
                w = np.linalg.norm(wind)
                PHASE.append(dict(mm=mm,case=case,t_s=t[loc],phase_s=t[loc]-30.,
                    plate_peak=int(loc==j),CT_M_peak=int(loc==i),S_M_peak=int(loc==h),
                    initial_Mx=base[0],initial_Mz=base[1],wind_dMx=wind[0],wind_dMz=wind[1],
                    quake_dMx=quake[0],quake_dMz=quake[1],wind_dM=w,quake_dM=q,
                    cos_w_e=(wind@quake)/(w*q) if w*q>1.e-10 else None,
                    combined_Mx=v['CT'][loc,0],combined_Mz=v['CT'][loc,1],
                    combined_M=mct[loc],error_MNm=err,combined_Q_MN=qct[loc],plate_MPa=plate[loc]))
        for j0 in range(len(t)):
            SECTIONS.append(dict(mm=mm,case=case,t_s=t[j0],phase_s=clock(E,200)[j0],
               plate_MPa=plate[j0],CT_M_MNm=mct[j0],S_M_MNm=ms[j0],CT_Q_MN=qct[j0],S_Q_MN=qs[j0],
               **{part+'_'+nm:total[part][j0,col] for part in total for col,nm in enumerate(NAMES)}))

def run(fe,mm):
    wd=fe/('R' if mm==100 else 'R120')
    src=wd/'post'
    meta=load(wd/'model.json')
    eq=fe/meta['standalone_parent']/'post'
    assert eq.parent.name==('A' if mm==100 else 'A120')
    assert (src/'finished.json').exists()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (wd/'cont.sta').read_text()
    assert sha(wd/'cont.inp')==meta['sha256']
    assert sha(eq.parent/'run.inp')==meta['standalone_parent_sha256']
    info,old = load(src/'initial.json'),load(eq/'initial.json')
    assert len(info['modes_Hz'])==30 and mag(np.array(info['modes_Hz'])-old['modes_Hz'])<1.e-5
    assert all(abs(info[key]-old[key])<1.e-6 for key in ('PT_MN','PEEQ','gravity_MPa'))
    order=load(src/'order.json')
    assert all(order[case]==KEYS for case in (C,F,E))
    audit=dict(k=meta['ratio'],parent=meta['standalone_parent'],input_sha256=meta['sha256'],
               split_F11=meta.get('split_F11'),initial=info,
               input_hashes={p.name:sha(p) for p in sorted(src.glob('*')) if p.suffix in ('.json','.csv','.npz')})
    ground=motion(meta['ratio'],audit)
    answer={case:dict(mm=mm,case=case,source=SOURCE[case],eq=scenario(case),nominal_MPa=NOMINAL[mm]) for case in CASES}
    rp = acceleration(mm,src,eq,meta,ground,audit,answer)
    frame,wind = fields(mm,src,eq,meta,audit,answer)
    overlap(mm,rp,wind,audit)
    sections(mm,src,eq,meta,audit,frame)
    # Numerical agreement checks, not limits on structural acceptability.
    olderr = audit['old_wind']['max_abs_errors']
    # Historical W contains an extra gravity perturbation. Keep both failed equivalence
    # tests explicit; never substitute those histories in the wind-only comparison.
    proof=load(HERE/'legacy/evidence.json')
    assert proof['W_input_sha256']=='c962e4b787bec7d4a3b0bfd87f1ba6bae009f7b8939bde80a1717b473515224b'
    assert proof['legacy_dynamic_gravity'] is True and proof['rated_dynamic_gravity'] is False
    audit['legacy_equivalence'] = dict(
        legacy_rp=max(olderr[j+'_diff'] for j in RP)<.0001,
        legacy_fields=max(olderr['flange_diff_MPa'],olderr['outer_diff_MPa'])<.01,
        same_loading=False, included_in_new_wind_series=False, evidence='legacy/evidence.json')
    from re import search, I, M
    inputs=[wd/'cont.inp',eq.parent/'cont.inp',fe/('B' if mm==100 else 'B120')/'cont.inp']
    if mm==100:inputs+=[wd/'savedF/cont.inp']
    clean=True
    for path in inputs:
        payload=path.read_text(encoding='ascii').split('*Modal Dynamic',1)[1]
        clean=clean and not search(r'^\s*(?:\*Dload\b|,\s*GRAV\b)',payload,I|M)
    levels=rows(src/'intensity11.csv')
    assert len(levels)==1250
    res={key:max(float(item['direct_residual_MPa'])for item in levels if item['scenario']==key) for key in ['I7F','I7R']}
    audit['direct_six_component_reconstruction_max_MPa']=res
    audit['checks'] = dict(
        no_dynamic_gravity=clean, direct_both_levels=max(res.values())<.002,
        prequake=(max(audit['prequake_max_rp_U_A'])<1.e-5 and audit['prequake_max_ring_ms2']<1.e-5
                  and audit['prequake_max_probe_MPa']<.002),
        E07_RP=max(z['max_abs'] for z in audit['E07_RP'].values())<1.e-5,
        E07_fields=audit['E07_flange_MPa']['max_abs']<.002 and audit['E07_probe_MPa']['max_abs']<.002,
        E07_sections=max(max(z) for z in audit['E07_sections_max_abs'].values())<.0001,
        independent_E07_time_series=(len(wind)==250))
    AUDIT[str(mm)] = audit
    print(mm, audit['checks'],audit['old_wind'],flush=True)
    for case in CASES:
        PEAKS.append(answer[case])
        print(mm,case,*[round(float(answer[case][key]),5) for key in
                        ['U_m','Aa_m_s2','plate_MPa','outer_MPa','selected_MPa','plate_ratio']],flush=True)

def comparisons():
    pctkeys = ('plate_MPa','outer_MPa','plate_ratio','selected_MPa','U_m','Aa_m_s2')
    for case in CASES:
        x,y = [p for p in PEAKS if p['case']==case]
        f,g = [num([r for r in FRAMES if r['case']==case and r['mm']==mm],'plate_MPa') for mm in (100,120)]
        CHANGE.append(dict(case=case,**{name:pct(x[name],y[name]) for name in pctkeys},
                           plate_lower_n=int(sum(g<f)),ratio_lower_n=int(sum(g/295.<f/315.))))
    peaks, tr = {}, {}
    for group in ('A','B','R'):
        peakrows=PEAKS if group=='R' else rows(BASE/('results'+group)/'peaks.csv')
        secrows=TRANSFER if group=='R' else rows(BASE/'sections'/(group+'_transfer.csv'))
        for row in peakrows:
            if row['case'].startswith(('C','W')):
                peaks[int(row['mm']),row['case']]=row
        for row in secrows:
            if row['case'].startswith(('C','W')):
                tr[int(row['thickness_mm']),row['case']]=row
    for mm in (100,120):
        for typ in 'WC':
            for code,speed in SPEED.items():
                key=(mm,typ+code)
                p = peaks[key]
                u = tr[key]
                assert abs(float(u['plate_max_MPa'])-float(p['plate_MPa']))<1.e-5
                FIVE.append(dict(mm=mm,case=key[1],speed_mps=speed,eq='I7R' if typ=='C' else 'none',
                     source='signed_combination' if key[1]==W else 'native_step',
                     **{nm:p[nm] for nm in ('U_m','U_t_s','Aa_m_s2','Aa_t_s','plate_MPa','plate_t_s',
                       'plate_site','outer_MPa','outer_t_s','selected_MPa','selected_t_s','selected_site','plate_ratio')},
                     **{nm:u[nm] for nm in ('CT_M_max_MNm','CT_M_t_s','S_M_max_MNm','S_M_t_s','CT_Q_max_MN','S_Q_max_MN')}))

HEIGHT, LEGACY, PHASE, TRANSFER, SECTIONS, FRAMES = [], [], [], [], [], []
PEAKS, FIVE, CHANGE, AUDIT = [], [], [], {}
if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Do not disable assertions')
    folder=Path(sys.argv[1]).resolve()
    if (folder/'FE21').is_dir():
        folder=folder/'FE21'
    for thickness in (100,120):
        run(folder,thickness)
    OUT.mkdir(exist_ok=True)
    (OUT/'checks.json').write_text(json.dumps(AUDIT,indent=2,allow_nan=False)+'\n',encoding='utf8')
    if not all(all(v['checks'].values()) for v in AUDIT.values()):
        raise ValueError('Review checks.json before using the derived values.')
    comparisons()
    for filename, records in [('peaks',PEAKS),('height',HEIGHT),('legacy_check',LEGACY),
                    ('transfer',TRANSFER),('phase',PHASE),('sections',SECTIONS),('frames',FRAMES),
                    ('five_speed',FIVE),('change_pct',CHANGE)]:
        table(OUT/(filename+'.csv'),records)

