import csv,sys,numpy as np
from pathlib import Path
m=sys.argv[1];d=Path('static/strain/DMP')/(m+'_SOLVE')
def read(p):return list(csv.DictReader(open(p)))
cases=read('static/inputs/selected_static_loads_600rows.csv')
loads=read('static/inputs/all_56_poses_actual_deck_projection.csv')
with open(d/'balance.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['model','case','relative_force_residual','relative_moment_residual'])
 for row in read(d/'verified/case_summary.csv'):
  a=[x for x in cases if x['case_id']==row['step']];assert len(a)==150
  b,=[x for x in loads if x['model']==m and all(float(x[k])==float(a[0][k]) for k in ('speed_mps','yaw_deg','azimuth_deg'))]
  err=[]
  for p,s,u in [('F','RF_','_N'),('M','M_','_Nm')]:
   v=np.array([float(b['base_'+p+i+u]) for i in 'XYZ'])
   r=np.array([float(row[s+i+u]) for i in 'XYZ'])
   err.append(np.linalg.norm(v+r)/np.linalg.norm(v))
  print(row['step'],err);w.writerow([m,row['step'],*err])

