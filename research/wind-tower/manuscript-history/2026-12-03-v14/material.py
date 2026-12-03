from odbAccess import openOdb
import csv,numpy as np
from pathlib import Path
o=openOdb('D:/temp/BF8_EQ01_design/BF8_bounded.odb',readOnly=True); f=o.steps['PT_BALANCE'].frames[-1];inst=o.rootAssembly.instances['CSEG_31-1']
hot={int(r['节点']) for r in csv.DictReader(open('work/v14/残差位置与界面.csv',encoding='utf-8-sig')) if r['实例']==inst.name}
els={e.label for e in inst.elements if hot.intersection(e.connectivity)}
rows=[]
for name in ['DAMAGET','DAMAGEC','PEEQ','PEEQT']:
 vs=f.fieldOutputs[name].getSubset(region=inst).values
 for label,vs2 in [('all',list(vs)),('residual_adjacent',[v for v in vs if v.elementLabel in els])]:
  arr=np.array([v.data for v in vs2]);rows.append([name,label,len(arr),int(sum(arr>0)),float(arr.max())])
for key in f.fieldOutputs.keys():
 if 'CSEG_31-1_SURF_BOTTOM' in key and key.split()[0] in ['COPEN','CPRESS','CSTATUS']:
  v=f.fieldOutputs[key].getSubset(region=inst).values;a=np.array([x.data for x in v]);print(key.split()[0],len(a),a.min(),a.max(),np.unique(a) if key.startswith('CSTATUS') else '')
print(rows)
with open('work/v14/材料状态.csv','w',newline='',encoding='utf-8-sig') as out:
 w=csv.writer(out);w.writerow(['field','region','points','positive','max']);w.writerows(rows)
