"""Read back solver flags, increments and matched-frame arrays before archiving."""
from pathlib import Path as P
import hashlib,re,json,numpy as np,pandas as pd
from compare_mesh import Data,vm,fsha,base
assert __debug__ and P.cwd().drive.upper()=='D:'
def text(path):return P(path).read_text(encoding='utf-8',errors='replace')
assert 'Abaqus JOB run_dc COMPLETED' in text('dc.log') and 'Abaqus JOB run COMPLETED' in text('solve.log')
assert 'ANALYSIS DATACHECK COMPLETE' in text('run_dc.dat') and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in text('run.sta')
msg=text('run.msg')
assert all(re.search(r'(?m)^\s*0\s+'+s,msg) for s in ['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS'])
def warnings(path):
 v=text(path);assert not re.search(r'(?m)^\s*\*\*\*ERROR',v)
 return [re.sub(r'line \d+:','line N:',t.strip()) for t in v.splitlines() if t.strip().startswith('***WARNING:')]
w=warnings('run_dc.dat')
assert w==warnings('run.dat')==warnings('../NEW21_I8R_R05_A100/run_dc.dat') and len(w)==12
assert 'READ_OK 3' in text('read3v.out') and 'READ_OK 6' in text('read6.out')
inc=[int(l.split()[1]) for l in text('run.sta').splitlines() if re.match(r'^\s*4\s+\d+',l)]
assert inc==list(range(0,27000))
a,b=map(Data,[3,6]);z=np.load('L6/critical.npz')
for part in ['FLANGE_SOLID','SSEG_01','CSEG_31','CSEG_01','CSEG_17','PT_36X15P2']:
 x=np.load('L6/'+part+'_dS.npy',mmap_mode='r')
 for i in [237,240,242,374]:assert np.array_equal(x[i],z[part+'_'+str(i)+'_dS_Pa'])
assert np.max(abs(a.h['response']-pd.read_csv(base/'WE_114_D05/RNA_reference.csv').to_numpy()[:,1:5]))<1e-7
for c in [a,b]:
 keys=[list(map(int,re.search(r'\.(\d+) Int Point (\d+)',s).groups())) for s in c.h['names']]
 i,j=np.array(keys).T-1
 proxy=c.tensors['FLANGE_SOLID'][:,i,j,:].transpose(1,0,2)
 hist=c.h['hist'][:,np.r_[np.arange(0,2700,5),2700],:]
 assert np.allclose(proxy,hist,rtol=1.e-6,atol=1.)
 print('cross-check history',c.L,np.max(abs(proxy-hist)))
assert np.array_equal(a.h['plate_xyz'],b.h['plate_xyz'][:10368])
assert np.array_equal(a.h['plate_conn'][-2304:,4:],b.h['plate_conn'][-2304:,4:])
assert np.array_equal(a.h['plate_conn'][:2304,:4],b.h['plate_conn'][:2304,:4])
df=pd.read_csv('mesh_frames.csv')
assert len(df)==842 and df.notna().all().all()
for k in [3,6]:
 sub=df[df.layers==k]
 assert np.max(abs(sub.time_s-np.r_[np.arange(120,540)/4,134.995]))<1.e-6
 assert (sub.PT_MN.between(48.,50.)).all()
ev=dict(version='Abaqus 2025',input_warnings=12,analysis_warnings=0,errors=0,dc='ANALYSIS DATACHECK COMPLETE',native='THE ANALYSIS HAS COMPLETED SUCCESSFULLY',status='HOLD_RESEARCH_CANDIDATE',wallclock_s=int(re.search(r'(?m)^\s*WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',msg).group(1)),steps=['PT_BALANCE','Gravity','MODAL_30','WE_114_D05'],transient_increments=len(inc)-1,field_frames=541,compared_event_frames=421,field_history_match_count=541*48*6,common_key_frames=[237,240,242,374],peak_mesh_layer_count=[3,6],hashes={p:fsha(p) for p in ['run.inp','run.odb','run_dc.dat','run_dc.msg','dc.log','run.sta','run.msg','run.dat','solve.log','L3/initial.npz','L6/initial.npz','L6/critical.npz','mesh_peaks.csv','mesh_static.csv','mesh_frames.csv']})
P('mesh_evidence.json').write_text(json.dumps(ev,indent=2)+'\n')
print('verified',ev['wallclock_s'])
