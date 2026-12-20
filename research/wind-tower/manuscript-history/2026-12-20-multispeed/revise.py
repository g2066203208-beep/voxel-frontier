"""Generate a local V31-R52-09 candidate from V31-R52-08 and verified BF8 reports.
No solver, git or network access. No partial manuscript and no replacement of old files.
Run --audit-rated only for a read-only audit of the original two rated records.
"""
from pathlib import Path
from itertools import product
from datetime import date
from copy import deepcopy
import argparse, csv, hashlib, io, json, math, re

HERE = Path(__file__).resolve().parent
PAPER = 'manuscript-advisor-v31.json'
BASE_SHA = 'cfa8a08c13ad154fb6b2f98ecfd06011abfb08ea17a242da072ff51bb1ad837a'
ARCHIVE = '506359994e97fa3615a6e7d6883396d136fc3076f6a68314f6be4f9c2051a6a6'
RATED_TABLE = '084193f9f5791bafec32bde0902d6cfbab2f94509950bd65539afa608b9e359f'
ROM = '4e3fb6257af95ac641c9fe537598d1aa24a26da6588d1e6da0c3adf7818af18d'
SEISMIC = '7cf045bae8be0ce52ef866854fb625bf64fb97c1b0b20aeb36dae14ae3d6eb6d'
SPEEDS = (9.343881, 11.4, 19.20214)
TURB = ('NTM', '1ETM')
WINDOWS = ('common', 'event')
EQ = dict(zip((f'EQ{i:02}' for i in range(1, 8)), (40000,20600,37864,16000,17000,36000,49800)))
METRICS = ('U_m', 'A_ms2', 'tendon_delta_MPa')
UNITS = ('m', 'm/s²', 'MPa')
PRECISION = dict(zip(METRICS, (4, 4, 3)))


# Extracted from the wind.json and tower.json receipts for the four regenerated fields.
# Use these comparisons only if both BTS and old/new tower files match that exact run.
CHECKED_WINDS = {'19.20214-1ETM': {'wind_receipt_sha256': 'a5ba1c627c8f7a2615e15d35aed218bf269385542057afc084a8bf457f038a85',
                   'tower_receipt_sha256': '99b1a053ae360418d6d978abf8708caa76abca6619376140f425d283d534d1f8',
                   'bts_sha256': 'c0f3c5c67eb2b3d13883f7e14af7f164c1e964ca14b6bc69ddec686001e11a3f',
                   'tower_sha256': 'c44316a7827a14b3cb747f667f872b344e1b862a28b823a0adeac276787be398',
                   'archive_tower_sha256': '74555de2b90c3fbb9f1fe0af445a44c00c312b0e61dbcc70d1736c26115e0a79',
                   'hub_abs_max_m_s': 0.0007796287536621094,
                   'endpoint_abs_max_N': 0.29211399260384496,
                   'endpoint_rel_max': 7.696216289818406e-05},
 '19.20214-NTM': {'wind_receipt_sha256': 'b34e88951c6cc2d223665e77e2b1df1eb78419a2dc9bf09061324bc8cf68c92d',
                  'tower_receipt_sha256': 'a088302deb3d047323a054bb0333b386df62b2a7156c3d72d9249bcef0077568',
                  'bts_sha256': '4f350cc5093f27706aa3bda1dc849c7f59eaeab4833dbfcbb11f757567c9b67a',
                  'tower_sha256': '00c0fdd48ece7152dc3a4d736bfd0a4008c33ed0cdd330523871ac0291102a2f',
                  'archive_tower_sha256': '6c6421d040cce6595e683cc032cee35f4bc3af4b405a7cdcf446f3eb84401439',
                  'hub_abs_max_m_s': 0.0006313323974609375,
                  'endpoint_abs_max_N': 0.22667755978181958,
                  'endpoint_rel_max': 7.270576977708504e-05},
 '9.343881-1ETM': {'wind_receipt_sha256': 'eafc4c4bdead33d1ac4217feb449755adc74e29760fab9af4d98f73c994940e0',
                   'tower_receipt_sha256': '05f5305581b4abcf67eef855144f0e28f7182c7134cc1db4b4cdfd195df623b0',
                   'bts_sha256': '8daf39fbb0c7aa225f32032b5b66a63969077638aee8e95cb2629af63e66d4dc',
                   'tower_sha256': 'e8ad191c430d3992932b85080e2cf833d7d769233f7fed6dfdd7c3e0ee4efa24',
                   'archive_tower_sha256': '6ab0df9e985982d85d1cf9e7bbbb0bb41f3fb8b62f86176faeaafd415ec9d7eb',
                   'hub_abs_max_m_s': 0.0004711151123046875,
                   'endpoint_abs_max_N': 0.108644828311526,
                   'endpoint_rel_max': 9.807343442033278e-05},
 '9.343881-NTM': {'wind_receipt_sha256': '3f72d8137451b451a88ced4854fb64bfb879ec5a57a70b813517ae44e3652f1b',
                  'tower_receipt_sha256': 'cc3b8dfa6aedc7a89ab5f5eaba1742cb3dfc1024d168da3e39c1a27b01b24e07',
                  'bts_sha256': '61cda188390e308fa446bdcefc125e17018ac48531b1b16159cfc70683451ef2',
                  'tower_sha256': '67ca4748101a489ea53e0f119b9a8cb2a4dcee9cb0da0fd771394ac0ad794835',
                  'archive_tower_sha256': 'd3f72b6c1489efe424025c379f4c4f561bd0d998f48ef68d25c8d849b18d8962',
                  'hub_abs_max_m_s': 0.00040435791015625,
                  'endpoint_abs_max_N': 0.06197158159011451,
                  'endpoint_rel_max': 7.040004061078621e-05}}


