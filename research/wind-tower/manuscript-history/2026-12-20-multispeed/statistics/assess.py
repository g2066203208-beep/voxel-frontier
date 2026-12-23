"""Audit exactly 6 BF8 winds x 7 earthquakes. No simulation. Python 3.10+."""
import argparse
import csv
import hashlib
import io
import itertools as it
import json
import math
from pathlib import Path
from statistics import median

SPEEDS = (9.343881, 11.4, 19.20214)
TURB = ('NTM', '1ETM')
WINDS = tuple(it.product(SPEEDS, TURB))
N = dict(zip(('EQ%02d' % i for i in range(1, 8)), (40000, 20600, 37864, 16000, 17000, 36000, 49800)))
WINDOWS = ('event', 'common')
U, A, S = METRICS = ('U_m', 'A_ms2', 'tendon_delta_MPa')
META = 'window speed_mps turbulence eq samples start_s end_s'.split()
PAIR = META + ['tendon_1based'] + [v for m in METRICS
        for v in ('wind_'+m, 'eq_'+m, m, m+'_time_s', m+'_change_pct')]
PART = META + 'metric axis_or_tendon time_s wind_at_peak quake_at_peak sum_at_peak'.split()
TEXT = {'window', 'turbulence', 'eq', 'metric', 'axis_or_tendon'}
RTOL, ATOL = 1e-9, 1e-11


def require(test, what):
    if not test:
        raise ValueError(str(what))


def equal(x, y):
    return math.isclose(x, y, rel_tol=RTOL, abs_tol=ATOL)


def sign(x, y):
    return 0 if equal(x, y) else 1 if x > y else -1


def as_name(w):
    return str(w[0]) + '_' + w[1]


def tick(t):
    return round(t * 200)


def read(raw, fields):
    parser = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
    require(parser.fieldnames and sorted(parser.fieldnames) == sorted(fields), 'unexpected CSV header')
    for i, row in enumerate(parser, 2):
        require(None not in row and all(row.values()), ('empty or extra cell', i))
        for k, v in row.items():
            if k not in TEXT:
                row[k] = float(v)
                require(math.isfinite(row[k]), ('nonfinite', i, k))
        win, w, e = row['window'], (row['speed_mps'], row['turbulence']), row['eq']
        key = win, w, e
        require(win in WINDOWS and w in WINDS and e in N, ('unknown condition', i, key))
        size = N[e] if win == 'event' else min(N.values())
        require(row['samples'] == size and row['start_s'] == 30.0 and
                row['end_s'] == (6000+size-1)/200, ('wrong interval', key))
        yield key, row


def load_rows(pair_bytes, part_bytes):
    cases, parts = {}, {}
    for key, r in read(pair_bytes, PAIR):
        require(key not in cases, ('duplicate', key))
        require(r['tendon_1based'] in range(1, 37), ('tendon', key))
        for m in METRICS:
            t = r[m+'_time_s']
            require(30 <= t <= r['end_s'] and abs(t-tick(t)/200) < 1e-9, ('peak time', key, m))
            w, e, c = r['wind_'+m], r['eq_'+m], r[m]
            require(min(w,e,c) > 0, ('nonpositive peak', key, m))
            require(equal(100*(c/w-1), r[m+'_change_pct']), ('wrong change', key, m))
            require(sign(c,w+e) <= 0 and (m == S or sign(c,abs(w-e)) >= 0),
                    ('inconsistent peak bounds', key, m))
        cases[key] = r
    for key, r in read(part_bytes, PART):
        k = key, r['metric'], r['axis_or_tendon']
        require(key in cases and k not in parts, ('orphan/duplicate component', k))
        parts[k] = r
    return cases, parts


def verify(cases, parts):
    expected = set(it.product(WINDOWS, WINDS, N))
    missing = sorted(expected - cases.keys())
    require(set(cases) == expected, f'need 42 distinct pairs in both windows, got {len(cases)}/84 rows. '
            f'First missing keys: {missing[:4]}')
    require(len(parts) == 420, f'need 420 signed components, got {len(parts)}')
    return verify_values(cases, parts)


