"""Readback of nine independent point fields from Abaqus Viewer."""
from pack90 import *
import numpy as np
base=P('solver_images/grid')
f1=base/'D07_comparison.json';f2=base/'D07_viewer.json'
rows=[]
files=[f1,f2]
for a,v in zip(j(f1),j(f2)):
 assert v['image']==a['stem']+'.png'
 png=base/v['image'];f=base/(a['stem']+'.csv')
 assert sha(png)==v['png_sha256'] and sha(f)==v['csv_sha256']==a['csv_sha256']
 assert v['points']==a['points']==20736 and v['readback_max_abs_MPa']<1.e-5
 x=np.loadtxt(f,delimiter=',',skiprows=1)
 assert abs(x[:,3]-x[:,2]-x[:,4]).max()<=1.e-9
 i=np.where((x[:,0]==13674)&(x[:,1]==6))[0].item();n=np.where((x[:,0]==13782)&(x[:,1]==6))[0].item()
 assert abs(x[i,4]-a['original_point_change'])<1e-6
 rows.append(dict(phase=a['quantity'],base=a['base'],modified=a['modified'],time_s=a['time_s'],image=v['image'],first=x[i,4],opposite=x[n,4],
   min_MPa=x[:,4].min(),max_MPa=x[:,4].max(),total_IP=len(x),lower=int((x[:,4]<-.0001).sum()),upper=int((x[:,4]>.0001).sum()),
   limit=v['limit'],error_MPa=v['readback_max_abs_MPa']))
 files.extend([f,png])
for label in ('total','initial','dynamic'):
 z=[r for r in rows if r['phase']==label]
 assert len(z)==3 and len(set(r['limit']for r in z))==1
 assert all(max(abs(x['min_MPa']),x['max_MPa'])<=x['limit']for x in z)
t=base/'D07_audit.csv'
with t.open('w',encoding='utf-8-sig',newline='')as stream:
 w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
archive('D07_maps.zip',files+[t],False)
print(len(rows),'images',len(rows)*20736,'readings',max(r['error_MPa']for r in rows))