def examined_winds(rebuilt):
    if set(rebuilt)!=set(CHECKED_WINDS):
        return {}
    if any(rebuilt[case][field]!=rec[field] for case,rec in CHECKED_WINDS.items()
           for field in ('bts_sha256','tower_sha256','archive_tower_sha256')):
        return {}
    return CHECKED_WINDS


def require(ok, why):
    if not ok:
        raise ValueError(str(why))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pack(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')


def fingerprint(d):
    return sha(json.dumps(d, sort_keys=True, separators=(',', ':')).encode())


def exact(d, **fields):
    for k, expected in fields.items():
        require(d[k] == expected, (k, 'expected', expected, 'observed', d[k]))


def f(r, k):
    v = float(r[k])
    require(math.isfinite(v), ('non-finite', k))
    return v


def same(x, y, why):
    require(math.isclose(float(x), float(y), rel_tol=1e-11, abs_tol=1e-10), (why, x, y))


def idx(rows, key, expect, why):
    out = {}
    for x in rows:
        k = key(x)
        require(k not in out, ('duplicate', why, k))
        out[k] = x
    expected = set(expect)
    require(set(out) == expected, (why, 'missing', expected-set(out), 'unexpected', set(out)-expected))
    return out


def wind(r):
    return (f(r, 'speed_mps'), r['turbulence'])


def key(r):
    return (r['window'], *wind(r), r['eq'])


def audit(directory, rated_only):
    speeds = (11.4,) if rated_only else SPEEDS
    winds = list(product(speeds, TURB))
    n, files = len(winds), {}

    def read(name):
        b = (directory / name).read_bytes()
        files[name] = sha(b)
        if name.endswith('.json'):
            return json.loads(b)
        return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))

    v = read('verification.json')
    exact(v, model='BF8', wind_count=n, pairs=n*7, additional_pairs=n*7-14, modal_damping=.01,
          onset_s=30., dt_s=.005, common_s=[30,109.995], evaluation_windows_per_pair=2, archive_sha256=ARCHIVE)
    require(fingerprint(v['rom_sha256']) == ROM and fingerprint(v['seismic_inputs']) == SEISMIC,
            'ROM or seismic source and scaling differ from V08 baseline')
    freqs = v['frequencies_Hz']
    require(len(freqs)==30 and all(0 < a < b < 100 for a,b in zip(freqs, freqs[1:])), '30 modes')
    rb = read('readback.json')
    exact(rb, wind_count=n, pairs=n*7, pair_window_rows=n*14, saved_histories=n+14,
          peak_components_checked=n*70, scalar_peaks_checked=n*126, archived_same_window_rows=14,
          archived_values_checked=126, archived_peak_times_checked=42,
          archived_control_tendons_checked=14, archived_table_sha256=RATED_TABLE, solver_invoked=False)
    for rec, name, lim in [(v,'archived_23_max_rel_error',1e-7), (v,'archived_14_combined_max_rel_error',1e-7),
                           (v,'direct_max_rel_channel_error',1e-6), (rb,'max_abs_peak_error',1e-8),
                           (rb,'archived_max_rel_error',1e-7)]:
        require(0 <= f(rec,name) < lim, name)
    tr = read('wind_transfer.json')
    exact(tr, ambient_archive_sha256=ARCHIVE, basis_sha256=v['rom_sha256']['inputs/simple_modes.npz'],
          reference_point_m=[0.,160.,0.], points=12000, interval_s=.05, solver_invoked=False)
    sources = idx(v['wind_inputs'], wind, winds, 'wind_inputs')
    actions = idx(tr['actions'], lambda x:x['case'], (f'{s}-{t}' for s,t in winds), 'wind_transfer')
    names = {e+'.npy':[len_e,40] for e,len_e in EQ.items()}
    names.update({e+'_ground.npy':[len_e,2] for e,len_e in EQ.items()})
    names.update({f'W_{s}_{t}.npy':[119991,40] for s,t in winds})
    hist = v['signed_histories']
    require(set(hist)==set(names), 'signed-history manifest')
    for k, shape in names.items():
        exact(hist[k], shape=shape)
    for records, field in [(hist,'sha256'), (sources,'canonical_150x12000_f64_sha256'),
                           (actions,'outb_sha256'), (actions,'tower_sha256'), (sources,'source_sha256')]:
        digests = {x[field] for x in records.values()}
        require(len(digests)==len(records) and all(re.fullmatch(r'[a-f0-9]{64}',h) for h in digests), field)
    # The upstream transfer verifies the same BTS digest for the wind field, aerodynamic
    # calculation and reintegrated tower forces. The V08 rated loads have no such new fields.
    rebuilt = {}
    for s,t in winds:
        if s==11.4:
            continue
        case = f'{s}-{t}'
        fields = ('bts_sha256','archive_tower_sha256','tower_sha256','outb_sha256','npz_sha256')
        rebuilt[case] = {k:actions[case][k] for k in fields}
        require(all(re.fullmatch(r'[a-f0-9]{64}',h) for h in rebuilt[case].values()),
                ('rebuilt wind source digest',case))
    require(len({r['bts_sha256'] for r in rebuilt.values()})==len(rebuilt),'duplicate rebuilt wind')
    channels = read('rated_channel_checks.csv')
    require(len(channels)==300, 'rated wind channels')
    for s,t in winds:
        case = f'{s}-{t}'
        a = actions[case]
        src = sources[s,t]
        require(0 <= f(a,'moment_balance_max_Nm') < 1e-6, case)
        if s == 11.4:
            exact(src, source_sha256=a['deck_sha256'])
            rr = [r for r in channels if r['case']==case]
            require(len({r['name'] for r in rr})==len(rr)==150, case)
            for r in rr:
                require(f(r,'reference_peak_abs')>0 and 0<=f(r,'max_over_reference_peak')<1e-8, case)
                same(f(r,'max_abs_error')/f(r,'reference_peak_abs'),r['max_over_reference_peak'],case)
            same(max(f(r,'max_over_reference_peak') for r in rr), a['max_channel_error'], case)
        else:
            exact(a, npz='native-full-'+case+'.npz')
            exact(src, source=a['npz'], source_sha256=a['npz_sha256'])
    dc = idx(read('direct_checks.csv'), lambda r:(*wind(r),r['eq']), product(speeds,TURB,EQ), 'direct')
    discrepancies = [f(x,k) for x in dc.values() for k in
                     ('max_U_channel_error','max_A_channel_error','max_tendon_channel_error')]
    require(min(discrepancies)>=0 and max(discrepancies)<1e-6, 'simultaneous integration')
    same(max(discrepancies),v['direct_max_rel_channel_error'],'integration receipt')
    full = idx(read('wind_full.csv'), wind, winds, 'wind_full')
    expected_base = [('-',e) for e in EQ]+list(product(TURB, ('-',*EQ)))
    b = idx(read('baseline23.csv'), lambda r:(r['wind'],r['eq']), expected_base, 'baseline23')
    for (t,e), r in b.items():
        require(int(r['samples']) == EQ.get(e,119991), (t,e))
        for m in METRICS:
            err = abs(f(r,m)/f(r,'reference_'+m)-1)
            same(err, r['rel_error_'+m], (t,e,m))
            require(err<1e-7,(t,e,m))
    for (s,t),r in full.items():
        same(f(r,'full_duration_s'),599.95,'full duration')
        for m,ts in zip(METRICS,('U_time_s','A_time_s','tendon_time_s')):
            require(f(r,m)>0 and 0<=f(r,ts)<=599.95 and math.isclose(f(r,ts)*200,round(f(r,ts)*200)),(s,t,m))
            if s==11.4:
                same(f(r,m),b[t,'-'][m],(t,m))
    p = idx(read('pairs.csv'), key, product(WINDOWS,speeds,TURB,EQ), 'pairs')
    components = read('peak_components.csv')
    require(len(components)==n*70,'component count')
    parts = {}
    for r in components:
        parts.setdefault(key(r),[]).append(r)
    require(set(p)==set(parts),'peak component keys')
    for k,r in p.items():
        w,s,t,e = k
        length = EQ[e] if w=='event' else 16000
        require(int(r['samples'])==length and f(r,'start_s')==30
                and f(r,'end_s')==(5999+length)/200 and 1<=int(r['tendon_1based'])<=36,k)
        if w=='common' and e=='EQ04':
            counterpart = p['event',s,t,e]
            require(all(val==counterpart[field] for field,val in r.items() if field!='window'),('EQ04 windows differ',k))
        rc = parts[k]
        require(len(rc)==5,k)
        for m in METRICS:
            x, z, y = (f(r,label+m) for label in ('wind_', 'eq_', ''))
            tt = f(r,m+'_time_s')
            require(min(x,z,y)>0 and 30<=tt<=f(r,'end_s') and math.isclose(tt*200,round(tt*200)),k)
            same(f(r,m+'_change_pct'),100*(y/x-1),k)
            same(z,p[w,11.4,'NTM',e]['eq_'+m],k)
            require(x <= f(full[s,t],m)+1e-10, k)
            if w=='common':
                same(x,p[w,s,t,'EQ01']['wind_'+m],k)
                for label in ('wind_', 'eq_', ''):
                    require(f(r,label+m)<=f(p['event',s,t,e],label+m)+1e-10,k)
            else:
                same(z,b['-',e][m],k)
                if s==11.4:
                    same(y,b[t,e][m],k)
            axes = ['PT%02d'%int(r['tendon_1based'])] if m==METRICS[-1] else ['X','Z']
            vec = idx([a for a in rc if a['metric']==m],lambda a:a['axis_or_tendon'],axes,k)
            for a in vec.values():
                for col in ('samples','start_s','end_s'):
                    same(a[col],r[col],k)
                same(f(a,'time_s'),tt,k)
                same(f(a,'wind_at_peak')+f(a,'quake_at_peak'),a['sum_at_peak'],k)
            sums = [f(vec[axis],'sum_at_peak') for axis in axes]
            same(math.hypot(*sums) if len(sums)==2 else sums[0],y,(k,m))
    wg = idx(read('wind_groups.csv'),lambda r:(r['window'],*wind(r),r['metric']),
             product(WINDOWS,speeds,TURB,METRICS),'wind_groups')
    for (w,s,t,m),r in wg.items():
        group = [p[w,s,t,e] for e in EQ]
        winner = max(group,key=lambda a:f(a,m))
        ratios = [f(a,m+'_change_pct') for a in group]
        exact(r,records='7',controlling_eq=winner['eq'],count_above_wind=str(sum(x>0 for x in ratios)))
        for field,val in [('envelope',winner[m]),('time_s',winner[m+'_time_s']),
                          ('wind_same_window',winner['wind_'+m]),('eq_same_window',winner['eq_'+m]),
                          ('change_pct',winner[m+'_change_pct']),('minimum_change_pct',min(ratios)),
                          ('maximum_change_pct',max(ratios))]:
            same(f(r,field),val,(w,s,t,m,field))
    rg = idx(read('record_groups.csv'), lambda r:(r['window'],r['eq'],r['turbulence_group'],r['metric']),
             product(WINDOWS,EQ,(*TURB,'both'),METRICS),'record_groups')
    for (w,e,t,m),r in rg.items():
        group = [a for (ww,ss,tt,ee),a in p.items() if (ww,ee)==(w,e) and t in ('both',tt)]
        winner = max(group,key=lambda a:f(a,m))
        exact(r,wind_samples=str(len(group)),controlling_turbulence=winner['turbulence'])
        for k,l in [('controlling_speed_mps','speed_mps'),('envelope',m),('time_s',m+'_time_s')]:
            same(f(r,k),winner[l],(w,e,t,m,k))
    for w in WINDOWS:
        for m,e,peak in zip(METRICS, ('EQ05','EQ04','EQ05'), (1.91795765961,1.04483001441,50.314950831637)):
            top=max((p[w,11.4,t,q] for t,q in product(TURB,EQ)),key=lambda a:f(a,m))
            exact(top,eq=e,turbulence='1ETM')
            same(f(top,m),peak,('rated controls',w,m))
    wind_full = {f'{s}-{t}':{m:f(r,m) for m in METRICS} for (s,t),r in full.items()}
    return p, dict(input_sha256=files, rebuilt_wind_digests=rebuilt,
                   wind_archive_comparisons=examined_winds(rebuilt), wind_full=wind_full, simultaneous_max_rel_error=max(discrepancies),
                   readback_max_abs_error=rb['max_abs_peak_error'], arch23_max_rel_error=v['archived_23_max_rel_error'])