def verify_values(cases, parts):
    # Check identity of values for the same input, channel and time in any pair.
    seen, rows = {}, {}
    def invariant(k, x):
        require(equal(x, seen.setdefault(k, x)), ('inconsistent repeated observation', k))

    for key, r in cases.items():
        win, wind, eq = key
        for m in METRICS:
            w, e, c, t = r['wind_'+m], r['eq_'+m], r[m], r[m+'_time_s']
            invariant(('wind_peak', wind, r['samples'], m), w)
            invariant(('eq_peak', eq, r['samples'], m), e)
            axes = ['PT%02d' % r['tendon_1based']] if m == S else ['X','Z']
            x, y, z = [], [], []
            for axis in axes:
                k = key, m, axis
                require(k in parts, ('missing signed component', k))
                q = parts[k]
                require(abs(q['time_s']-t) < 1e-9, ('component time', k))
                a, b, h = q['wind_at_peak'], q['quake_at_peak'], q['sum_at_peak']
                invariant(('wind', wind, tick(t), m, axis), a)
                invariant(('quake', eq, tick(t), m, axis), b)
                require(equal(a+b,h), ('component sum', k))
                x.append(a)
                y.append(b)
                z.append(h)
            if m == S:
                # Signed same-strand contributions, not magnitudes.
                wx, ey, cz = x[0], y[0], z[0]
                cosine = ''
            else:
                wx, ey, cz = map(lambda v:math.hypot(*v), (x,y,z))
                cosine = '' if min(wx,ey) <= ATOL else max(-1.,min(1.,sum(a*b for a,b in zip(x,y))/(wx*ey)))
            require(equal(cz,c) and sign(wx,w) <= 0 and sign(ey,e) <= 0, ('component bounds', key, m))
            short, long = (cases[(s,wind,eq)] for s in ('common','event'))
            for col in (m, 'wind_'+m, 'eq_'+m):
                require(sign(short[col],long[col]) <= 0, ('window nesting', key, col))
            if long[m+'_time_s'] <= short['end_s']:
                require(equal(short[m], long[m]) and short[m+'_time_s']==long[m+'_time_s'] and
                        (m!=S or short['tendon_1based']==long['tendon_1based']), ('shared peak', key, m))
            if eq=='EQ04':
                require(all(equal(short[k],long[k]) for k in PAIR if k not in TEXT), 'EQ04 windows differ')
            rows[win,wind,eq,m] = dict(window=win, speed_mps=wind[0], turbulence=wind[1], eq=eq,
                metric=m, samples=int(r['samples']), start_s=30, end_s=r['end_s'], wind=w, quake=e,
                combined=c, increment=c-w, change_pct=100*(c/w-1), sign=sign(c,w),
                same_printed_peak=round(c,3 if m==S else 4)==round(w,3 if m==S else 4),
                peak_time_s=t, phase_s=(tick(t)-6000)/200, wind_at_peak=wx, quake_at_peak=ey,
                cosine=cosine, tendon=int(r['tendon_1based']) if m==S else '')
    return rows


def summary(meta, values, signs):
    lo,hi = min(values.values()),max(values.values())
    return dict(**meta, n=len(values), minimum=lo, median=median(values.values()), maximum=hi,
                eq_at_min='|'.join(k for k,v in values.items() if equal(v,lo)),
                eq_at_max='|'.join(k for k,v in values.items() if equal(v,hi)),
                negative=signs.count(-1), tied=signs.count(0), positive=signs.count(1))


def comparisons(rows, winds):
    details, stats = [], []
    for win, m in it.product(WINDOWS, METRICS):
        for w in winds:
            g = {e:rows[win,w,e,m] for e in N}
            for col in ('wind','quake','combined','increment','change_pct'):
                stats.append(summary(dict(window=win,metric=m,contrast='combined_minus_wind' if col in ('increment','change_pct') else 'level',
                    wind_a=as_name(w),wind_b=as_name(w),quantity=col),
                    {e:r[col] for e,r in g.items()},[r['sign'] if col in ('increment','change_pct') else sign(r[col],0.) for r in g.values()]))
        for a,b in it.combinations(winds,2):
            if a[0]!=b[0] and a[1]!=b[1]:
                continue
            meta = dict(window=win, metric=m, contrast='turbulence' if a[0]==b[0] else 'speed',
                        wind_a=as_name(a), wind_b=as_name(b))
            g = {}
            for eq in N:
                p,q = rows[win,a,eq,m],rows[win,b,eq,m]
                dc = q['combined']-p['combined']
                dw = q['wind']-p['wind']
                di = q['increment']-p['increment']
                require(equal(dc-dw,di), ('difference identity',win,a,b,eq,m))
                g[eq] = dict(**meta, eq=eq,
                    W_a=p['wind'],W_b=q['wind'],C_a=p['combined'],C_b=q['combined'],
                    wind_diff=dw,combined_diff=dc,combined_diff_pct=100*dc/p['combined'],
                    increment_a=p['increment'],increment_b=q['increment'],increment_diff=di,
                    gain_pct_a=p['change_pct'],gain_pct_b=q['change_pct'],
                    gain_diff_pp=q['change_pct']-p['change_pct'],
                    combined_sign=sign(q['combined'],p['combined']),
                    time_a_s=p['peak_time_s'],time_b_s=q['peak_time_s'],
                    time_diff_s=(tick(q['peak_time_s'])-tick(p['peak_time_s']))/200)
            details.extend(g.values())
            for col,source in [('wind_diff','wind'),('combined_diff','combined'),
                    ('combined_diff_pct','combined'),('increment_diff','increment'),
                    ('gain_diff_pp','change_pct'),('time_diff_s','peak_time_s')]:
                stats.append(summary(dict(**meta,quantity=col),{e:r[col] for e,r in g.items()},
                    [sign(rows[win,b,e,m][source],rows[win,a,e,m][source]) for e in N]))
    return details, stats


