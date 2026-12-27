"""Independent CSV-only replay. Run with the folder containing saved_frames.csv."""
from pathlib import Path as P
import csv, collections, sys, math, json, hashlib
out=P(sys.argv[1] if len(sys.argv)>1 else 'selection')
def rd(f):
    with (out/(f+'.csv')).open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
r=collections.defaultdict(list)
for row in rd('saved_frames'):
    r[row['case']].append({k:float(row[k]) for k in ['t']+list('UBMKSCDPF')})
assert len(r)==25 and sum(map(len,r.values()))==41112
scores=rd('score'); tests={(z['case'],z['window'],z['rule'],z['metric']):z for z in scores}
assert len(tests)==len(scores)==1400
gains=collections.Counter(); rows=[]
for key,allz in r.items():
    for w in (['full','cut60'] if key.startswith('U') else ['full']):
        z=[q for q in allz if w=='full' or q['t']>=60]
        ap=lambda k:max(z,key=lambda q:q[k])
        ids={k:ap(k) for k in 'UBMK'}
        a={k:v['t'] for k,v in ids.items()}
        gains[(w,'windows')]+=1
        gains[(w,'M_K_same')]+=int(a['M']==a['K'])
        for rule in ['U','B','M','K','UB','UK','UM']:
            for k in 'SCFDP':
                val=max(ids[i][k] for i in rule);peak=ap(k)[k]
                test=tests[key,w,rule,k]
                assert len(set(a[r] for r in rule))==int(test['nf'])
                for col,y in [('read_MPa',val),('peak_MPa',peak),('missing_pct',100*(1-val/peak)),('missing_MPa',peak-val)]:
                    assert math.isclose(float(test[col]),y,rel_tol=1.e-8,abs_tol=1.e-8),[key,w,k,rule,col,test[col],y]
        for k in 'SCFDP':
            gains[(w,k+'_at_K')]+=int(ids['K'][k]==ap(k)[k])
            gains[(w,k+'_at_U')]+=int(ids['U'][k]==ap(k)[k])
        rows.append(dict(case=key,window=w,dt_KU=a['K']-a['U'],M_minus_K=a['M']-a['K'],
             K_margin_pct=100*(1-sorted(y['K'] for y in z)[-2]/ids['K']['K']),
             M_margin_pct=100*(1-sorted(y['M'] for y in z)[-2]/ids['M']['M']),
             **{k+'_minus_K':ap(k)['t']-a['K'] for k in 'SCFDP'}))
with (out/'peak_separation.csv').open('w',encoding='utf-8-sig',newline='') as h:
    w=csv.DictWriter(h,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
record=dict(sha256=hashlib.sha256((out/'saved_frames.csv').read_bytes()).hexdigest(),streams=len(r),
      frames=sum(map(len,r.values())),verified_scores=len(scores),unique_peaks=all(min(t['M_margin_pct'],t['K_margin_pct'])>0 for t in rows),
      counts={k+'_'+v:n for (k,v),n in sorted(gains.items())})
print(record)
(out/'verified.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
