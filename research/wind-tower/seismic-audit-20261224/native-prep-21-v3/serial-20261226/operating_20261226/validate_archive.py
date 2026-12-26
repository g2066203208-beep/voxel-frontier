"""Cross-read the retained fields, original solver receipts, signed comparison and published tables."""
from pathlib import Path as P
import numpy as np, pandas as pd, json, hashlib,re
from zipfile import ZipFile
from read_operating import fsha
assert __debug__
info=json.loads(P('input_review.json').read_text())
assert fsha('run.inp')==info['run_sha256']
q=pd.read_csv('native_qc.csv')
assert q.normalized_max.max()<1.e-4 and q[q.test.str.endswith('before')].max_difference.max()==0
assert len(pd.read_csv('native_regions.csv'))==324
frames=pd.read_csv('native_frames.csv')
assert frames.shape[0]==1263
steps=info['steps']
critical={}
with np.load('whole_frames.npz') as a:
 p=[k[:-9] for k in a if k.endswith('_elements')]
 assert len(p)==37
 errors={}
 for size,unit in [('S_Pa','Pa'),('U_m','m')]:
  n=0;peak=0.
  for f in p:
   b=a[f+'_G_'+size]
   assert np.isfinite(b).all()
   for i in [237,240,242,374]:
    e,w,c=[a[f+'_'+k+'_'+str(i)+'_'+size].astype(float) for k in ['E','W','WE']]
    assert b.shape==e.shape==w.shape==c.shape and np.isfinite(e+w+c).all()
    peak=max(peak,float(abs(c-w-e).max()));n+=e.size
  errors[unit]=dict(compared=n,max_difference=peak)
 assert errors['Pa']['max_difference']<40 and errors['m']['max_difference']<.00001
 print(errors)
 for f,d in zip('E W WE'.split(),steps):
  with np.load(P(d)/'critical.npz') as clip:
   critical[d]=clip['frames'].tolist()
   for idx in clip['frames']:
    i=list(clip['frames']).index(idx)
    if f=='WE':
     for p0 in ['FLANGE_SOLID','SSEG_01','CSEG_31','CSEG_17']:
      for field in ['S_Pa','U_m']:assert np.array_equal(clip[p0+'_d'+field][i],a[p0+'_WE_'+str(idx)+'_'+field])
  for stem,mul in [('base_reactions',3),('joint_ring_differences',2),('ring_history',72),('section_resultants',143),('region_stress_frames',36),('PT_stress_frames',1)]:
   data=pd.read_csv(P(d)/(stem+'.csv'))
   n=421 if f=='E' else 541
   assert (data.groupby('frame').size()==mul).all() and len(data)==n*mul
  x=json.loads((P(d)/'summary.json').read_text())
  assert x['missing_RF_frames']==x['missing_strain_frames']==0 and x['status']=='EXTRACTED'
  assert x['RNA']['samples']==(21000 if f=='E' else 27000)
for tag in ['logs']+steps:
 desc=json.loads(P('list_'+tag+'.json').read_text())
 assert fsha(desc['zip'])==desc['sha256']
 assert hashlib.sha256(b''.join(P(k['name']).read_bytes() for k in desc['parts'])).hexdigest()==desc['sha256']
 with ZipFile(desc['zip']) as z:assert z.testzip() is None
def lines(fn):return P(fn).read_text(errors='replace').splitlines()
assert any('Abaqus JOB run COMPLETED' in s for s in lines('solve.log'))
assert any('Abaqus JOB run_dc COMPLETED' in s for s in lines('dc.log'))
def warns(fn):
 a=lines(fn);ret=[]
 for i,l in enumerate(a):
  if not l.strip().startswith('***WARNING:'):continue
  v=l.strip()
  for p in a[i+1:i+13]:
   if not p.strip() or p.lstrip().startswith('*') or p.startswith('  *'):break
   v+=' '+p.strip()
  ret.append(' '.join(v.split()))
 return ret
w=warns('run_dc.dat');assert len(w)==14 and w==warns('run.dat')
evidence=dict(version='Abaqus 2025',job='run',model='A100',datacheck='ANALYSIS DATACHECK COMPLETE',native='THE ANALYSIS HAS COMPLETED SUCCESSFULLY',solver_wallclock_s=int(re.search(r'(?m)^\s*WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',P('run.msg').read_text()).group(1)),input_warnings=w,analysis_errors=0,analysis_warnings=0,sha256={k:fsha(k) for k in ['run.inp','run.odb','run_dc.dat','run_dc.msg','dc.log','run.dat','run.msg','run.sta','solve.log','whole_frames.npz','native_frames.csv','native_qc.csv']},record_status='HOLD_RESEARCH_CANDIDATE',whole_frame_check=errors,critical_fields=critical,frame_count=[421,541,541],region_count=37,ring_count=72,cut_count=143,pt_count=36,max_normalized_difference=q.normalized_max.max())
P('native_evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
print('Verified',len(w),'input warnings',critical)
