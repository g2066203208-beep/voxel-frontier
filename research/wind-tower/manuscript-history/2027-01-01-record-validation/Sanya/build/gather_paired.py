"""Assemble the paired spectrum and moment evidence for the January meeting."""
from pathlib import Path as P
import json,csv,hashlib
q=P('section_modes_0101/direction/spectrum')
def filehash(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def tab(n):
    with (q/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
info=json.loads((q/'verified.json').read_text('utf8'))
for n,h in info['files'].items():assert filehash(q/n)==h,n
sc=['I6F','I7F','I8F','I7D']
d={r['scenario']:r for r in tab('by_scenario') if r['model']=='A90' and r['scenario']in sc}
v=[[int(d[j][n])for n in ['n','four_gt1','spectral_gt1','missed']]for j in sc]
v.append([sum(k) for k in zip(*v)])
assert v[-1]==[168,61,68,7]
l=[r for r in tab('recheck_peaks')if r['key']==info['example']]
key=next(r for r in l if float(r['theta'])==156)
peak4=max(float(r['freq_abs_pct'])for r in l if float(r['theta'])%90==0)
assert abs(peak4-.874294)<.000001
events=info['distinct_missed_events']
cut=tab('peak_windows')
series=[{k:[round(float(z[k]),7)for z in cut if int(z['window'])==i] for k in ('time_s','ref90','frequency')}for i in (1,2)]
for row in series:
    for value in row.values():assert len(value)==41
mob=tab('window_maxima')
assert all(abs(max(series[int(b['window'])-1][b['method']])-float(b['local_MNm']))<1.e-7 for b in mob)
rA=[r for r in tab('summary')if r['model']=='A90' and r['group']=='cardinal']
k=dict(counts=v,events=events,primary=rA,windows=series,local=mob,peak4=peak4,witness=key,times=tab('two_peaks'),source_sha256={str((q/n).as_posix()):h for n,h in info['files'].items()})
P('Sanya/data/paired.json').write_text(json.dumps(k,ensure_ascii=False,indent=1)+'\n','utf8')
print('spectral screen',v[-1],len(k['source_sha256']))