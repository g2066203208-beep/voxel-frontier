"""Join archived IR120 samples. No solver calls. Run with Python 3.10+."""
from pathlib import Path
from math import isclose,hypot
import csv, hashlib,json,sys
root=Path(__file__).resolve().parent
source=root.parents[1]/'2026-12-19-advisor-scope'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,data):
    (root/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def table(name,rows):
    with (root/name).open('w',encoding='utf-8',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
inputs={}
def read(name):
    b=(source/name).read_bytes()
    inputs[name]=sha(b)
    return list(csv.DictReader(b.decode('utf-8-sig').splitlines()))
def index(rows,key):
    z={key(r):r for r in rows}
    assert len(z)==len(rows)
    return z
def audit_inp(base):
    evidence={}
    for label,kind in [('K05','K4 EQ05'),('J03','local static'),('J05','local static'),('N100','Q420N initial state'),('N120','Q420N initial state'),('Bridge','partial, configuration only'),('native/B100','contact probe'),('native/B120','contact probe')]:
        f=base/label/('probe.inp' if '/' in label else 'run.inp')
        b=f.read_bytes()
        lines=b.decode('latin1').splitlines()
        counts={};links=[]
        for i,l in enumerate(lines):
            key=l.split(',')[0].strip().lower()
            if key not in ('*part','*tie','*contact pair','*equation'):continue
            counts[key]=counts.get(key,0)+1
            if key in ('*tie','*contact pair'):
                pair=lines[i+1].strip().upper()
                if 'FLANGE_SOLID-1' in pair or ('CSEG_31-1' in pair and 'CSEG_30-1' in pair):
                    links.append(dict(line=i+1,definition=l,pair=pair))
        if label.startswith('J'):
            assert counts['*part']==2 and len(links)==1 and links[0]['pair'].startswith('CSEG_31-1.SURF_BOTTOM')
        else:
            assert len([p for p in links if 'FLANGE' in p['pair'] and p['definition'].lower().startswith('*tie')])==2
        evidence[f.relative_to(base).as_posix()]=dict(role=kind,sha256=sha(b),counts=counts,links=links)
    save('inputs.json',evidence)
if len(sys.argv)>1:audit_inp(Path(sys.argv[1]))
fl=index(read('v07/analysis/flange_frame_check.csv'),lambda r:(r['tag'],float(r['t_s'])))
assert len(fl)==303
assert all(float(x['IR120_MPa'])<float(x['base_MPa']) for x in fl.values())
regions=index(read('v07/analysis/regions_57s.csv'),lambda r:(r['tag'],r['zone']))
common={}
for tag in 'WEC':
    offset=0 if tag=='E' else 30
    p=index(read('global/data/'+tag+'_profiles.csv'),lambda r:(int(r['phase_s']),r['segment']))
    cuts=index(read('global/data/'+tag+'_cuts.csv'),lambda r:(int(r['phase_s']),r['segment']))
    for i in range(80):
        t=offset+i
        cf=p[i,'CSEG_31-1'];sf=p[i,'SSEG_01-1'];cu=cuts[i,'CSEG_31-1'];ff=fl[tag,t]
        assert all(x['tag']==tag and float(x['time_s'])==t for x in (cf,sf,cu))
        assert float(cu['cut_m'])==109.55 and float(cf['top_m'])==112.0
        rec=dict(tag=tag,phase_s=i,time_s=t)
        for k in ['dN_MN','dM1_MNm','dM3_MNm','dM_MNm']:rec[k]=float(cu[k])
        assert isclose(rec['dM_MNm'],hypot(rec['dM1_MNm'],rec['dM3_MNm']),abs_tol=1e-9)
        for key,row in [('C31',cf),('S01',sf)]:
            rec[key+'_abs_MPa']=float(row['dS22_abs_MPa'])
            rec[key+'_signed_MPa']=float(row['signed_dS22_MPa'])
            assert rec[key+'_abs_MPa']==abs(rec[key+'_signed_MPa'])
            rec[key+'_location']=row['el']+'/IP'+row['ip']
        rec['flange_base_MPa']=float(ff['base_MPa'])
        rec['flange_IR120_MPa']=float(ff['IR120_MPa'])
        if t==57 and tag!='E':
            ref=regions[tag,'flange']
            assert abs(float(ref['IR120_MPa'])-rec['flange_IR120_MPa'])<1e-7 and ref['IR120_id']=='4992/IP8'
        common[tag,i]=rec
assert len(common)==240
table('same_phase.csv',list(common.values()))
keys=['dM_MNm','C31_abs_MPa','S01_abs_MPa','flange_IR120_MPa']
rows=[]
for i in range(80):
    w=common['W',i];c=common['C',i]
    rows.append(dict(phase_s=i,time_s=30+i,**{k:c[k]-w[k] for k in keys}))
table('combined_minus_wind.csv',rows)
def counts(tol):
    filt=[r for r in rows if r[keys[0]]>tol]
    inc=[r for r in filt if all(r[k]>tol for k in keys[1:3])]
    return dict(moment_up=len(filt),all_three_up=len(inc),flange_up=sum(r[keys[3]]>tol for r in inc),
        flange_down=sum(r[keys[3]] < -tol for r in inc),flange_level=sum(abs(r[keys[3]])<=tol for r in inc),
        opposite_times_s=[r['time_s'] for r in inc if r[keys[3]] < -tol])
out=dict(sha256=inputs,frames=len(fl),common=len(common),counts={str(t):counts(t) for t in [0.,.001,.01,.1]},
    change_at_57s_pct={k:100*rows[27][k]/common['W',27][k] for k in keys})
save('comparison.json',out)
print(out['counts'],out['change_at_57s_pct'])
print(sorted([r for r in rows if r['time_s'] in out['counts']['0.001']['opposite_times_s']],key=lambda r:r[keys[3]])[:2])