def shown(s):
    return f'{s:.3f}'


def num(x,m):
    return f'{x:.{PRECISION[m]}f}'


def controls(group, m):
    """Refuse to print one controlling case when values are numerically inseparable."""
    top, second = sorted(group, key=lambda a:f(a,m), reverse=True)[:2]
    require(not math.isclose(f(top,m),f(second,m), rel_tol=1e-9, abs_tol=1e-11),
            ('control too close to select one case, review manually',key(top),key(second),m))
    return top


def facts(p):
    require(set(p)==set(product(WINDOWS,SPEEDS,TURB,EQ)), 'only complete reports can be typeset')
    summary = {}
    for w in WINDOWS:
        by_metric = {}
        for m in METRICS:
            rows = [r for r in p.values() if r['window']==w]
            top = controls(rows,m)
            rated = controls([r for r in rows if wind(r)[0]==11.4],m)
            speed_counts = {str(s):0 for s in SPEEDS}
            per_record = []
            for t, e in product(TURB,EQ):
                winner = controls([p[w,s,t,e] for s in SPEEDS],m)
                speed_counts[str(wind(winner)[0])] += 1
                per_record.append(dict(eq=e,turbulence=t,controlling_speed_mps=wind(winner)[0],peak=f(winner,m)))
            pool = [controls([p[w,s,t,e] for s,t in product(SPEEDS,TURB)],m) for e in EQ]
            by_metric[m] = dict(off_rated_pooled_count=sum(wind(r)[0]!=11.4 for r in pool),speed_counts=speed_counts,off_rated_count=14-speed_counts['11.4'],
                speed_mps=wind(top)[0],turbulence=wind(top)[1],eq=top['eq'],time_s=f(top,m+'_time_s'),
                envelope=f(top,m),wind=f(top,'wind_'+m),quake=f(top,'eq_'+m),
                change_pct=f(top,m+'_change_pct'),rated_envelope=f(rated,m),
                above_rated_envelope_pct=100*(f(top,m)/f(rated,m)-1),
                paired_controls=per_record)
        summary[w] = by_metric
    rows = [['风速/(m·s⁻¹)','湍流','位移/m','绝对加速度/(m·s⁻²)','拉应力增量/MPa']]
    for s,t in product(SPEEDS, TURB):
        g = [p['common',s,t,e] for e in EQ]
        row = [shown(s),t]
        for m in METRICS:
            top = controls(g,m)
            row.append(num(f(top,m),m)+'（'+top['eq'][2:]+'）')
        rows.append(row)
    summary['table4_16'] = rows
    return summary


