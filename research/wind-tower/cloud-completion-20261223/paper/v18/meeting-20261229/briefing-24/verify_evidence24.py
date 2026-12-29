# -*- coding:utf-8 -*-
from pathlib import Path as P
import json,hashlib,csv,io,re,zipfile,sys,shutil,os
from zipfile import ZipFile,ZIP_DEFLATED
from collections import Counter
base=P(sys.argv[1])if len(sys.argv)>1 else P('D:/WT52/WE50_R05_7308_20261229')
pilot=P(sys.argv[2])if len(sys.argv)>2 else P('../../..')
saved=P('proof24');saved.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as fd:return list(csv.DictReader(fd))
def write(f,L):
 with (saved/f).open('w',encoding='utf-8-sig',newline='')as fd:
  a=csv.DictWriter(fd,fieldnames=L[0].keys());a.writeheader();a.writerows(L)
def save(p,d): (saved/p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
def result(f,s):
 q=f.read_text(errors='replace');assert s in q;return q
proof={};tab=[];detail=[];proofcsv=[];proofgeo=[];phash=[];recorded={};config=obj(base/'inputs.json')['cases']['W06']
for k in ('BASE','STEEL40','CONC10','C70','W06'):
 p=base/k;table=rows(p/'data/peaks.csv');peaks={r['region']:r for r in table if r['scope']=='post_onset' and r['source']=='all_IP'}
 raw=obj(p/'data/readback.json');photos=obj(p/'native/native.json')
 assert len(photos)==(9 if k=='W06'else 5)
 for q in photos:
  f=p/'native'/q['filename']; r=peaks[q['region']]
  assert f.read_bytes()[:4]==b'\x89PNG'and abs(float(r['signed_MPa'])-q['MPa'])<.001
  assert float(r['time_s'])==q['t_s']and int(r['element'])==q['element']and int(r['ip'])==q['ip']
  phash.append({**q,'sha256':sha(f)})
 for key,r in peaks.items():
  tab.append({x:r[x] for x in ['case','region','part','element','ip','frame','time_s','signed_MPa','r_m','height_m','theta_deg']})
 recorded[k]={a:float(v['signed_MPa'])for a,v in peaks.items()}
 if k not in ['BASE','C70']:
  rec=obj(p/'solved.json'); dc=obj(p/'dc_ok.json')
  inp=sha(p/'run.inp'); assert inp==rec['sha256']
  assert rec['analysis_warnings']==rec['errors']==0
  msg=result(p/'run.msg','THE ANALYSIS HAS BEEN COMPLETED')
  sta=result(p/'run.sta','THE ANALYSIS HAS COMPLETED SUCCESSFULLY')
  dat=result(p/'run.dat','WARNING MESSAGES ON THE DAT FILE')
  assert re.search(r'\s0\s+ERROR MESSAGES',msg)and re.search(r'\s0\s+WARNING MESSAGES DURING ANALYSIS',msg)
  assert len(rec['warnings'])==12 and re.search(r'12\s+WARNING MESSAGES ON THE DAT FILE',dat)
  result(p/'run.log','Abaqus JOB run COMPLETED');result(p/'run_dc.log','Abaqus JOB run_dc COMPLETED')
  native_frames=raw.get('frames',raw.get('frames_checked'))
  if k=='W06':
   assert config['sha256']==inp and rec['increments']==35999 and native_frames==3601
   assert all(float(c['time_s'])==88.5 for a,c in peaks.items()if a in ['inner','outer','S01','C31'])
  else:
   geom=obj(p/'wall.json');assert inp==geom['sha256'] and geom['base_sha']==sha(pilot/'stage1_synthesis_20261226/run.inp')
   assert rec['increments']==26999 and native_frames==421
   for line in geom['profile']:proofgeo.append(dict(case=k,**line))
  files={q:sha(p/q)for q in ['run.inp','run.dat','run.sta','run.msg','run.log','run_dc.log','run_dc.dat','solved.json','native/native.json','data/peaks.csv','data/history.csv']}
  proof[k]=dict(solver=rec['solver'],increments=rec['increments'],preprocessing_warnings=rec['warnings'],analysis_warnings=0,errors=0,dc_completed=True,solve_completed=True,frames_checked=native_frames,sha256=files,status_evidence=[q.strip()for q in msg.splitlines()[-50:]if any(t in q for t in ['HAS BEEN COMPLETED','WARNING MESSAGES DURING',' ERROR MESSAGES'])])
  if k!='W06':proof[k].update(added_mass_kg=geom['physical_delta_kg'],section_stress_fixed_moment_estimate_pct=geom['nominal_cut_bending_change_pct'])
for k in ('STEEL40','CONC10','C70'):
 for a in ['S01','inner','outer','C31','compression','strand']:
  v=recorded[k][a];u=recorded['BASE'][a];detail.append(dict(case=k,region=a,reference_MPa=u,trial_MPa=v,delta_pct=(v/u-1)*100))
write('wall_effects.csv',detail);write('geometry_sections.csv',proofgeo);write('replayed_peaks.csv',tab);save('native_receipts.json',proof);save('map_provenance.json',phash)
v25=obj(base/'wind25/verified.json');assert len(v25)==60
for rec in v25:assert sha(base/'wind25'/rec['file'])==rec['sha256']
save('wind25_sources.json',[v for v in v25 if re.fullmatch(r'(NTM|ETM)_04_(concrete|outer|steel)\.png',v['file'])])
runwind=rows(pilot/'phase1_final_20261227/finish_20261228/ctrl6/wind_inputs.csv')
print(Counter((z['speed_mps'],z['status'])for z in runwind))
eq=rows(pilot/'phase1_final_20261227/finish_20261228/ninea/cases.csv');assert len(eq)==63 and sum(e['native_check']=='True'for e in eq)==9
sel=[z for z in rows(base/'screen7308.csv')if z['wind_id']=='26'and z['onset']=='30'and z['angle']=='180'and z['record']=='R05'];assert len(sel)==3
write('strong_combined_monitor.csv',sel);write('rare_seismic_original.csv',[q for q in eq if q['record']=='R05'])
q=next(z for z in sel if z['intensity']=='8')
for z in rows(base/'W06/data/peaks.csv'):
 if z['scope']=='matched_grid'and z['source']=='monitor'and z['region'] in ['inner','outer','S01','C31']:
  assert abs(float(z['signed_MPa'])-float(q['full_'+z['region']]))<.002
for n,f in [('baseline_sensitivity.csv','stage2_joint_20261227/localE_20261228/summary/peaks.csv'),('concrete_grade.csv','stage2_isolation_20261229/concrete/results/compare.csv'),('paired_flange.csv','stage2_identification_20261226/legacy_paired.csv'),('wind_cases.csv','phase1_final_20261227/finish_20261228/ctrl6/wind_inputs.csv')]:
 shutil.copyfile(pilot/f,saved/n)
shutil.copyfile(base/'wind25/recovered.csv',saved/'wind25_recovered.csv')
for k in ['BASE','C70','STEEL40','CONC10','W06']:
 s=base/k/'data';shutil.copyfile(s/'peaks.csv',saved/(k+'_peaks.csv'))
 if k not in ('BASE','C70'):shutil.copyfile(s/'history.csv',saved/(k+'_history.csv'))
print('verified',len(phash),len(tab),len(detail),len(geometry)if 'geometry'in globals()else len(proofgeo))
for f in ['comparison_24.zip','reproduce_24.zip','evidence_24.zip']:
 with ZipFile(f,'w',ZIP_DEFLATED,compresslevel=8)as z:
  if f.startswith('comparison'):
   for q in [P('audit_combination.py'),P('era5-wind-bins.csv'),*P('coefficient_evidence').glob('*')]:z.write(q,q.as_posix())
  if f.startswith('reproduce'):
   z.writestr('defence24.mjs',P('defence24.mjs').read_text(encoding='utf-8-sig').replace('梁羽_钢混塔筒论文进展_12月29日.pptx','LiangYu_progress_20261229.pptx'))
   for q in ['meeting_ready.data.json','index16.data.json','defence24.data.json','defence24.sig.json','../minutes_31/answers_24.psv','../minutes_31/build_24.py']:z.write(q,P(q).name)
   with ZipFile('archive20261229/fields.zip')as o:
    for q in o.namelist():z.writestr(q,o.read(q))
   for q in P('indexAssets').glob('*.png'):z.write(q,q.as_posix())
  if f.startswith('evidence'):
   for q in [P('verify_evidence24.py'),*saved.glob('*')]:z.write(q,q.name)
 with ZipFile(f)as z:assert not z.testzip()
 print(f,P(f).stat().st_size)
