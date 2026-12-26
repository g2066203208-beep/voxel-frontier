"""Read existing run evidence, without generating decks or invoking Abaqus. Run from stage1_20261226."""
import csv,hashlib,io,json,re
from pathlib import Path as P
import numpy as np
from collections import Counter,defaultdict
assert __debug__
B=P('..'); W=P('../../../W98'); K=B/'package'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvrows(p):
 with P(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def js(p):return json.loads(P(p).read_text(encoding='utf-8-sig'))
def dump(rows,path):
 with open(path,'w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def readinput(r):
 p=K/r['input_file']; assert sha(p)==r['input_sha256']
 blocks=p.read_text('ascii').strip().split('*Amplitude, name=PE_')
 assert not blocks[0] and len(blocks)==3
 n=int(r['npts']);dt=float(r['dt_s']);g=[]
 for ax,b in zip('XZ',blocks[1:]):
  head,tail=b.split('\n',1);assert head.startswith(ax+',')
  a=np.loadtxt(io.StringIO(tail),delimiter=',');assert a.shape==(n,2) and np.isfinite(a).all()
  assert abs(a[0,1])<1e-10 and np.max(abs(a[:,0]-np.arange(n)*dt))<1e-8
  g.append(a[:,1])
 z=np.stack(g,axis=1)
 ev,net,station=r['source_record'].split('.')[:3]
 c,=[x for x in csvrows(K/'selected_catalog_metadata.csv') if (x['esm_event_id'],x['network_code'],x['station_code'])==(ev,net,station)]
 az=np.deg2rad([float(c['u_azimuth_deg']),float(c['v_azimuth_deg'])])
 rot=np.column_stack([np.sin(az),-np.cos(az)])
 assert np.allclose(rot@rot.T,np.eye(2),atol=1e-12)
 assert abs(np.max(abs(z@rot.T))-float(r['target_instrument_PGA_mps2']))<1e-8
 assert np.max(abs(np.max(abs(z),axis=0)-[float(r['PGA_X_mps2']),float(r['PGA_Z_mps2'])]))<1e-8
 return z
manifest=csvrows(K/'input_manifest63.csv')
assert len(manifest)==len(set(t['input_sha256'] for t in manifest))==63
scenes=sorted(set(t['scenario'] for t in manifest));assert len(scenes)==9
match=[];out={};npts=0
for letter in 'FDR':
 group=[r for r in manifest if r['scenario'].endswith(letter)]
 for j in range(1,8):
  batch=sorted([r for r in group if r['record_id']==letter+'%02d'%j],key=lambda r:r['scenario'])
  assert len(batch)==3 and len(set(r['source_record'] for r in batch))==1
  ref=batch[-1];assert ref['scenario']=='I8'+letter
  g=readinput(ref)
  for r in batch:
   z=readinput(r) if r!=ref else g
   k=float(r['scale'])/float(ref['scale'])
   assert r['coordinate']==ref['coordinate'] and r['dt_s']==ref['dt_s'] and z.shape==g.shape
   err=np.max(abs(z-k*g));npts+=len(z)
   match.append(dict(case_id=r['case_id'],same_record_reference=ref['case_id'],n=len(z),dt_s=r['dt_s'],instrument_pga_mps2=r['target_instrument_PGA_mps2'],max_global_component_mps2=np.max(abs(z)),scale_ratio=k,max_abs_error_mps2=err,sha256=r['input_sha256'],status=r['status']))
assert len(set(r['source_record'] for r in manifest))==21
assert len(set(r['coordinate'] for r in manifest))==1
out.update(input_files_verified=len(match),time_pairs=npts,record_series=21,common_source_across_FDR=0,max_input_residual_mps2=max(float(r['max_abs_error_mps2']) for r in match))
out['spectral_checks']={k:[r['scenario'] for r in csvrows(K/'suite_diagnostics.csv') if r[k]=='True'] for k in ('global_rotD50_screen_20pct','both_directions_screen_20pct')}
out['by_scenario']={k:dict(n=sum(x['scenario']==k for x in manifest),target_component_peak_mps2=next(float(x['target_instrument_PGA_mps2']) for x in manifest if x['scenario']==k),ratio_to_I8=sorted(set(round(x['scale_ratio'],11) for x in match if x['case_id'].startswith('NEW21_'+k+'_')))) for k in scenes}
# Verify the full screen deck hashes without creating jobs or writing decks.
template=(B/'NEW21_I8R_R01_A100'/'run.inp').read_bytes()
im=template.index(b'*Amplitude, name=PE_X')
start=template.index(b'*Step, name=PT_BALANCE')
dst=template.index(b'*Step, name=E_NEW21')
end=template.index(b'*Output, field, op=NEW',dst)
assert template[im:start]==(K/'inputs/NEW21_I8R_R01.inc').read_bytes()
deckrows={a['case_id']:a for a in csvrows(K/'screen_receipts.csv') if a['model']=='A100'}
assert len(deckrows)==63
for a in manifest:
 cid=a['case_id'];r=deckrows[cid]
 h=hashlib.sha256(template[:im])
 h.update((K/a['input_file']).read_bytes())
 h.update(template[start:dst])
 h.update(template[dst:end].replace(b'E_NEW21_I8R_R01',r['step'].encode('ascii')).replace(b'0.005,71.895',('0.005,%.3f'%float(a['end_s'])).encode('ascii')))
 assert h.hexdigest()==r['physics_prefix_sha256'],cid
 h.update(template[end:]);assert h.hexdigest()==r['deck_sha256'],cid
out['matched_A100_screen_decks']=len(deckrows)
out['XZ_larger_peak_differs_from_instrument']=[r['case_id'] for r in match if abs(r['max_global_component_mps2']-float(r['instrument_pga_mps2']))>1e-8]

sources=csvrows('source7.csv');cases=js('archive7.json')['cases'];assert len(sources)==len(cases)==7
parts=0;groups=0;ids=set()
for r in sources:
 k='NEW21_I8R_'+r['record']+'_A100';d=B/k
 receipt=next(x for x in cases if x['key']==k)
 assert r['INP']==receipt['hash_inp']==sha(d/'run.inp')
 assert sha(d/'verified/RNA_reference.csv')==r['RNA'] and sha(d/'base_motion.csv')==r['motion']
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text() and 'Abaqus JOB run COMPLETED' in (d/'solve_console.log').read_text()
 assert r['ODB']==receipt['hash_odb']==next(x['sha256'] for x in js(d/'released.json')['removed'] if x['name']=='run.odb')
 for g in receipt['archives']:
  assert sha(d/g['name'])==g['sha256'];groups+=1
  for x in g['parts']:
   assert x['id'] and x['id'] not in ids and sha(d/x['name'])==x['sha256'] and (d/x['name']).stat().st_size==x['bytes']
   ids.add(x['id']);parts+=1
out.update(I8R_verified=7,packages=groups,parts=parts,drive_recheck='local hashes vs prior remote receipts; no new remote download')
wmeta=[r for r in csvrows('pairs22.csv') if r['case'].startswith('U')]
assert len(wmeta)==15
records=[]
for r in wmeta:
 case=r['case'];d=W/'screen'/case
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
 assert sha(d/'verified/RNA_reference.csv')==r['rna_sha'] and r['inp']==js(d/'verified/summary.json')['source_deck_sha256']
 src=W/('17735906936' if case.startswith('U50') else '17734864929')
 p=next(e for e in csvrows(src/'wind_screen.csv') if e['case_id']+'_A100'==case)
 assert p['input_npz_sha256']==r['input_sha']
 records.append(p)
out['wind_dynamics']={}
for s in ['40','50']:
 rows=[r for r in records if r['speed_mps']==s];t=defaultdict(set)
 for r in rows:t[r['bts_sha256']].add(int(r['yaw_deg']))
 out['wind_dynamics'][s]=dict(n=len(rows),yaw=sorted(set(int(r['yaw_deg']) for r in rows)),same_field_opposite_yaw_pairs=sum(any(y>0 and -y in v for y in v) for v in t.values()))
select={(r['case_id'],r['speed_mps'],r['yaw_deg'],r['azimuth_deg']) for r in csvrows(W/'static/inputs/selected_static_loads_600rows.csv')}
st=W/'static/strain/DMP/A100_SOLVE'
assert {r[0] for r in select}=={r['step'] for r in csvrows(st/'verified/case_summary.csv')}
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (st/'A100_EWM.sta').read_text()
out['static_speed_yaw_azimuth']={r[0]:list(r[1:]) for r in sorted(select)}
out['wind_queue_A100_dynamic']=dict(Counter(r['speed_mps'] for r in csvrows(W/'queueA100.csv')))
out['wind_DC_state']=dict(Counter(r['state'] for r in csvrows(W/'dc98.csv')))
def keys(rows,a,t):
 k={(r['eq'],r['wind'],int(r[a]),int(r[t]) if t else 30) for r in rows}
 assert len(rows)==len(k)
 return k
a=csvrows('angles_40.csv')+csvrows('angles_50.csv')
p=csvrows('polarity.csv');m=csvrows('plate48_wind_R05.csv')
u=keys(a,'deg',None);v=keys(p,'angle_deg','onset_s');mm=keys(m,'deg',None)
assert mm.issubset(u) and len(mm)==360 and len(u)==2520 and len(v)==630 and len(u&v)==210
assert all(x[0]=='R05' for x in mm)
pp={(r['eq'],r['wind'],int(r['angle_deg'])):r for r in p if int(r['onset_s'])==30}
err=max(max(abs(float(r['U'])-float(q['U_m'])),abs(float(r['A'])-float(q['A_mps2']))) for r in a if (q:=pp.get((r['eq'],r['wind'],int(r['deg'])))))
assert err<1e-6
out.update(orientation_grid=len(u),onset_grid=len(v),overlap=len(u&v),union_before_refinement=len(u|v),R05_flange_subset=len(mm),monitors=dict(Counter(r['region'] for r in csvrows('monitors.csv'))),overlap_max_csv_delta=err)
out['notes']='Counts apply to stated datasets, not all thesis versions. Union excludes 1-degree refinements. No new native solves or design acceptance.'
dump(match,'audit_inputs63.csv')
P('audit_stage1.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(out['time_pairs'],out['max_input_residual_mps2'],out['wind_dynamics'],out['union_before_refinement'],out['overlap_max_csv_delta'],parts)
print({k:v['ratio_to_I8'] for k,v in out['by_scenario'].items()})