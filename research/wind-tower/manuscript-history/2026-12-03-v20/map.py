from odbAccess import openOdb
from pathlib import Path
import csv,sys,math
n=int(sys.argv[1]);p=('D:/temp/BF8_EQ01_design/BF8_bounded.odb' if n==8 else 'D:/temp/TendonPair_EQ04/S%d/P%d_EQ04.odb'%(n,n))
d=openOdb(p,readOnly=True);ins=d.rootAssembly.instances['CSEG_31-1'];fr=d.steps['PT_BALANCE'].frames[-1]
coords={v.label:v.coordinates for v in ins.nodes};damage={}
for v in fr.fieldOutputs['DAMAGET'].getSubset(region=ins).values:damage[v.elementLabel]=max(damage.get(v.elementLabel,0.),float(v.data))
with open(sys.argv[2],'w',newline='') as f:
 wr=csv.writer(f);wr.writerow(['n','time','element','theta_deg','Y_model','radius_m','dt_max'])
 for el in ins.elements:
  x,y,z=[sum(coords[j][i] for j in el.connectivity)/len(el.connectivity) for i in range(3)]
  wr.writerow([n,fr.frameValue,el.label,math.degrees(math.atan2(z,x))%360,y,math.hypot(x,z),damage[el.label]])
d.close()
