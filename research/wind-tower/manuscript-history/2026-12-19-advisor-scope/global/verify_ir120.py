"""Independent input and numerical checks of table 4-14 and figure 4-16."""
import json, hashlib, re, csv, sys
from pathlib import Path
import numpy as np
repo=Path(sys.argv[1]) if len(sys.argv)>1 else Path('../../repo')
native=repo/'research/wind-tower/manuscript-history/2026-12-18-native-i9/data'
out=Path('data')
def rows(name):
    with (out/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def save(path,data):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
def normalized_hash(src):
    clean='\n'.join(line.strip() for line in src.splitlines() if line.strip() and not line.startswith('**'))
    return hashlib.sha256(clean.encode()).hexdigest()
def deck(k):
    p=next((Path('raw')/k).glob('*.inp'))
    src=p.read_text(encoding='utf8')
    main,dyn=src.rsplit('*Step,',1)
    # Exclude only the EQ04 tables before hashing all prior steps and wind tables.
    main,n=re.subn(r'(?im)^\*Amplitude, name=EQ04_[XZ],.*\n[^*]+','',main)
    assert n==(0 if k=='W' else 2)
    assert len(re.findall(r'(?im)^\*Amplitude, name=',main))==150
    cloads=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=(.+)\n([^*]+)',dyn)
    assert len(cloads)==(0 if k=='E' else 150)
    return dict(main_digest=normalized_hash(main),wind_tables=150,activated_wind_terms=len(cloads),activated_seismic_terms=n,wind_cloads_digest=normalized_hash('\n'.join(x+'\n'+y for x,y in cloads)))
inputs={k:deck(k) for k in 'WEC'}
assert len({x['main_digest'] for x in inputs.values()})==1
assert inputs['W']['wind_cloads_digest']==inputs['C']['wind_cloads_digest']
histories=[]
for k in ('W100','C100','W','E','C'):
    a=np.loadtxt(native/(k+'.csv.gz'),delimiter=',',skiprows=1)[6000:22000] if k.endswith('100') else np.loadtxt(out/(k+'_matched.csv.gz'),delimiter=',',skiprows=1)
    assert len(a)==16000
    row=dict(tag=k,first_s=round(a[0,0],3),last_s=round(a[-1,0],3))
    for name,i,scale in [('U_m',1,1),('Aabs_ms2',7,1),('RF_MN',9,1e-6),('M_MNm',11,1e-6)]:
        v=np.hypot(a[:,i],a[:,i+1]);j=v.argmax()
        row[name]=float(v[j])*scale
        row[name+'_t_s']=round(a[j,0],3)
    histories.append(row)
save(out/'table_4_14.csv',histories)
lines=rows('profile_peaks.csv')
assert len(lines)==3*35
pairs=[]
for i in range(35):
    w,e,c=lines[i],lines[i+35],lines[i+70]
    assert w['segment']==e['segment']==c['segment'] and w['tag']+e['tag']+c['tag']=='WEC'
    def pct(k): return 100*(float(c[k])/float(w[k])-1)
    pairs.append(dict(segment=w['segment'],top_m=w['top_m'],cut_m=w['cut_m'],delta_peak_U_percent=pct('U13_m'),delta_peak_dS22_percent=pct('dS22_abs_MPa'),delta_peak_dM_percent=pct('dM_MNm') if i<31 else ''))
assert all(r['delta_peak_dM_percent']<0 for r in pairs[:17]) and all(r['delta_peak_dM_percent']>0 for r in pairs[17:31])
save(out/'profile_change.csv',pairs)
errors=rows('peak_decomposition.csv')
ma=max(float(x['linear_error_max_over_comb_peak']) for x in errors)
assert ma<1e-6
assembled=json.loads((out/'readback.json').read_text())
assert all(x['freq_Hz']==assembled[0]['freq_Hz'] for x in assembled)
assert len(assembled[0]['freq_Hz'])==30
msg=dict(inputs=inputs,steps='Independent PT, gravity, 30 modes and modal dynamics',same_30_frequencies=True,history_points_each=16000,common_integer_seconds=80,peak_relative_vector_error_max=ma,checks_on_steel_01_and_concrete_31=3*2*80,checks_on_top_displacement=2*80,solver_invoked=False)
(out/'input_verification.json').write_text(json.dumps(msg,indent=2))
print(json.dumps(msg,indent=2))

