"""python study_local.py R56_ALL_CASES_DELIVERY.zip extracted_R57_MODAL_SCREEN_V2"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,ast,hashlib,json,itertools,time
import numpy as np,pandas as pd
out=Path(__file__).resolve().parent;v2=Path(sys.argv[2]).resolve()
text=(v2/'study.py').read_text(encoding='utf8');sc={'__file__':str(v2/'study.py')}
exec(compile(text[:text.index('dt=.005; orders=')],'<v2-inputs>','exec'),sc)
sc['dt']=dt=.005
exec(compile(text[text.index('r55=json.loads'):text.index('for k,y in mom.items()')],'<v2-moments>','exec'),sc)
z=np.load(out/'section_modes.npz');assert np.allclose(z['frequencies'],sc['m']['freq'])
E=195000. # MPa
ch=z['ends'][:,1]-z['ends'][:,0];L=np.linalg.norm(ch,axis=1)
base=z['base_S11']/1e6
B=z['modal_chords'];labels=z['labels']
def stress(du):
 projected=np.einsum('tij,ij->ti',du,ch)/L**2
 ratio2=2*projected+np.sum(du**2,axis=2)/L**2
 return E*projected,.5*E*np.log1p(ratio2)
def modal(k):
 w=k in sc['wind'];src=sc['wind'][k] if w else sc['quake'][k]
 t=np.arange(round(src[0][-1]/dt)+1)*dt
 q=[]
 for j,om in enumerate(sc['omega']):
  force=np.interp(t,src[0],src[1][j]) if w else -src[1].T@sc['gamma'][j]
  q.append(sc['state'](force,om,.01,dt)[:,0])
 return np.array(q).T
q={k:modal(k) for k in [*sc['wind'],*sc['quake']]}
def delta(Q,n):return (Q[:,:n]@B[:n].reshape(n,-1)).reshape(-1,len(labels),3)
# Compare local modes against every strand and all wind history samples, without fitting.
h=json.loads((out/'history.json').read_text());ids=sorted(h,key=lambda k:int(k.split('-1.')[1].split()[0]))
assert [int(k.split('-1.')[1].split()[0]) for k in ids]==list(labels)
t=np.array(h[ids[0]])[:,0];assert all(np.array_equal(np.array(h[k])[:,0],t) for k in ids)
actual=np.array([np.array(h[k])[:,1] for k in ids]).T/1e6
u,indices=np.unique(t[::-1],return_index=True);actual=actual[len(t)-1-indices];t=u
assert np.max(abs(actual[0]-base))<.001
actual-=actual[0].copy()
Q=np.column_stack([np.interp(t,np.arange(len(q['NTM']))*dt,v) for v in q['NTM'].T]);pred=stress(delta(Q,30))
cal=[]
for method,mat in zip(['linear','chord_log'],pred):
 for j,id in enumerate(labels):
  cal.append(dict(method=method,element=id,ODB_abspeak=max(abs(actual[:,j])),model_abspeak=max(abs(mat[:,j])),max_abs_error=max(abs(mat[:,j]-actual[:,j]))))
pd.DataFrame(cal).to_csv(out/'wind_validation.csv',index=False)
obs=stress(z['observed_chords']);target=(z['S11']-z['base_S11'])/1e6
receipt=dict(history_end_s=t[-1],unique_times=len(t),direct_field_times=z['time'].tolist(),direct_field_max_error_MPa=[float(np.max(abs(v-target))) for v in obs],native_max_abs_increment_MPa=float(np.max(abs(actual))),wind_model_max_abs_timepoint_error_MPa=[float(np.max(abs(v-actual))) for v in pred],native_mean_at_peak_MPa=float(np.mean(actual[np.argmax(abs(actual).max(axis=1))])))
results=[];windrows=[]
M=sc['mom'];ref=pd.read_csv(v2/'base_moment.csv').set_index('case')
for w,e in itertools.product(sc['wind'],sc['quake']):
 tick=6000;N=len(q[e]);Q=q[w][tick:tick+N]+q[e];mwind=M[w][tick:tick+N];m=mwind+M[e];rm=np.linalg.norm(m,axis=1)/1e6;mag=np.linalg.norm(mwind,axis=1)/1e6
 full=max(max(rm),np.max(np.linalg.norm(M[w][:tick],axis=1))/1e6)
 assert np.isclose(full,ref.at[w+'_'+e,'M_resultant_MNm'],atol=1e-7,rtol=0)
 for n in (10,20,30):
  for method,mat in zip(['linear','chord_log'],stress(delta(Q,n))):
   for window,end in [('own',N),('common',16000)]:
    v=mat[:end];mags=rm[:end];j=int(np.argmax(mags));ij=np.unravel_index(np.argmax(v),v.shape);total=base+v;it=np.unravel_index(np.argmax(total),v.shape)
    results.append(dict(wind=w,eq=e,modes=n,method=method,window=window,duration_s=(end-1)*dt,M30_MNm=mags[j],M30_t_after_s=j*dt,wind_only_M_at_peak=mag[j],seismic_M_at_peak=np.linalg.norm(M[e][j])/1e6,strand_peak_increment_MPa=v[ij],strand_element=int(labels[ij[1]]),strand_t_after_s=ij[0]*dt,strand_increment_at_Mpeak=v[j].max(),peak_total_S11_MPa=total[it],total_peak_element=int(labels[it[1]])))
pd.DataFrame(results).to_csv(out/'local_cases.csv',index=False)
receipt['input_SHA256']={str(f.name):hashlib.sha256(f.read_bytes()).hexdigest() for f in [v2/'study.py',v2/'simple_modes.npz',v2/'participation.txt',Path(sys.argv[1]),out/'section_modes.npz']};(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(receipt);print(pd.DataFrame(results).query("modes==30 and window=='own' and method=='chord_log' and wind=='1ETM'").to_string(index=False))
