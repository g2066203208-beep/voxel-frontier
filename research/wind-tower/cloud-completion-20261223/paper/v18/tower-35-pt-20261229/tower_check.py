from pathlib import Path as P
import csv,json,hashlib
H=P(__file__).resolve().parent
out=[];pt=[];allf=[]
for tag,d,shift in [('W','W_114',0),('E','E_D05',30),('WE','WE_114_D05',0)]:
 p=H.parent/'operating_20261226'/d
 def files(n):
    f=p/(n+'.csv')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==json.loads((H/'history_hashes.json').read_text())[d+'/'+f.name]
    return list(csv.DictReader(f.open(encoding='utf-8-sig')))
 peaks=files('critical_stress_peaks')
 for pref,metric,N,ctrl in [('SSEG_','VM_max_MPa',4,'01'),('CSEG_','S1_max_MPa',31,'31')]:
    a=[r for r in peaks if r['region'].startswith(pref) and r['metric']==metric]
    assert len(a)==N and max(a,key=lambda r:float(r['value_MPa']))['region']==pref+ctrl
    for r in a:out.append(dict(load=tag,common_t_s=float(r['t_s'])+shift,**r))
 rows=files('PT_stress_frames')
 for r in rows:
    u=r.copy();u.update(load=tag,common_t_s=float(r['t_s'])+shift,spread_MPa=float(r["max_total_MPa"])-float(r["min_total_MPa"]))
    pt.append(u)
 for r in peaks:
    if r['region'].startswith('PT_'):
        assert abs(float(r['value_MPa'])-float(rows[int(r['frame'])]['max_total_MPa' if 'max' in r['metric']else'min_total_MPa']))<1e-6
        allf.append(dict(load=tag,common_t_s=float(r['t_s'])+shift,**r))
for n,a in [('tower35',out),('tendon_history',pt),('tendon_peaks',allf)]:
 with (H/(n+'.csv')).open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
we=[r for r in pt if r['load']=='WE']
print(max(we,key=lambda r:r['spread_MPa']))
print('PT max relative change pct',max(abs(float(r['sum_axial_force_MN'])/float(we[0]['sum_axial_force_MN'])-1) for r in we)*100)
print('35 rows per load',len(out),len(pt))
