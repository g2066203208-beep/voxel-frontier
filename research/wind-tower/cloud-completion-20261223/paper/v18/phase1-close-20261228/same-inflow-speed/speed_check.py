import numpy as np, csv,json,io,hashlib,itertools,zipfile,math,sys
from pathlib import Path as P
base=P('D:/WT52')
hist=base/'Pair20261220/repo/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21'
op=P('../../operating_20261226')
collect='--collect' in sys.argv
out=P('speed_check') if collect else P('replay_speed')
out.mkdir(exist_ok=True)
def dump(a):
 s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(a[0]),lineterminator='\n');w.writeheader();w.writerows(a);return s.getvalue().encode('utf-8-sig')
src={}
def get(p):
 b=P(p).read_bytes();src[str(p)]=hashlib.sha256(b).hexdigest();return b
def rd(p):return list(csv.DictReader(io.StringIO(get(p).decode('utf-8-sig'))))
if collect:
 cfg=json.loads(get(hist/'rated/input/compatibility.json'))
 assert cfg['common_seed']==20261124 and all(d['changed_input_lines']==([] if v=='11.4' else [40]) for v,d in cfg['cases'].items())
 frames=[]
 for group in ['A','B']:
  d=base/'FE21'/group
  assert b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in get(d/'cont.sta')
  model=json.loads(get(d/'model.json'))
  if group=='A':ref=model['structure']
  assert model['structure']==ref and model['thickness_mm']==100
  for row in model['cases']:
   if not row['name'].startswith('W'):continue
   assert not row['eq']
   v=model['wind'][row['wind']];u=float(v['speed'])
   assert v['sha256']==cfg['cases'][f'{u:.10g}']['source_sha256'] and 'NTM' in v['source']
   for r in rd(d/'post'/(row['name']+'_frames.csv')):
    t=float(r['t_s'])
    if 30<=t<=134:
     assert float(r['plate_r_m'])<2.35 and float(r['outer_r_m'])>=2.35
     frames.append(dict(speed=u,t=t,steel=float(r['s01_vm_MPa']),inner=float(r['plate_MPa']),outer=float(r['outer_MPa']),concrete=float(r['c31_Smax_MPa'])))
 x=np.load(io.BytesIO(get(base/'Wind21/native-full-11.4-NTM.npz')))
 assert list(src.values())[-1]==cfg['cases']['11.4']['source_sha256']
 deck=get(base/'W98/jobs/U11P4_NTM_HIST_A100/run.inp')
 assert hashlib.sha256(deck).hexdigest()==json.loads(get(op/'input_review.json'))['wind_sha256']
 parts=deck.split(b'*Amplitude, name=V19_')[1:];assert len(parts)==150
 err=[]
 for p in parts:
  name=p.split(b',')[0].decode()
  ar=np.fromstring(p.split(b'\n',1)[1].split(b'*')[0].replace(b'\r',b'').strip().replace(b'\n',b','),sep=',').reshape(-1,2)
  k=list(x['names']).index(name)
  assert len(ar)==12000 and np.allclose(ar[:,0],x['time_s'],rtol=0,atol=1e-7)
  err.append(np.max(abs(ar[:,1]-x['values'][k]))/max(abs(x['values'][k])))
 print('amplitude_error',max(err));assert max(err)<1e-6
 assert 'COMPLETED SUCCESSFULLY' in json.loads(get(op/'native_evidence.json'))['native']
 for r in rd(op/'native_frames.csv'):
  t=float(r['global_s'])
  if r['step']=='W' and t.is_integer() and 30<=t<=134:
   frames.append(dict(speed=11.4,t=t,steel=float(r['S01_VM']),inner=float(r['in_VM']),outer=float(r['out_VM']),concrete=float(r['C31_P1'])))
 raw=rd(base/'W98/static/inputs/all_56_recomputed_actions.csv')
 fan=rd('../../paper_v18_20261227/inflow36_rows.csv')
 native=[{k:r[k] for k in ('case','speed','seed','yaw_deg','azimuth_deg','wind_class','value')} for r in rd('ctrl6/events.csv') if r['family'] in ['static','wind_common'] and r['metric']=='FL_dM_MNm']
 with zipfile.ZipFile(out/'audit.zip','w',zipfile.ZIP_DEFLATED) as z:
  for name,rows in [('NTM',frames),('steady',raw),('inflow36',fan),('native32',native),('sources',[dict(path=k,sha256=v) for k,v in src.items()])]:z.writestr(name+'.csv',dump(rows))
  z.writestr('input.json',json.dumps(dict(cfg=cfg,channels=len(parts),maximum_normalized_difference=max(err)),indent=2))
else:
 with zipfile.ZipFile('audit.zip') as z:
  frames,raw,fan,native=[list(csv.DictReader(io.StringIO(z.read(f+'.csv').decode('utf-8-sig')))) for f in ['NTM','steady','inflow36','native32']]
peaks=[]
for u in sorted(set(float(r['speed']) for r in frames)):
 a=[r for r in frames if float(r['speed'])==u]
 assert sorted(float(r['t']) for r in a)==list(range(30,135))
 y=dict(speed_mps=u)
 for m in ('steel','inner','outer','concrete'):
  r=max(a,key=lambda r:float(r[m]));y[m+'_MPa']=float(r[m]);y[m+'_s']=float(r['t'])
 peaks.append(y)
assert len(peaks)==5
print('NTM',*peaks,sep='\n')
(out/'joint.csv').write_bytes(dump(peaks))

def match(rows,key,value):
 groups={}
 for r in rows:
  k=tuple(r[c] for c in key);v=float(r[value]);assert v not in groups.setdefault(k,{})
  groups[k][v]=r
 return groups
pairs=[]
for (yaw,az),g in match(raw,['yaw','azimuth'],'speed').items():
 if set(g)!={56,70}:continue
 x,y=[float(g[v]['M_horizontal'])/1e6 for v in [56,70]]
 pairs.append(dict(yaw_deg=yaw,azimuth_deg=az,load56_MNm=x,load70_MNm=y,change_pct=100*(y/x-1)))
assert len(pairs)==20 and len(raw)==56
print('steady',np.percentile([r['change_pct'] for r in pairs],[0,50,100]))
(out/'steady.csv').write_bytes(dump(pairs))
summary=[]
for (kind,seed),g in match(fan,['wind_type','seed'],'speed_mps').items():
 assert set(g)=={9.343881,11.4,19.20214}
 for u,v in itertools.combinations(sorted(g),2):
  r=dict(kind=kind,seed=seed,low=u,high=v)
  for k in ['U_peak_m','A_peak_mps2','M_peak_MNm']:
   r[k+'_pct']=100*(float(g[v][k])/float(g[u][k])-1)
  summary.append(r)
assert len(summary)==36
(out/'openfast.csv').write_bytes(dump(summary))
assert len(native)==32
for kind in sorted(set(r['wind_class'] for r in native)):
 a=[r for r in native if r['wind_class']==kind]
 print(kind,len(a),sorted(set((r['speed'],r['yaw_deg']) for r in a)))
 assert not any(len(g)>1 for g in match(a,['seed','yaw_deg','azimuth_deg'],'speed').values())
