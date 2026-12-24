from pathlib import Path
import hashlib,json,zipfile,sys,csv
p=Path.cwd()
j=json.load(open('job.json'))
assert p.name==j['case_id']+'_'+j['model']
e=Path(sys.argv[1] if len(sys.argv)>1 else 'extracted')
s=json.load(open(e/'summary.json'))
assert s['status']=='EXTRACTED' and s['source_deck_sha256']==j['deck_sha256']
assert abs(s['field_last_s']-j['duration_s'])<.001
assert s['ring_count']==72 and s['reference_cut_count']==143
n=s['field_frames']
assert n==1+int(-(-round(j['duration_s']*1000)//round(j['field_interval_s']*1000)))
for name,m in dict(section_resultants=143,ring_history=72,joint_ring_differences=2,base_reactions=3,region_stress_frames=36,PT_stress_frames=1).items():
 with open(e/(name+'.csv'),'rb') as f:
  next(f)
  count=sum(1 for _ in f)
  assert count==n*m,(name,count,n*m)
import numpy as np
with np.load(e/'extra.npz',allow_pickle=False) as data:
 assert data['total_kN'].shape==(n,36)
 assert data['history_raw_Pa'].shape[0]==48 and data['history_raw_Pa'].shape[-1]==6
 assert np.isfinite(data['history_raw_Pa']).all()
 assert abs(data['stress_time_s'][-1]-j['duration_s'])<.001
 assert np.all(np.diff(data['stress_time_s'])>0)
 ref=np.loadtxt(e/'PT_stress_frames.csv',delimiter=',',skiprows=1)
 assert np.allclose(ref[:,-1],data['total_kN'].sum(1)/1000,atol=1.e-5)
 assert np.allclose(data['time_s'],ref[:,1])
assert s['RNA']['samples']==1+round(j['duration_s']/.005)
assert len(s['initial']['modal_frequencies_Hz'])==30
assert abs(s['RNA']['last_s']-j['duration_s'])<.001
with open(e/'critical_stress_peaks.csv') as f:
 regions=set(row['region'] for row in csv.DictReader(f))
 assert {'CSEG_31','SSEG_01','FLANGE_R_LT_2P35','FLANGE_R_GE_2P35','PT_36X15P2'}<=regions

a=p.parent.parent/(p.name+'.zip')
with zipfile.ZipFile(a,'x',8,compresslevel=3) as z:
 z.write(p.parent.parent/'wind_read.py','wind_read.py')
 for f in [*e.glob('*'),Path('run.sta'),Path('run.dat'),Path('run.msg'),Path('job.json'),Path('datacheck_receipt.json'),Path('run_dc.dat'),Path('run_dc.msg'),Path('production.log'),Path('extract_full_v2.py'),*Path('geometry').glob('*')]:
  if f.is_file():z.write(f,str(f))
with zipfile.ZipFile(a) as z:assert z.testzip() is None
print(a,a.stat().st_size,hashlib.sha256(a.read_bytes()).hexdigest())

