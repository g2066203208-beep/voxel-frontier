from pathlib import Path
import runpy
s=runpy.run_path(str(Path(__file__).with_name('study_local.py')))
import pandas as pd,numpy as np,json
o=s['out'];J=np.load(o/'joint_modes.npz');weights=J['weights'];a=np.array(next(iter(json.loads((o/'contact_area_history.json').read_text()).values())))
def score(g):return ((g<=0)*weights).sum(axis=(1,2))
rows=[]
for i in [0,1]:
 d=np.load(o/f'joint_native_{i}.npz');t,ix=np.unique(d['time'],return_index=True)
 Q=np.column_stack([np.interp(t,np.arange(len(s['q']['NTM']))*.005,v) for v in s['q']['NTM'].T]);g0=d['gap0'];obs=d['opening'][ix];p=d['pressure'][ix]
 for name,g in [('native_COPEN',obs),('native_matched_U',g0+d['jump'][ix]),('modal_matched_U',g0+(Q@J['jump_modes'].reshape(30,-1)).reshape(-1,48,3))]:
  for j,ts in enumerate(t):
   rows.append(dict(odb=i,time_s=ts,method=name,area_secant_node_pct=score(g)[j]*100,area_native_CAREA_pct=np.interp(ts,a[:,0],100*a[:,1]/a[0,1]) if i==1 else None,peak_positive_gap_mm=max(0,g[j].max()*1000),native_nodes_positive=int((obs[j]>0).sum()),node_sign_disagreements=int(((g[j]>0)!=(obs[j]>0)).sum()),max_gap_error_mm=1000*np.max(abs(g[j]-obs[j]))))
pd.DataFrame(rows).to_csv(o/'joint_gap_test.csv',index=False)
print(pd.DataFrame(rows).query('odb==1 and time_s==5').to_string(index=False));print(a.shape,[(x,a[np.flatnonzero(a[:,1]<=(1-x/100)*a[0,1])[0],0]) for x in [.1,1,5,10]])