def by_id(m):
    c = [b for ch in m['chapters'] for b in ch['blocks']]
    d = {b['id']:b for b in c}
    require(len(c)==len(d),'duplicate manuscript block')
    return d


def amend(original, p, a, full, opts, comparisons):
    m = deepcopy(original)
    B = [ch['blocks'] for ch in m['chapters']]
    blocks = by_id(m)
    def replace(uid,old,new):
        v = blocks[uid]
        require(v['text'].count(old)==1,(uid,old))
        v['text'] = v['text'].replace(old,new)
    def setp(uid,value):
        require(blocks[uid]['kind']=='text',uid)
        blocks[uid]['text']=value
    def obj(uid,text='',kind='text',**kw):
        return dict(id='pairwind-'+uid,kind=kind,text=text,style='Heading 3' if kind=='h3' else 'Normal',has_math=False,has_media=False,**kw)
    def before(uid,*items):
        j=B[4].index(blocks[uid])
        B[4][j:j]=items
    cm, ev = a['common'], a['event']
    counts = [cm[k]['off_rated_count'] for k in METRICS]
    control_counts = '、'.join(str(i) for i in counts)
    pooled_counts = '、'.join(str(cm[k]['off_rated_pooled_count']) for k in METRICS)
    above = '、'.join(f"{cm[k]['above_rated_envelope_pct']:.2f}%" for k in METRICS)
    peaks = '、'.join(num(cm[k]['envelope'],k)+' '+u for k,u in zip(METRICS,UNITS))
    require(counts==[0,12,0] and pooled_counts=='0、7、0' and cm['A_ms2']['eq']=='EQ01' and ev['A_ms2']['eq']=='EQ07','interpretation only for this data')
    require(all(float(cm[k]['speed_mps'])==s for k,s in zip(METRICS,(11.4,19.20214,11.4))),'check governers')
    pair_sentence=('固定湍流类型与地震记录，比较起震后前80 s的响应。14组对照的位移和筋束拉应力增量均在额定风速下最大，'
                   '其中12组的绝对加速度在19.202 m/s下最大。')
    m['online_revision'].update(version=opts.version, date=opts.date, base_commit=opts.base_commit,
        base_sha256=BASE_SHA, scope='在BF8降阶模型中比较三档风速、两种湍流和七组地震记录的42项组合，核对同窗响应峰值与各指标的控制工况。')
    pub=m['publication_state']
    pub.update(label_zh=pub['label_zh'].replace('V31-R52-08',opts.version),
               evidence=opts.evidence or pub['evidence'].replace('/v08','/v'+opts.version.rsplit('-',1)[1]))
    replace('b0139','采用30阶降阶模型筛选工况，再用整塔模态动力分析比较代表工况。',
            '采用30阶降阶模型比较三档风速、两类湍流与七组地震动的42项组合。各风况取一条风时程。'+pair_sentence+
            '另以代表工况开展整塔模态动力分析，考察沿高响应及法兰受力。')
    setp('b0142','\n'.join([
        'This study examines whether global response measures capture demand at the steel–concrete transition of a 158 m hybrid tower supporting a 10 MW wind turbine.',
        'The tower comprises 112 m of prestressed concrete and 46 m of steel. The fundamental frequencies of the replicated and low-prestress detailed models exceed the published value by 0.79% and 13.18%. The first two modes involve tower bending (0.1540 and 0.1546 Hz) and the next two mainly blade motion (0.5269 and 0.5723 Hz).',
        'A 30-mode model combines six wind histories at three speeds and two turbulence levels with seven bidirectional ground motions. All 42 cases retain the wind history before shaking. Over the first 80 s of shaking, rated wind governs displacement and tendon stress increment in all 14 matched comparisons. Acceleration peaks at 19.202 m/s in 12 of them.',
        'For a 120 mm inner ring under rated normal turbulence, adding EQ04 reduces peak displacement and base moment by 1.25% and 2.29%, but raises absolute acceleration and base shear by 16.93% and 10.95%. At 57 s, concrete bending moments fall by 9.90% at 0.455 m and rise by 5.39% at 109.55 m relative to wind alone.',
        'With gravity and prestress included, increasing ring thickness from 100 to 120 mm shifts the critical point towards the anchors. Peak equivalent flange stresses in saved frames fall by 6.85%, 7.72% and 6.74% under wind, earthquake and combined loading. Under combined loading, the stress ratio based on thickness-dependent yield strength drops by only 0.417%, while outer rim stress rises by 5.67%. Linear perturbations cannot establish cumulative plasticity or joint failure.'
    ]))
    replace('v7-0352-32','另以统一随机种子生成六组含塔身补充测点的完整风场。',
            '另按表3-6设置六种含塔身补充测点的风况，每种风况的随机种子均取20261124。')
    replace('r55-rna-001','两组700 s计算','额定风速下的两组700 s计算')
    replace('wind-r14-008','由图3-20可见，三组参考风速中',
            '图3-20采用原风场的塔身风阻结果。在三档参考风速中，')
    contrast = ''
    if comparisons:
        hub_delta = max(row['hub_abs_max_m_s'] for row in comparisons.values())
        force_delta = max(row['endpoint_abs_max_N'] for row in comparisons.values())
        relative = max(row['endpoint_rel_max'] for row in comparisons.values())
        contrast = ('\n按原描述字段复核后，四份重建文件的校验值仍与原记录不同。'
                    f'与原记录逐点对照，轮毂三个风速分量的最大绝对差为{hub_delta:.6f} m/s，'
                    f'576条塔身端点力时程的最大绝对差为{force_delta:.3f} N。'
                    f'端点力逐通道最大绝对差与原通道绝对峰值之比最高为{100*relative:.5f}%。'
                    '这些差值不能用作风轮气动力或结构响应的误差界限。')
    setp('wind-r14-010',
         'BF8降阶分析沿用11.4 m/s下两组原始风荷载。'
         '9.344和19.202 m/s下的四组全场风速文件（BTS）采用归档输入、原随机种子和同版本TurbSim重新生成。\n'
         '按式（3-40）重新积分各重建样本的塔身风阻，将36段风阻按合力和一阶矩等效分配至各段两端，'
         '两个水平方向共得到144条荷载时程。风轮气动合力与力矩的六个分量由OpenFAST v3.5.3计算。'
         '逐工况核对SHA-256校验值，确保塔身与风轮计算使用同一份BTS文件，共取100.00～699.95 s的12 000个采样点。'
         +contrast)
    replace('v30-wind36-original-channel-audit','结构动力分析另由表3-6的完整风场提取额定风速下的NTM和1ETM记录，两条记录采用相同种子。',
            '第4章BF8分析使用第3.4.3节所述六组风荷载，各风速下的NTM和1ETM各取一条时程。')
    replace('r55-rna-004','两组时程关于','额定风速两组时程关于')
    replace('r55-rna-008','图3-25给出两工况','图3-25给出额定风速下两工况')
    replace('r55-rna-007','现有两组风荷载输入保留RNA结构质量和转动惯量','BF8模型保留RNA结构质量和转动惯量')
    replace('r52-06-load-weights','故组合分析选取后者考察较高结构需求，不以该结果代表长期平均风险。',
            '故以额定风速为基准，再比较额定以下及以上的运行样本。第3.6.5节的六种风况用于比较结构响应，不按选取次数估计风速概率或长期风险。')
    setp('ml18-combination-method',
         '额定风速下塔底合弯矩峰值的组均值较大，但单次最大值出现在额定以下。为检验仅取额定风速能否覆盖组合响应，'
         '将第3.4.3节所述六组风荷载分别与七组双水平地震动配对。'
         '额定风速下沿用14项基准组合，9.344和19.202 m/s下采用重建风场，新增28项组合。'
         '各风况按式（3-43）换算参考点力矩，组合时保留起震前的风振状态，不按出现概率折减荷载幅值。'
         '22 m/s单风和脱网顺桨另作运行状态对照[32]。各项比较的输入和模型见表3-33。')
    table=blocks['ml18-load-table']['rows']
    require(table[1][0]=='BF8基准' and table[2][0]=='BF8敏感性','table 3-33')
    table[2][1]='11.4 m/s，保留风前史'
    table.insert(2,['BF8风速对照','9.344、11.400、19.202 m/s，各取NTM和1ETM',
                    '同七组基准记录','比较42项组合，含额定14项'])
    replace('native18-1','高风速工况选取22 m/s正常湍流运行状态','原构造整塔单风对照选取22 m/s正常湍流运行状态')
    replace('v8r5-summary-1','本文选额定风速开展主要组合分析，高风速另作对照。',
            '据此在三档参考风速下比较风与地震的组合效应，另用22 m/s单风考察原构造整塔响应。')
    replace('v8r5-summary-1','概率权重描述情景频度，时程幅值由风况和目标谱确定。',
            '情景频度由风速分布与地震超越概率估算，时程幅值由风况和目标谱确定。')
    replace('v33-ch4-intro-body','比较两条风时程、七组地震动及其十四项组合',
            '比较六条风时程、七组地震动及其42项组合')
    replace('v32-wind-cases','各一条。','各一条。风速对照另取9.344和19.202 m/s下两类湍流各一条。')
    replace('deg26-6','23项基准响应。','23项基准响应，含两项额定风速单风、七项纯震及14项额定风速组合。')
    setp('s2-wind-mech','表4-1的两项单风均取额定风速。第4.5.2节在同一BF8模型内比较三档风速与地震动的组合作用。'
         '第4.6.6节以原构造整塔比较11.4和22 m/s两项单风，荷载传递方法见第3.6.5节。')
    replace('v32-wind-stress','NTM和1ETM下47.5433','额定风速NTM和1ETM下47.5433')
    replace('v32-turbulence-effect','在同一BF8配置下，与NTM相比','在额定风速下，与NTM相比')
    def single(t,metric):
        return '、'.join(num(full[f'{s}-{t}'][metric],metric) for s in SPEEDS)
    before('v32-turbulence-effect', obj('wind-full',
           '在BF8模型中，按9.344、11.400和19.202 m/s的顺序比较0～599.950 s的单风响应。'
           +''.join(f'{t}下塔顶水平位移峰值依次为{single(t,METRICS[0])} m，绝对加速度峰值依次为{single(t,METRICS[1])} m/s²。'
                    for t in TURB)
           +'各风况只取一条风时程。全时段单风峰值用于风况间比较，地震引起的变化另以相同震时段的单风响应为基准。'))
    replace('v31-ch4-combined','十四项组合工况中，','额定风速下14项基准组合的峰值按各地震记录全长统计。')
    replace('v26-ch4-matched-window-proof','两种风输入下','额定风速两种风输入下')
    replace('deg26-13','14个组合工况由两条风时程','上述14个额定风速组合工况由两条风时程')
    replace('ed10-margin','在14个组合输入中','在14个额定风速组合输入中')
    replace('results-ranks','表4-3给出14项组合输入中','表4-3给出14项额定风速组合输入中')
    replace('v11-history-note','均采用极端湍流风时程','均采用额定风速下的极端湍流风时程')
    replace('v335-dyn-method','选取正常湍流风（NTM）','另在整塔有限元模型中选取额定风速下正常湍流风（NTM）')
    replace('v17-choice','及14个组合工况','及14个额定风速组合工况')
    replace('v18-prior','每个时刻均比较两条风时程','每个时刻均比较额定风速下两条风时程')
    replace('v25-ch4-summary','14项组合中','额定风速的14项基准组合中')
    replace('v31-con-fat-result','在14项基准组合中','在14项额定风速基准组合中')
    replace('v31-con-fat-result','与EQ04组合控制绝对加速度。','与EQ04组合控制绝对加速度。'
            f'按共同震时段比较三档风速的42项组合，位移、绝对加速度和筋束拉应力增量的包络分别为{peaks}，位移和筋束拉应力增量的包络未变，绝对加速度包络提高6.60%。'
            '每种风况仅有一个随机实现，控制工况的排序限于所选样本。')
    # Keep the V08 table and figure identifiers unchanged. The original chapter has 15 tables.
    acc = METRICS[1]
    example = [p['common',s,'1ETM','EQ04'] for s in SPEEDS]
    values = '、'.join(num(f(r,acc),acc) for r in example)
    winds = '、'.join(num(f(r,'wind_'+acc),acc) for r in example)
    principles = ('为区分风速变化与记录持时差异，42项组合均取风时程30.000～109.995 s的16 000个采样点，'
                  '即最短记录EQ04的全部震时段。保持BF8模型、1%模态阻尼比及30 s起震时刻不变，'
                  '在同一时刻按分量叠加风与震引起的有符号响应，地面加速度仅计入一次。'
                  '塔顶位移与绝对加速度按两个水平分量的合量取峰值，筋束应力增量按同一束、同一时刻叠加后在36束中取最大拉应力增量。'
                  '另在同一降阶方程中同步加载并积分。两种算法各通道的最大绝对差均小于对应组合响应绝对峰值的百万分之一。')
    alt = sum(any(cm[k][field]!=ev[k][field] for field in ('speed_mps','turbulence','eq')) for k in METRICS)
    extended = sum(f(p['event',s,t,e],k)>f(p['common',s,t,e],k)+1e-10
                   for s,t,e,k in product(SPEEDS,TURB,EQ,METRICS))
    check = (f'按各地震记录的完整持时重新取峰值，42项组合的126个指标值中有{extended}个高于共同震时段内的结果。'
             + (f"绝对加速度的控制记录由EQ01转为EQ07，包络增至{ev['A_ms2']['envelope']:.4f} m/s²，控制风况不变。" if alt else '三项指标各自的控制组合均未改变。')
             +'两种统计共用42项组合。')
    before('v335-dyn-method',obj('method',principles),
           obj('example',f'以额定风速下控制绝对加速度的1ETM与EQ04组合为例。按9.344、11.400和19.202 m/s的顺序，'
                         f'同窗单风的绝对加速度峰值分别为{winds} m/s²，加入同一地震记录后分别为{values} m/s²。'
                         '表4-16按风况分别汇总七组地震记录的控制峰值。'+pair_sentence),
           obj('duration','若对每条地震动同时比较六种风况，七条记录的最大绝对加速度均出现在19.202 m/s下。'
               +check+'不同组合共用风或地震记录，上述次数仅反映所选样本的排序，不用于估计超越概率。'))
    for t,e in product(TURB,EQ):
        win=max(SPEEDS,key=lambda speed:f(p['common',speed,t,e],'A_ms2'))
        require(win==(11.4 if t=='NTM' and e in ('EQ04','EQ05') else 19.20214),'paired acceleration ordering')
    extra=a['interpretation']
    figcap='图4-17　相对额定风速组合的同窗峰值变化率'
    B[5].insert(B[5].index(blocks['adv31-ch5-21a']),obj('link-local',extra['boundary']))
    before('v25-ch4-summary-title',
           obj('title','4.6.8 不同风速下的控制工况及其对地震输入的敏感性','h3'),
           obj('intro','表4-16汇总第4.5.2节的BF8组合结果，各风况按指标分别取七组地震动中的最大值。'),
           obj('caption','表4-16　不同风速与湍流条件下风震组合的同窗响应峰值及控制记录','caption'),
           obj('main','','table',rows=a['table4_16']),
           obj('note','括号内为控制记录编号，01～07对应EQ01～EQ07。位移与加速度取塔顶水平合量，拉应力增量取36束中的最大值。'))
    before('v25-ch4-summary-title',
           obj('plot',figcap,'figure',figure_asset='./thesis-figures/V31-R52-09/paired.png',
               figure_caption_match=figcap,evidence_scope=dict(kind='BF8 matched common window, 42 signed pairs',source='results/pairs.csv, fig/points.csv')),
           obj('pair-change',extra['paired']),obj('separation',extra['separation']),obj('operation',extra['operating']),obj('sensitivity',extra['strength']))
    replace('v25-ch4-summary','绝对加速度包络将低估9.19%。',
            '绝对加速度包络将低估9.19%。扩展至三档风速后，按表4-16的共同震时段取峰值。'
            +'位移、绝对加速度和筋束拉应力增量的控制工况依次为'
            +'、'.join(f"{shown(cm[k]['speed_mps'])} m/s下的{cm[k]['turbulence']}与{cm[k]['eq']}" for k in METRICS)+'。')
    for lang,needle in [('b0139','其中12组的绝对加速度在19.202 m/s下最大'),
                        ('b0142','at 19.202 m/s in 12 of them.')]:
        require(needle in blocks[lang]['text'] and '42' in blocks[lang]['text'],('abstract check',lang))
    entry=deepcopy(blocks['toc-reset-079'])
    entry.update(id='toc-pairwind-468',text='　　'+next(b['text'] for b in B[4] if b['id']=='pairwind-title'))
    B[0].insert(B[0].index(blocks['toc-reset-080']),entry)
    require([b['text'].strip() for b in B[0][11:]]==[b['text'].strip() for c in B[1:] for b in c if b['kind'] in ('h1','h2','h3')],'online TOC order')
    old, new = by_id(original), by_id(m)
    require(set(old)<=set(new) and [k for k in new if k in old]==list(old),'existing block order changed')
    require(all(new[k]==v for k,v in old.items() if v.get('kind') in ('h1','h2','h3','caption') or
                v.get('has_math') or v.get('has_media') or (v.get('kind')=='table' and k!='ml18-load-table')),
            'V08 heading, caption, formula, figure or table changed')
    caps = [re.match(r'表4-(\d+)',b['text']) for b in B[4] if b['kind']=='caption']
    require([int(match[1]) for match in caps if match]==list(range(1,17)), 'chapter 4 table order')
    changes = [dict(id=k,old=old.get(k),new=v) for k,v in new.items() if v!=old.get(k)]
    return m, changes



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_base = HERE.parent/'2026-12-19-advisor-scope/v08'/PAPER
    if (HERE.parent/'v08'/PAPER).is_file():
        default_base = HERE.parent/'v08'/PAPER
    parser.add_argument('--base',type=Path,default=default_base,help='frozen V31-R52-08 JSON')
    parser.add_argument('--results',type=Path,required=True,help='report from transfer, bf8_pair and verify_pair')
    parser.add_argument('--out',type=Path,help='fresh output directory')
    parser.add_argument('--version',default='V31-R52-09')
    parser.add_argument('--base-commit',default='ccb72348544e2dd3bb34187df6e80ae150199cda')
    parser.add_argument('--date',default=date.today().isoformat())
    parser.add_argument('--evidence',help='repository-relative path of the archived manuscript')
    parser.add_argument('--audit-rated',action='store_true',help='verify only the historical 14 pairs, write nothing')
    opts = parser.parse_args()
    if opts.audit_rated == (opts.out is not None):
        parser.error('choose either --audit-rated (read only) or --out (full 42 pairs)')
    require(re.fullmatch(r'V31-R52-\d{2,}',opts.version) and int(opts.version.split('-')[-1])>8,'version')
    require(re.fullmatch(r'[0-9a-f]{40}',opts.base_commit),'base_commit')
    require(date.fromisoformat(opts.date)>=date(2026,12,19),'revision date')
    source = opts.base.read_bytes()
    require(sha(source)==BASE_SHA,'expected exact V31-R52-08 manuscript')
    original = json.loads(source)
    exact(original['online_revision'],version='V31-R52-08')
    p, review = audit(opts.results, opts.audit_rated)
    if opts.audit_rated:
        print(f"Rated-only audit OK: 14 pairs, 28 window rows, {len(review['input_sha256'])} reports. No manuscript created.")
        return
    out = opts.out.resolve()
    require(out.drive.upper()=='D:' if out.drive else True, 'Windows output must be on D:')
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())), 'output must be a fresh directory')
    raw = facts(p)
    from interpret import interpret
    raw['interpretation']=interpret(opts.results.parent,p,opts)
    manuscript, changes = amend(original,p,raw,review['wind_full'],opts,review['wind_archive_comparisons'])
    artifacts = {PAPER:pack(manuscript), 'changes.json':pack(changes)}
    review.update(version=opts.version, base_sha256=BASE_SHA, base_commit=opts.base_commit,
        generator_sha256=sha(Path(__file__).read_bytes()), output_sha256={k:sha(b) for k,b in artifacts.items()},
        changed_or_added_blocks=len(changes), paired_combinations=42, inherited_rated=14, additional_pairs=28,
        evaluation_windows_per_pair=2, common_s=[30,109.995],event_window_definition='30 s through last sample of each record',
        grouping='one fixed turbulence and one fixed earthquake, compare three speeds (14 groups)',
        limits='Single realization per speed and turbulence type. Same linear BF8 equations for both integration paths.',
        wind_origin='Rated loads retained. Four non-rated fields regenerated with original inputs and seed. Each uses the same BTS for tower and rotor forces.',
        wind_comparison_note=('All four BTS hashes differ from the archive even with the original description. Hub and endpoint comparisons match the linked receipts.'
                              if review['wind_archive_comparisons'] else 'No archived difference values used for this set of BTS and tower-force files.'),
        **raw)
    artifacts['pair_review.json'] = pack(review)
    for filename,digest in review['input_sha256'].items():
        require(sha((opts.results/filename).read_bytes())==digest, ('updated during verification',filename))
    out.mkdir(parents=True,exist_ok=True)
    for filename,data in artifacts.items():
        with (out/filename).open('xb') as f_out:
            f_out.write(data)
        require((out/filename).read_bytes()==data,filename)
    print('Written:',out)
    print('Changed or added blocks:',len(changes))
    print('SHA-256:',review['output_sha256'][PAPER])
    for metric in METRICS:
        rec = raw['common'][metric]
        print(metric,rec['speed_mps'],rec['turbulence'],rec['eq'],rec['envelope'],
              'off-rated speed controls',rec['off_rated_count'],'of 14')


if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,OSError) as ex:
        raise SystemExit('STOP: '+str(ex))