def wind_groups(winds):
    yield 'all',winds
    for flow in TURB:
        ws = [w for w in winds if w[1]==flow]
        if len(ws)>1:
            yield flow,ws
    for speed in SPEEDS:
        ws = [w for w in winds if w[0]==speed]
        if len(ws)>1:
            yield str(speed),ws


def maxima(g):
    top = max(g.values())
    return top,[k for k,v in g.items() if equal(v,top)]


def deletion(rows,winds):
    # Delete a whole event from every wind condition together, not one cell.
    details,stats = [],[]
    for name,ws in wind_groups(winds):
        for win,m,(agg,col) in it.product(WINDOWS,METRICS,
                it.product(('max','median'), ('combined','increment','change_pct'))):
            meta = dict(window=win,group=name,metric=m,score=agg+'_'+col)
            flips,disjoint,base = [],[],[]
            for drop in ['',*N]:
                g = {w:{e:rows[win,w,e,m][col] for e in N if e!=drop} for w in ws}
                scores = {w:(max if agg=='max' else median)(v.values()) for w,v in g.items()}
                top,ctrl = maxima(scores)
                if not drop:
                    base,orig = ctrl,top
                if set(ctrl)!=set(base):
                    flips.append(drop)
                if not set(ctrl).intersection(base):
                    disjoint.append(drop)
                winning = [(w,e) for w in ctrl for e,v in g[w].items() if equal(v,top)] if agg=='max' else []
                details.append(dict(**meta,omit=drop or 'none',n_records=7-int(bool(drop)),value=top,
                    winds='|'.join(map(as_name,ctrl)),winners='|'.join(as_name(w)+':'+e for w,e in winning),
                    changed_set=drop in flips,no_original_winner=drop in disjoint,
                    **{as_name(w):scores.get(w,'') for w in winds}))
            stats.append(dict(**meta,full_value=orig,full_winds='|'.join(map(as_name,base)),
                    unchanged_of_7=7-len(flips),changed_on_drop='|'.join(flips),
                    disjoint_of_7=len(disjoint),no_original_winner_on_drop='|'.join(disjoint)))
    return details,stats


def timing(rows,winds):
    per_pair,controls = [],[]
    for win in WINDOWS:
        for w,e in it.product(winds,N):
            u,a = rows[win,w,e,U],rows[win,w,e,A]
            gap = (tick(a['peak_time_s'])-tick(u['peak_time_s']))/200
            per_pair.append(dict(window=win,wind=as_name(w),eq=e,U_m=u['combined'],A_ms2=a['combined'],
                t_U_s=u['peak_time_s'],t_A_s=a['peak_time_s'],A_minus_U_s=gap,
                absolute_gap_s=abs(gap),same_sample=gap==0))
        for name,ws in [*wind_groups(winds),*((as_name(w),[w]) for w in winds)]:
            def champ(m):
                return maxima({(w,e):rows[win,w,e,m]['combined'] for w,e in it.product(ws,N)})
            umax,us=champ(U)
            amax,ac=champ(A)
            # Keep every co-control. A within-case time difference only.
            for u,a in it.product(us,ac):
                def peak(k,m):
                    return rows[win,k[0],k[1],m]
                def gap(k):
                    return (tick(peak(k,A)['peak_time_s'])-tick(peak(k,U)['peak_time_s']))/200
                controls.append(dict(window=win,group=name,
                    U_wind=as_name(u[0]),U_eq=u[1],U_m=peak(u,U)['combined'],t_U_s=peak(u,U)['peak_time_s'],
                    A_wind=as_name(a[0]),A_eq=a[1],A_ms2=peak(a,A)['combined'],t_A_s=peak(a,A)['peak_time_s'],
                    n_U_controls=len(us),n_A_controls=len(ac),same_eq=u[1]==a[1],same_pair=u==a,
                    A_minus_U_s_in_U_pair=gap(u),A_minus_U_s_in_A_pair=gap(a),
                    A_peak_in_U_pair=peak(u,A)['combined'],U_peak_in_A_pair=peak(a,U)['combined'],
                    A_missed_pct_if_U_only=100*(1-peak(u,A)['combined']/amax),
                    U_missed_pct_if_A_only=100*(1-peak(a,U)['combined']/umax)))
    return per_pair,controls


