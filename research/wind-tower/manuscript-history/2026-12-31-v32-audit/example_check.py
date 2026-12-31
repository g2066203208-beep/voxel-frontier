"""Single worked example and summary checks for the time-block audit."""
import csv,sys,numpy as np
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else 'source_v32')
a=list(csv.DictReader(open('intervals.csv')))
v=np.load(root/'inputs/stress_frontier.npz')
assert sum(int(r['n'])for r in a)==344430
for name,b in [('all',a),('equal',[r for r in a if r['old']==r['joint']])]:
 print(name,len(b),[sum(int(x[k])for x in b)for k in ('old','joint','add_locked','both')],sum(float(r['old_pct'])>1 for r in b),sum(int(r['both'])>int(r['joint'])for r in b))
 print('conflicts among original failures',sum(float(r['old_pct'])>1 and int(r['both'])>int(r['joint'])for r in b))
fail=[x for x in a if float(x['old_pct'])>1]
assert len(fail)==191 and sum(x['worst_channel']=='outer' for x in fail)==174
allow=sum(int(r['joint'])-int(r['old']) for r in a)
for x in sorted(fail,key=lambda r:int(r['add_locked'])):
 if allow<int(x['add_locked']):break
 allow-=int(x['add_locked'])
assert allow==0
with open('example.csv','w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow('case r mode time_s outer_MPa monitor_index block'.split())
 for key in ['W50S04P_R06_000_30','W50S03P_R06_000_50']:
  r=next(t for t in a if t['case']==key)
  q=v[key+'_outer']; values=v[key+'_outer_info'][0]*np.sqrt(q[:,2:].sum(1))
  for mode in ('old_ids','joint_ids','full'):
   rows=range(int(r['n'])) if mode=='full' else list(map(int,r[mode].split()))
   k=int(np.where(np.isin(q[:,0],rows),values,-1.).argmax())
   frame,point=divmod(int(q[k,1]),48)
   w.writerow([key,1,mode,int(key[-2:])+frame/20,values[k],point,int(q[k,0])])
