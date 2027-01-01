"""Recompute the tower moment histories shown in the meeting example, with independent checks."""
from analyse import *
import math
rows0=rows(out/'A90_fixed.csv')
sel={r['rule']:r for r in rows0 if r['key']=='W50_30_8D05'}
assert len(sel)==4
eq=next(r for r in rows(base/'input_manifest63.csv')if r['record_id']=='D05'and r['scenario']=='I8D')
g=loadrec(eq);q=seismic([np.load('A90_extract/'+v+'_GU.npy',mmap_mode='r')for v in ('PX','PZ')],g)
q+=np.load('AW_to_A.npy')@np.load('AW90_extract/W50_GU.npy',mmap_mode='r')[:,6000:6000+len(q[0])].astype(float)
m=np.load('A90_operators.npz')['M'][:,146,1:]
v={}
for k,i in [('first30',list(range(30))),('frequency',list(range(32))),('mass',list(range(30))+[36,45]),('section',list(range(30))+[36,37]),('ref90',list(range(90)))]:
 z=m[i].T@q[i];y=np.hypot(*z)
 val=float(sel[k]['pred_peak']if k!='ref90'else sel['mass']['p90'])
 assert abs(val-y.max())<1.e-7
 v[k]=y;print(k,30+y.argmax()/200.,y.max())
result=[dict(t_s=30+j/200,**{k:float(y[j])for k,y in v.items()})for j in range(12480,12881)]
csvout('example.csv',result)