def record_controls(rows, winds):
    out = []
    for name,ws in wind_groups(winds):
        for win,m,e,col in it.product(WINDOWS,METRICS,N,('combined','increment','change_pct')):
            g = {w:rows[win,w,e,m][col] for w in ws}
            top,ctrl = maxima(g)
            low = min(g.values())
            out.append(dict(window=win,group=name,metric=m,eq=e,quantity=col,
                 maximum=top,minimum=low,spread=top-low,winds='|'.join(map(as_name,ctrl)),
                 n_controls=len(ctrl), **{as_name(w):g.get(w,'') for w in winds}))
    return out


def gap_stats(timing_rows, winds):
    out = []
    for win,w in it.product(WINDOWS,winds):
        g = {r['eq']: r for r in timing_rows if r['window']==win and r['wind']==as_name(w)}
        for col in ('A_minus_U_s','absolute_gap_s'):
            out.append(summary(dict(window=win,wind=as_name(w),quantity=col),
                   {e:r[col] for e,r in g.items()},[sign(r[col],0.) for r in g.values()]))
    return out


def run(folder,dest):
    blobs = {f:(folder/f).read_bytes() for f in ['pairs.csv','peak_components.csv']}
    cases,parts=load_rows(*blobs.values())
    rows=verify(cases,parts)
    table={'same_window':list(rows.values())}
    table['paired'],table['summary']=comparisons(rows,WINDS)
    table['leave_one_out'],table['stability']=deletion(rows,WINDS)
    table['timing'],table['controls']=timing(rows,WINDS)
    table['timing_summary']=gap_stats(table['timing'],WINDS)
    table['record_controls']=record_controls(rows,WINDS)
    for label,count in dict(same_window=252,paired=378,summary=504,leave_one_out=1728,stability=216,
                            timing=84,timing_summary=24,record_controls=756).items():
        require(len(table[label])==count,('count',label))
    digest=lambda b:hashlib.sha256(b).hexdigest()
    report=dict(pairs=42,windows=list(WINDOWS),pair_window_rows=len(cases),components=len(parts),
                numerical_ties=dict(rel_tol=RTOL,abs_tol=ATOL),dt_s=.005,
                script_sha256=digest(Path(__file__).read_bytes()),
                inputs={k:digest(v) for k,v in blobs.items()},outputs={},
                scope='Paired descriptive comparisons of archived peaks. No solver or time-history peak search.',
                all_wind_envelopes=[r for r in table['stability'] if r['group']=='all' and r['score']=='max_combined'],
                all_wind_U_A=[r for r in table['controls'] if r['group']=='all'])
    require(dest.resolve()!=folder.resolve(), 'output must differ from input')
    require(not dest.exists() or (dest.is_dir() and not any(dest.iterdir())), 'use a new or empty output directory')
    dest.mkdir(parents=True,exist_ok=True)
    for k,vals in table.items():
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=list(vals[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(vals)
        b=buf.getvalue().encode('utf8')
        (dest/(k+'.csv')).write_bytes(b)
        report['outputs'][k+'.csv']=dict(rows=len(vals),sha256=digest(b))
    (dest/'audit.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
    print('Verified 42 pairs in two windows and 420 signed component rows.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,help='directory containing pairs.csv and peak_components.csv')
    parser.add_argument('out',type=Path,help='new or empty directory')
    args=parser.parse_args()
    try:
        run(args.folder,args.out)
    except (OSError,ValueError,csv.Error) as exc:
        parser.exit(2,f'REJECTED: {exc}\n')
