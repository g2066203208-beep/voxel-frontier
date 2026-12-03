from odbAccess import openOdb
import numpy as np,re,csv
from pathlib import Path
o=openOdb('D:/temp/BF8_EQ01_design/BF8_bounded.odb',readOnly=True);a=o.rootAssembly
def xyz(k):
 ns=a.nodeSets[k].nodes;return np.array(ns[0][0].coordinates,dtype=float)
t=Path('D:/temp/BF8_EQ01_design/BF8_EQ01.inp').read_text()
rows=[]
for b in re.findall(r'^\*Equation\s*\n5\s*\n((?:[^*\n]+\n){5})',t,re.I|re.M):
 p=[v.strip().split(',') for v in b.strip().splitlines()]
 if not p[0][0].startswith('SET_PT_TOP'):continue
 k=p[0][0];d=int(p[0][1]);weights=np.array([-float(v[2]) for v in p[1:]]);mapped=np.array([xyz(v[0]) for v in p[1:]]).T@weights; delta=mapped-xyz(k); unit=np.eye(3)[d-1]
 rows.append([k,d,weights.sum()-1,*delta,np.linalg.norm(np.cross(delta,unit))])
with open('work/v14/顶锚方程复核.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['set','dof','sum_minus_one','dx_m','dy_m','dz_m','moment_arm_m']);w.writerows(rows)
print(len(rows),len(set(r[0] for r in rows)),np.max(np.abs([r[2:] for r in rows]),axis=0))
