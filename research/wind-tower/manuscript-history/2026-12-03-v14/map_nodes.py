from odbAccess import openOdb
from pathlib import Path
import csv,collections,math
p=Path('work/v14')
o=openOdb('D:/temp/BF8_EQ01_design/BF8_bounded.odb',readOnly=True)
f=o.steps['PT_BALANCE'].frames[-1];print(list(f.fieldOutputs.keys()))
rows=list(csv.DictReader(open('work/v13/平衡迭代最大残差位置.csv',encoding='utf-8-sig')))
results=[]
for name in sorted(set(r['实例'] for r in rows)):
 inst=o.rootAssembly.instances[name];nodes={n.label:tuple(n.coordinates) for n in inst.nodes};lo=min(y for x,y,z in nodes.values());hi=max(y for x,y,z in nodes.values())
 print(name,lo,hi,list(inst.surfaces.keys()))
 for r in rows:
  if r['实例']!=name:continue
  n=int(r['节点']);x,y,z=nodes[n];r.update(x=x,y=y,z=z,face='bottom' if abs(y-lo)<1e-5 else 'top' if abs(y-hi)<1e-5 else 'interior',adjacent='/'.join(sorted({e.type for e in inst.elements if n in e.connectivity})));results.append(r)
with (p/'残差位置与界面.csv').open('w',encoding='utf-8-sig',newline='') as file:
 w=csv.DictWriter(file,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
print(collections.Counter((r['作业'],r['实例'],r['face']) for r in results))
print('sets', [s for s in o.rootAssembly.nodeSets.keys() if any(word in s for word in ['WARN','TIE','ADJUST'])][:40])
o.close()

