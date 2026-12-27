from pathlib import Path
import re,hashlib,csv,json,collections,sys
W=Path('D:/WT52/W98')
orig=W/'static/strain/DMP/IR120_SOLVE/IR120_EWM.dat'
def scan(p):return p.read_text(encoding='utf-8-sig',errors='replace')
def messages(txt,prefix):
 return [re.sub(r'\s+',' ',s).strip().replace('IR120_EWM_STATIC.inp','run.inp') for s in re.findall(r'(?m)^ *\*\*\*'+prefix+r':[^\n]*(?:\n {10,}\S[^\n]*)*',txt)]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readcsv(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check(b,kind):
 assert b in ('GRADE','LOW1','HIGH1','LOW05','HIGH05')
 d=Path(b); p=json.loads(scan(Path('preflight.json')))
 m,=[a for a in p['profiles'] if a['job']==b]
 assert sha(d/'run.inp')==m["sha256"] and sha(d/'abaqus_v6.env')==p['source_env']
 assert sha(W/'read_static.py')==p['read_static']
 assert sha(orig.parent/'IR120_EWM_STATIC.inp')==p['input_base']
 assert p['all_determinants_positive'] and m['minimum_gauss_det_m3']>0 and p['unchanged_topology'] and p['unchanged_nodes_xz']
 info={'job':b,'state':kind,'version':'Abaqus 2025 Standard','input':m['sha256'],'baseline':p['input_base'],'physical_steps':p['steps'],'analysis_limit':'Static screening only. Same inherited warnings do not certify tie, accuracy or safety.'}
 if kind=='input':return
 for a in ['run_dc','run']:
  dc=a=='run_dc'
  dt=scan(d/(a+'.dat')); mt=scan(d/(a+'.msg')); cl=scan(d/('dc.log' if dc else 'solve.log'))
  assert 'Abaqus JOB '+a+' COMPLETED' in cl and 'Abaqus 2025' in cl
  assert ('ANALYSIS DATACHECK COMPLETE' if dc else 'THE ANALYSIS HAS BEEN COMPLETED') in dt
  assert not re.search(r'\*\*\*\s*(ERROR|FATAL|ABORT)',dt+mt+cl,re.I)
  warnings=messages(dt,'WARNING'); notes=messages(dt,'NOTE')
  assert len(warnings)==17 and len(notes)==192 and '17 WARNING MESSAGES ON THE DAT FILE' in dt
  for prefix,new in [('WARNING',warnings),('NOTE',notes)]:
   assert collections.Counter(new)==collections.Counter(messages(scan(orig),prefix)),str(set(new)-set(messages(scan(orig),prefix)))[:750]
  assert not messages(mt,'WARNING')
  assert 'JOB TIME SUMMARY' in mt
  secs=int(re.findall(r'WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',mt)[-1])
  if not dc:
   st=scan(d/'run.sta')
   assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in st
   for term in ('ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS','CUTBACKS IN AUTOMATIC INCREMENTATION'):
    assert re.search(r'(?m)^\s*0\s+'+term,mt)
   assert 'THE ANALYSIS HAS BEEN COMPLETED' in mt
  info[a]={'native_completion':True,'errors':0,'analysis_warnings':None if dc else 0,'input_warning_count':len(warnings),'warnings':warnings,'same_as_reference_except_filename':True,'notes':dict(collections.Counter(notes)),'standard_wallclock_s':secs,'files':{x.name:sha(x) for x in [d/(a+'.dat'),d/(a+'.msg'),d/('dc.log' if dc else 'solve.log')]+([] if dc else [d/'run.sta'])}}
  if kind=='dc':break
 if kind=='verified':
  import numpy as np
  v=d/'verified'; ex=json.loads(scan(v/'extraction.json'))
  assert ex['status']=='EXTRACTED_NATIVE_ODB' and ex['cases']==p['steps'][2:] and [ex[k] for k in ('region_rows','ring_rows','cut_rows')]==[144,144,124]
  z=np.load(v/'stress_base_and_increment.npz',allow_pickle=False)
  assert len(z.files)>5 and all(np.isfinite(z[k]).all() for k in z.files)
  cases=readcsv(W/'static/inputs/selected_static_loads_600rows.csv')
  loads=readcsv(W/'static/inputs/all_56_poses_actual_deck_projection.csv')
  rows=readcsv(v/'case_summary.csv');assert [r['step'] for r in rows]==p['steps'][2:]
  eq=[]
  for row in rows:
   acc=[x for x in cases if x['case_id']==row['step']]; assert len(acc)==150
   target,=[x for x in loads if x['model']=='IR120' and all(float(x[k])==float(acc[0][k]) for k in ('speed_mps','yaw_deg','azimuth_deg'))]
   residual=[]
   for u,s,e in [('F','RF_','_N'),('M','M_','_Nm')]:
    demand=np.array([float(target['base_'+u+i+e]) for i in 'XYZ'])
    support=np.array([float(row[s+i+e]) for i in 'XYZ'])
    residual.append(float(np.linalg.norm(demand+support)/np.linalg.norm(demand)))
   eq.append([b,row['step'],*residual])
   assert max(residual)<1e-5
  with (d/'balance.csv').open('w',newline='') as f:
   w=csv.writer(f);w.writerow(['model','case','relative_force_residual','relative_moment_residual']);w.writerows(eq)
  info.update(extraction=ex,verification_files={x.name:sha(x) for x in sorted(v.iterdir()) if x.is_file()},balance=eq)
 assert kind in ['dc','solved','verified']
 (d/('audit_'+kind+'.json')).write_text(json.dumps(info,indent=2),encoding='utf8')
 print(b,kind,'OK',secs,info.get('balance',''))
if __name__=='__main__':check(*sys.argv[1:])
