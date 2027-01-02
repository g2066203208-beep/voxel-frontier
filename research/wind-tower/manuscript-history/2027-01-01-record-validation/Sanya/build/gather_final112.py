"""Derive every meeting table and chart from published records, from the validation folder."""
from pathlib import Path as P
import csv,hashlib,json
d={};src={}
def load(path):
 src[path]=hashlib.sha256(P(path).read_bytes()).hexdigest()
 with open(path,encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def modes(file):return load('section_modes_0101/'+file+'.csv')
def table(folder,file):return {r['case']:r for r in load('bearing_test_0101/data_'+folder+'/'+file+'.csv')}
def slim(m,keys):return {k:{a:float(r[a])for a in keys.split()}for k,r in m.items()}
curves=[r for r in modes('curves')if r['group']=='WE']
d['abc']={};d['cdf']={}
records=modes('A90_fixed')
for rule in ['frequency','mass','section']:
 err=[float(r['abs_pct'])for r in records if r['kind']=='WE' and r['rule']==rule];assert len(err)==378
 d['cdf'][rule]=[round(100*sum(v<=k/20 for v in err)/len(err),6)for k in range(121)]
 w=[r for r in curves if r['model']=='A90'and r['rule']==rule]
 d['abc'][rule]={k:{a:float(r[a])for a in ['median_abs','max_abs','max_L2','outside_1']}for r in w if int(k:=r['k'])<=50}
d['val']={r['model']:[float(r[k])for k in ['max_abs','max_L2']] for r in curves if r['rule']=='section' and r['k']=='39'}
assert max(v[0]for v in d['val'].values())<.79 and len(d['val'])==4
peak=slim({r['rule']:r for r in modes('A90_fixed')if r['key']=='W50_30_8D05'},'pred_peak pred_t_s p90 t90 extra_projection U_signed_pct abs_pct')
peak['ref90']=dict(pred_peak=peak['section']['p90'],pred_t_s=peak['section']['t90'])
d['peak']=peak
dyn=modes('example')
for k in peak:
 h=max(dyn,key=lambda r:float(r[k]));assert abs(float(h[k])-peak[k]['pred_peak'])<1e-7 and abs(float(h['t_s'])-peak[k]['pred_t_s'])<1e-7
d['time']={k:[float(r[k])for r in dyn if 93.10<=float(r['t_s'])<=93.70] for k in ['t_s','first30','section','ref90']}
d['match']=slim(table('matched','end'),'gmax_mm aperture_top_PEEQ concrete_max_MPa steel_peak_MPa')
d['mesh']=slim(table('fine','end'),'gmax_mm concrete_max_MPa steel_peak_MPa e_mm')
d['mu']=slim(table('tangent','end'),'gmax_mm concrete_max_MPa radial_per_bundle_kNm vertical_per_bundle_kNm local_couple_per_bundle_kNm')
d['pos']=slim(table('tangent','hoop'),'fixed_hoop_MPa fixed_dr_mm peak_height_m peak_angle_to_vertical_deg')
d['force']=slim(table('tangent','radial_actions'),'tangential_radial_term_kNm')
for r in load('bearing_test_0101/data_tangent/paired_summary.csv'):assert r['n']==r['stress_reversal']==r['disp_reversal']=='192'
d['trial']=slim(table('interior','hoop'),'peak_s1_MPa peak_height_m peak_angle_to_vertical_deg fixed_hoop_MPa fixed_dr_mm max_COPEN_mm')
d['n']=slim(table('interior','inventory'),'tension compression n mean_hoop_MPa')
d['p']={k:{}for k in ['IR','IB']}
for r in load('bearing_test_0101/data_interior/predictions.csv'):
 d['p'][r['solver_case']][r['metric']]=[float(r[s])for s in ['linear_prediction_025','native025']]
for k in ['IR','IB']:
 assert d['p'][k]['hoop_at_548_MPa'][0]*d['p'][k]['hoop_at_548_MPa'][1]>0
assert d['n']['IR']['tension']==96 and d['n']['IB']['tension']==0
d['source_sha256']=src
P('Sanya/data/extension_final112.json').write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
print('range:',[(k,min(v),max(v))for k,v in d['time'].items()]);print(len(src))