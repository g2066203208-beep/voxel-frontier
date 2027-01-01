"""Read-only derivation of every plotted series for the Sanya talk. Files relative to this archive."""
import csv,json,hashlib,sys,statistics as stat
from pathlib import Path as P
import numpy as np
root=P(__file__).resolve().parents[2]
dst=root/'Sanya'/'data'
dst.mkdir(exist_ok=True,parents=True)
proof={}
def register(rel):
 p=root/rel
 proof[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
 return p
def read(name):
 with register(name+'.csv').open(encoding='utf-8-sig',newline='') as f:
  return list(csv.DictReader(f))
def q(x):return round(float(x),7)
def flat(vals):return [q(x) for x in vals]
def tab(rows,key):return {r[key]:r for r in rows}
def take(rows,**kw):return [r for r in rows if all(str(r[k])==str(v) for k,v in kw.items())]
def row(rows,**kw):
 x=take(rows,**kw)
 assert len(x)==1,kw
 return x[0]
s={}
s['order']=[g+('%02d'%x) for g in 'FDR' for x in range(1,8)]
keys=['E_8'+i for i in s['order']]
cases=tab(read('A90_E_cases'),'key'); assert len(cases)==63
a=cases['E_8R02']
def dec(d):
 z={}
 for k,v in d.items():
  try:z[k]=float(v)
  except:z[k]=v
 return z
s['r2']=dec(a);s['r6']=dec(cases['E_8R06'])
r=read('A90_E_vector_split')
def bvec(metric):return flat(float(row(r,key=i,metric=metric)['fraction_bending'])*100 for i in keys)
s['modeU']=bvec('topU')
s['modeM']=bvec('MF')
assert all(u>v for u,v in zip(s['modeU'],s['modeM']))
for t in ('topU','MF'):
 s[t]=dec(row(r,key='E_8R02',metric=t))
theta=np.load(register('A90_E_profiles.npz'))
li=int(np.where(theta['keys']=='E_8R02')[0][0])
le=read('A90_levels')
se=read('A90_sections')
for field,d in [('U',le),('A',le),('M',se)]:
 pts=sorted([(float(ent['y_m']),float(theta[field][li,i,0]))for i,ent in enumerate(d)if ent['y_m']!=''])
 assert len(pts)==(147 if field=='M' else 72)
 s['profiles'+field]=[flat(ent)for ent in pts]
assert abs(max(x[1]for x in s['profilesA'])-float(a['Amax_mps2']))<1e-6
assert abs(max(x[1]for x in s['profilesM'])-float(a['Mmax_MNm']))<1e-6
w=take(read('A90_E_modal_curves'),key='E_8R02')
# Choose a regular 25 ms plot grid containing BOTH 64.040 and 66.890, while numerical extrema stay at full 5 ms.
s['curve']=[flat([x['t_s'],float(x['topU'])/float(a['top_U_m'])*100,float(x['MF'])/float(a['M_F'])*100])for x in w if (round(float(x['t_s'])*200)-12808)%5==0]
assert all(max(pt[i]for pt in s['curve'])==100 for i in (1,2))
s['joint']=[dec(z)for z in read('A90_E_joint_ticks')if z['key']=='E_8R02']
d=read('B90_E_effects')
for m in ('Ct','Fo','S','Fi'):
 s['delta'+m]=flat(row(d,key=i,metric=m)['delta_peak'] for i in keys)
s['meanFo']=flat(row(d,key=i,metric='Fo')['vol_dmean'] for i in keys)
assert sum(x>0 for x in s['deltaFo'])==7 and max(s['deltaCt'])<0 and max(s['meanFo'])<0
s['D07']=[dec(z) for z in take(read('B90_E_rival_points'),key='E_8D07',metric='Fo')]
s['R03']=dec(row(read('B90_E_terms'),key='E_8R03',metric='Fo'))
s['R03x']=dec(row(read('B90_E_rival_points'),key='E_8R03',metric='Fo',point='reference'))
s['labels']=[dict(zip('FDR',['多','设','罕']))[v[0]]+v[-1]for v in s['order']]
s['metrics']={tag:dict(minimum=min(s[tag]),median=stat.median(s[tag]),maximum=max(s[tag]))for tag in ['deltaCt','deltaFo','meanFo','modeU','modeM']}
s['maps']=json.loads(register('solver_images/A90_ER02.json').read_text(encoding='utf-8-sig'))
for t in s['maps']:
 if t['field']=='peak':
  rlab=t['quantity']
  assert abs(float(a[rlab])-t['value_MPa'])<1e-5, (rlab,a[rlab],t['value_MPa'])
  assert abs(float(a[rlab+'_s'])-t['time_s'])<.0001
  register('solver_images/'+t['plot']+'.png')

# Each sector reports a local maximum at the original global peak time. A sector's two maxima may come from different points.
a=read('B90_E_azimuth')
for k in ('E_8D07','E_8R03'):
 l=[]
 for j in range(5,360,10):
  orig=row(a,case='A90',key=k,sector_deg=j)
  chg=row(a,case='B90',key=k,sector_deg=j)
  assert orig['reference_s']==chg['reference_s']
  l.append([j,q(orig['total']),q(chg['total']),q(float(chg['total'])-float(orig['total']))])
 s[k+'_sectors']=l
# No scaling of the spectral response when a horizontal wind is present.
RR=[]
for code,gps in [('A90',['E']),('B90',['E','W11','W25','W50'])]:
 groups=sum([read(code+'_'+gp+'_rotation')for gp in gps],[])
 for name in ['E','W','WE']:
  for lab in ('ring_time','top_time','M_time','ring_fixed','ring_own','top_fixed'):
   records=take(groups,category=name,indicator=lab)
   if not records:continue
   err=[abs(float(f['amplitude_error_pct']))for f in records if f['amplitude_error_pct']!='']
   loss=[float(f['loss_pct'])for f in records]
   RR.append(dict(code=code,load=name,which=lab,n=len(records),M_pass=sum(x<=1 for x in loss),joint=sum(int(f['four_within_1pct'])for f in records),
       median_loss=q(stat.median(loss)),max_loss=q(max(loss)),median_peak_err=q(stat.median(err))if err else None,max_peak_err=q(max(err))if err else None))
s['by_rotation']=RR
s['bend']=take(read("A90_E_paired_modes"),key="E_8R02")
s['r2seven']=sum(float(r["M_MNm"])for r in read("A90_E_single_modes") if r["key"]=="E_8R02" and r['at']=="MF" and int(r["mode"]) in (7,10,16))
s['windE']=dec(row(read("B90_wind_eq_vectors"),key="W25_30_7D07"))
s['sample_wind']=list(map(dec,take(read("B90_all_cases"),category='W')))


import gzip, math
s['by_rotation']=[r for r in RR if r['code']=='A90']
s['windE']=dec(row(read("A90_wind_eq_vectors"),key="W25_30_7D07"))
s['sample_wind']=list(map(dec,take(read("A90_all_cases"),category='W')))
s['turn']=dec(row(read('A90_compatibility'),record='R02',layer='all'))
s['ticks']=[dec(r)for r in read("A90_W25_30_8R02_whole_ticks")if r['at']in ('S','Fi')]
s['gap']=list(map(dec,take(read("A90_phase_loss"),key='W25_30_8R02')))
for fn in ('A90_8D07_outer','B90_8D07_outer','8D07_change_outer','8R03_change_outer'):
 register('solver_images/ring/'+fn+'.png')
with gzip.open(register('A90_W25_30_8R02_whole.csv.gz'),'rt',encoding='utf-8-sig',newline='')as f:
 a=list(csv.DictReader(f))
assert len(a)==29767
s['clocks']={}
for lab in ('S','Fi','Fo','Ct'):
 b=np.array([float(r[lab]) for r in a]);i=int(np.argmax(b))
 s['clocks'][lab]=flat([a[i]['time_s'],b[i]])
assert abs(s['clocks']['Fi'][0]-s['clocks']['S'][0]-47.09)<1.e-6
s['timing']=[]
ids=set()
for k in range(0,len(a),60):
 if 89<=float(a[k]['time_s'])<=151:
  for tag in ('S','Fi'):
   for op in (min,max):
    j=op(range(k,min(k+60,len(a))),key=lambda x:float(a[x][tag]))
    if 90.<=float(a[j]['time_s'])<=150.:ids.add(j)
for i in sorted(ids):
 r=a[i]
 s['timing'].append(flat([r['time_s']]+[100*float(r[lab])/s['clocks'][lab][1] for lab in ('S','Fi')]))
for j in [1,2]:assert abs(max(r[j] for r in s['timing'])-100.)<1.e-6
s['time_coverage']=[dec(r)for r in take(read('A90_outcomes'),basis='total',percent='1')]
s['times']=dec(row(s['time_coverage'],group='WE'))
assert s['times']['possible']==352 and s['times']['exact_tick']==2
s['grps']={}
s['comparison']={}
s['codes']=['A90','S90','B90']+(['T90']if '--four' in sys.argv else [])
s['stresses']=['S','Fi','Fo','Ct']
for code in s['codes']:
 data=read(code+'_all_cases'); assert len(data)==576
 s['comparison'][code]=dec(row(data,key='W25_30_7D07'))
 m=tab(take(data,category='WE'),'key')
 if code=='A90':
  base=m;continue
 assert set(m)==set(base) and len(m)==378
 trace=read(code+'_paired_groups')
 totals={}
 for key in ['wind','all_E','8E','WE','WE_W11','WE_W25','WE_W50','WE_except_R05']:
  totals[key]={}
  for lab in s['stresses']:
   ent=dec(row(trace,region=lab,subset=key))
   if key=='WE':
    d=[float(m[k][lab])-float(base[k][lab]) for k in m]
    assert abs(stat.median(d)-ent['median'])<1.e-7
    assert sum(x>.0001 for x in d)==ent['increase_small']
    assert sum(x>.1 for x in d)==ent['increase_tenth']
   totals[key][lab]=[ent[x] for x in ['n','minimum','median','maximum','increase_small','decrease_small','increase_tenth','decrease_tenth']]
 s['grps'][code]=totals
assert s['grps']['S90']['WE']['Fo'][4]==348
assert s['grps']['B90']['WE']['Ct'][5]==378

wx=read('wall_single_rows')
s['wall_pts']={}
for key in ('S','Ct'):
 a=take(wx,category='WE',metric=key)
 assert len(a)==378
 s['wall_pts'][key]=[]
 for ws in ('W11','W25','W50'):
  pairs=[[q(r['nominal']),q(r['change'])]for r in a if r['key'].split('_')[0]==ws]
  assert len(pairs)==126
  s['wall_pts'][key].append(pairs)
reg=read('wall_single_means')
s['wall_avg']=[dec(row(reg,category='WE',metric=x)) for x in ('S','Ct')]
assert s['wall_avg'][1]['nominal_up']==155

s['invar']={}
for r in read('solver_images/alterations/maps_S90_B90')+(read('solver_images/alterations/maps_T90')if 'T90'in s['codes']else []):
 img=r['image'];register('solver_images/alterations/'+img)
 assert float(r['viewer_max_error_MPa'])<1.e-5
 s['invar'].setdefault(r['design'],{})[r['region']]=dec(r)
for side in s['invar']:
 for region,qz in s['invar'][side].items():
  assert abs(qz['modified_peak']-s['comparison'][side][region])<.0002
  assert abs(qz['peak0']-s['comparison']['A90'][region])<.0002

tn=read("tendon_AW90_native")
pt=read("tendon_AW90_points")
s['tendon']=dict(info=[dec(row(tn,at=k))for k in ['Fi','PTmax']],pts=[sorted([[float(d['azimuth_deg']),round(float(d['dynamic_increment_MPa']),7)]for d in take(pt,at=k)]) for k in ['Fi','PTmax']])
assert [len(t)for t in s['tendon']['pts']]==[36,36]
assert abs(s['tendon']['info'][0]['time_s']-77.635)<.0001
if 'T90' in s['codes']:
 fixed=read('factor_summary')
 jdata=read('factor_cases')
 checks=json.loads(register('factor_check.json').read_text(encoding='utf-8'))
 assert checks['common_windows']==444 and checks['max_difference_MPa']<8.e-6
 s['effects']={};s['effects_by_type']={};s['fxcase']={};s['rangeFx']={}
 omitted=read('factor_without_event')
 for lab in s['stresses']:
  this=dec(row(fixed,group='WE',region=lab))
  each=take(jdata,category='WE',region=lab)
  assert len(each)==378 and int(this['combined_increase'])==int(s['grps']['T90']['WE'][lab][4])
  assert max(abs(float(f['combined'])-float(f['interaction'])-float(f['additive'])) for f in each)<1.e-7
  s['effects'][lab]=this
  s['effects_by_type'][lab]={g:dec(row(fixed,group=g,region=lab))for g in ('W','E','W11_WE','W25_WE','W50_WE','without_R05')}
  s['fxcase'][lab]=dec(row(each,key='W25_30_7D07'))
  assert abs(s['fxcase'][lab]['combined']-(s['comparison']['T90'][lab]-s['comparison']['A90'][lab]))<1e-6
  extra=take(omitted,region=lab)
  assert len(extra)==14
  s['rangeFx'][lab]={k:[min(float(r[k]) for r in extra),max(float(r[k]) for r in extra)]for k in ['combined_median','median_abs_interaction','combined_increase_tenth']}
 s['both']=dec(row(read('factor_tradeoff'),method='combined',category='WE',tolerance='0.1'))
 s['matches']=list(map(dec,take(read('final_match_groups'),wind='WE')))
 assert len(s['matches'])==4

limitTab=take(read('quick_bound_summary'),designs='A90+S90')
s['bounds']=[dec(row(limitTab,component=h))for h in s['stresses']]
assert [int(a['includes_zero'])for a in s['bounds']]==[4,337,310,337]

if 'T90' in s['codes']:
 s['angles4']={r['model']:dec(r) for r in read('factor_pair')}
 s['angles4_terms']={r['model']:dec(r) for r in read('factor_stage')}
 assert len(s['angles4'])==4 and abs(s['angles4']['B90']['gap']+1.514558)<.000002
 s['rivals4']=dec(row(read('factor_movement'),key='W11_30_8R03'))
 s['movements']=list(map(dec,read('factor_subsets')))
 s['curves4']={}
 sectorTable=read('factor_arc')
 for code in s['codes']:
  rr=take(sectorTable,model=code)
  assert len(rr)==432
  line=[]
  for i in range(36):
   j=max([z for z in rr if int(float(z['angle_deg'])/10)==i],key=lambda w:float(w['VM']))
   line.append([i*10+5,q(j['VM'])])
  s['curves4'][code]=line
  assert abs(max(v[1]for v in line)-s['angles4'][code]['same_time_max'])<.00001

if 'T90'in s['codes']:
 s['local']={}
 for c1 in ('A90','RA9','IA9'):
  data1=read(c1+'_point_terms')
  assert len(data1)==21
  s['local'][c1]=v=dec(row(data1,record='R02'))
  assert abs(v['axial']-v['sector_at_peak']-v['point_vs_sector'])<1.e-5
  assert abs(v['point_vs_sector']-sum(v[k1]for k1 in ('prestressing','gravity','dynamic')))<1.e-5
  assert v['top_outer']==1
 s['cfour']=dec(row(read('final_match_groups'),designs='A90+S90+B90+T90',wind='WE'))
 s['cpoints']={}
 for c1 in ('A90','RA9','IA9'):
  rows0=read(c1+'_mesh_check')
  assert len(rows0)==21
  s['cpoints'][c1]=dec(row(rows0,record='R02'))
  assert abs(s['cpoints'][c1]['Ct']-s['local'][c1]['principal'])<.000001

if 'T90'in s['codes']:
 gr=read('grid_pairs')
 gs0=read('grid_summary')
 strip=read('strips_final_summary')
 s['grid']=[];s['strip']={}
 for mesh0 in ['AB90','R90','I90']:
  gg=take(gr,pair=mesh0)
  assert len(gg)==21 and len(set(z['record'] for z in gg))==21
  assert max(abs(float(z['gap1'])-float(z['gap0'])-sum(float(z[k]) for k in ('delta_PT','delta_G','delta_dyn')))for z in gg)<1e-6
  s['grid'].append({'pair':mesh0,'stats':{z['quantity']:dec(z) for z in take(gs0,pair=mesh0)},
   'records':{a['record']:dec(a)for a in gg}})
  for col in ['original','modified']:
   k0=gg[0][col]
   s['strip'][k0]=dec(row(strip,model=k0))

if 'T90' in s['codes']:
 s['sameGrid']={k['model']:dec(k)for k in take(read('common_grid_states'),record='D07')}
 assert len(s['sameGrid'])==6
 s['gridwall']={k['grid']:dec(k) for k in take(read('common_grid_contrast'),record='D07')}
 s['volumetric']={k['grid']:dec(k)for k in take(read('common_grid_summary'),level='all',quantity='mean_at_t')}
 for p0 in s['grid']:
  k=p0['pair']
  if k=='AB90':continue
  w0=s['gridwall'][k]
  assert abs(w0['new_gap']-w0['original_gap']-w0['initial_change']-w0['gravity_change']-w0['seismic_change'])<1e-6
 s['gridmaps']={}
 for src in read('solver_images/grid/D07_audit'):
  a=src['image']
  register('solver_images/grid/'+a)
  assert float(src['error_MPa'])<1e-5
  if src['phase']=='total':s['gridmaps'][src['base']]=dec(src)
 assert len(s['gridmaps'])==3 and len(set(a['limit'] for a in s['gridmaps'].values()))==1

 for tag in s['grid']:
  v=take(read(tag['pair']+'_zone'),source='reconstructed')
  assert len(v)==21 and len(set(z['record']for z in v))==21
  for key in ('outer_fit_total','outer_loc_total','outer_loc_PT'):
   assert abs(sum(float(z[key])for z in v)/21-tag['stats']['zone_'+key]['mean'])<1.e-8


if 'T90' in s['codes']:
 verify=json.loads(register('order_verify.json').read_text(encoding='utf-8'));assert verify['success']
 sr=read('order_readings');sc=read('order_summary');ss=read('order_sections')
 s['roles']={a['model']:dec(a)for a in sr}
 s['effect']={a['base']+'_'+a['after']:dec(a)for a in sc}
 assert len(sr)==4 and len(sc)==4 and len(ss)==16 and len(s['effect'])==4
 for c in ['UA9','UB9']:
  for t in ['_run','_run_dc']:
   assert json.loads(register(c+t+'.json').read_text(encoding='utf-8'))['passed']
  assert max(float(x['fixed_direct_error_MPa'])for x in ss if x['model']==c)<.0001
  a=dec(row(sc,base=c.replace('U','')[0]+'90',after=c))
  assert abs(a['gap']-a['gap_PT']-a['gap_G']-a['gap_dyn'])<1.e-6
 for g in sc:
  assert all(abs(float(g[m])-(s['roles'][g['after']][m]-s['roles'][g['base']][m]))<1e-7 for m in ('M','Fo','S','Fi','Ct','gap'))

s['sha256']=proof
def dump(d,stem):
 (dst/(stem+'.json')).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,indent=1),encoding='utf-8')
dump(s,'report_data')
print(len(proof),'sources',len(s['curve']),'time steps',s['metrics'])
