"""Reconstruct exact co-occurrence of saved peaks. Pass saved_frames.csv as argv[1]."""
import csv, pathlib, hashlib, itertools, math, sys
from collections import Counter,defaultdict
P=pathlib.Path
p=P(sys.argv[1] if len(sys.argv)>1 else 'saved_frames.csv')
assert __debug__ and hashlib.sha256(p.read_bytes()).hexdigest()=='27ee40e0d0ed594a18c691b8b3af9c3321087d286cbbda2fe2bf9b3a3de6eded'
def save(name,rows):
    with open(name+'.csv','w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
cases=defaultdict(list)
keys='UKSCFPD'
with p.open(encoding='utf-8-sig')as f:
    for r in csv.DictReader(f):
        a={k:float(r[k])for k in keys+'t'}
        assert all(math.isfinite(x) for x in a.values())
        a['frame']=int(r['frame'])
        cases[r['case']].append(a)
assert len(cases)==25 and sum(map(len,cases.values()))==41112
hits=[]; co=[]; same=[]; all_frames=[]; pairs=['SC','SCF','SCFP','SCFPD','UK','UKSC']
for case,g in cases.items():
    assert all(x['t']<y['t'] for x,y in zip(g,g[1:]))
    maxima={k:max(r[k]for r in g)for k in keys}
    assert min(maxima.values())>0
    where={k:{i for i,r in enumerate(g) if r[k]==maxima[k]} for k in keys}
    for k,ii in where.items():
        if len(ii)>1:print('tie',case,k,len(ii))
    u=min(where['U']);v=min(where['K'])
    peaks={k:min(s) for k,s in where.items()}
    for k in 'SCFPD':
        a,b=u in where[k],v in where[k]
        miss=maxima[k]-max(g[u][k],g[v][k])
        hits.append(dict(case=case,metric=k,peak_s=g[peaks[k]]['t'],U_s=g[u]['t'],K_s=g[v]['t'],category=('both' if b else 'U_only') if a else ('K_only' if b else 'neither'),peak_MPa=maxima[k],U_MPa=g[u][k],K_MPa=g[v][k],miss_MPa=miss,miss_pct=100*miss/maxima[k]))
    co.append(dict(case=case,n=len(g),**{k+'_s':g[peaks[k]]['t'] for k in keys},**{s:int(bool(set.intersection(*(where[k] for k in s)))) for s in pairs}))
    for i in sorted(set.union(*where.values())):
        r=g[i]
        all_frames.append(dict(case=case,frame=r['frame'],t_s=r['t'],peaks_here=''.join(k for k in keys if i in where[k]),**{k:r[k]for k in keys},**{k+'_fraction':r[k]/maxima[k]for k in keys}))
for k in 'SCFPD':
    q=[x for x in hits if x['metric']==k]
    c=Counter(x['category']for x in q)
    same.append(dict(metric=k,both=c['both'],U_only=c['U_only'],K_only=c['K_only'],neither=c['neither'],U=c['U_only']+c['both'],K=c['K_only']+c['both'],union=25-c['neither']))
    print(k,dict(c))
    if k in 'SC':
        for x in q:
            if x['category']=='neither':print(' ',x['case'],x['peak_s'],x['U_s'],x['K_s'], round(x['miss_pct'],4))
print([(s,sum(x[s]for x in co))for s in pairs])
save('overlap',same);save('case_hits',hits);save('case_peaks',co);save('simultaneous',all_frames)
