"""Descriptive paired contrasts only. Run with python -B from D:/WT52/W98."""
from pathlib import Path as P
import csv,json,statistics,hashlib,math
assert __debug__
src=P('17735906936')
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
    return h.hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
cases=rows(src/'wind_screen.csv')
assert len(cases)==12
vals={};bts={};evidence=[]
for row in cases:
    i=int(row['seed_index']); y=int(row['yaw_deg']); c=row['case_id']
    assert float(row['speed_mps'])==50 and row['wind_model']=='1EWM50' and y in [-8,8]
    assert bts.setdefault(i,row['bts_sha256'])==row['bts_sha256']
    assert sha(src/'inputs'/(c+'.npz'))==row['input_npz_sha256']
    for m in ['A100','IR120']:
        p=P('screen')/(c+'_'+m)
        if m=='IR120' and not (p/'remote_verified.json').exists(): continue
        j=read(p/'job.json');s=read(p/'verified/summary.json')
        assert read(p/'remote_verified.json')['key']==p.name
        assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (p/'run.sta').read_text()
        assert j['source_input_sha256']==row['input_npz_sha256']
        assert j['deck_sha256']==s['source_deck_sha256']==sha(p/'run.inp')
        assert j['case_id']==s['case_id']==c and j['model']==s['model']==m
        assert s['field_frames']==2401 and s['RNA']['samples']==119991 and s['status']=='EXTRACTED'
        assert s['expected_field_interval_s']==.25 and not (s['missing_RF_frames'] or s['missing_strain_frames'])
        peaks={(r['region'],r['metric']):float(r['value_MPa']) for r in rows(p/'verified/critical_stress_peaks.csv')}
        v={'U_m':s['RNA']['U_peak_m'],'A_mps2':s['RNA']['A_peak_mps2']}
        for region in ['SSEG_01','CSEG_31','FLANGE_R_LT_2P35','FLANGE_R_GE_2P35']:
            metric='S1_max_MPa' if region=='CSEG_31' else 'VM_max_MPa'
            v[region+'_'+metric]=peaks[region,metric]
        assert all(math.isfinite(x) and x>0 for x in v.values())
        vals[i,y,m]=v
        evidence.append({'key':p.name,'bts':bts[i],'input':j['source_input_sha256'],'deck':j['deck_sha256'],'peaks':v})
assert len(set(bts.values()))==6
def change(a,b):
    return {k:100*(vals[b][k]/x-1) for k,x in vals[a].items()}
def stats(data):
    x=list(data.values())
    return {k:dict(median=statistics.median(y),minimum=min(y),maximum=max(y),positive=sum(t>0 for t in y)) for k in x[0] for y in [[r[k] for r in x]]}
wind={str(i):change((i,-8,'A100'),(i,8,'A100')) for i in sorted(bts)}
structure={f'{i}_{y:+}':change((i,y,'A100'),(i,y,'IR120')) for i,y,m in vals if m=='IR120'}
interaction={str(i):{k:(vals[i,8,'IR120'][k]-vals[i,8,'A100'][k])-(vals[i,-8,'IR120'][k]-vals[i,-8,'A100'][k]) for k in vals[i,8,'A100']} for i in sorted(bts) if all((i,y,'IR120') in vals for y in [-8,8])}
d=dict(scope='Existing native 50 m/s 1EWM50 peak responses only. Each metric peaks independently. Pair by identical recorded BTS digest for yaw, and verified applied input digest for design. Partial sample; no inference on an unobserved population or material effects.',yaw_minus8_to_plus8_pct=wind,yaw_summary_pct=stats(wind),design_A100_to_IR120_pct=structure,design_summary_pct=stats(structure),interaction_plus8_minus_minus8_design_difference_native_units=interaction,evidence=evidence)
out=P(__file__).parent/'paired.json'
text=json.dumps(d,indent=2,allow_nan=False)+'\n'
if out.exists():assert out.read_text()==text
else:out.write_text(text)
print(len(evidence),len(wind),len(structure),len(interaction))
print(d['yaw_summary_pct'],d['design_summary_pct'],interaction)

