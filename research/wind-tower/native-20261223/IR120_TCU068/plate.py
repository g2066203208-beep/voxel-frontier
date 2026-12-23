from odbAccess import openOdb
import numpy as np,json,re
db=openOdb(path='IR120_I7R.odb',readOnly=True)
st=db.steps['E_TCU068_I7R']
g={}
for b in db.steps['Gravity'].frames[-1].fieldOutputs['S'].bulkDataBlocks:
 if b.instance and b.instance.name=='FLANGE_SOLID-1':
  for e,i,d in zip(b.elementLabels,b.integrationPoints,b.data):g[int(e),int(i)]=np.array(d,dtype=float)/1e6
out=[]
for n,h in st.historyRegions.items():
 m=re.search(r'FLANGE_SOLID-1\.(\d+).*?Point (\d+)',n,re.I)
 if not m:continue
 key=tuple(map(int,m.groups()))
 a=np.array([h.historyOutputs[k].data for k in ['S11','S22','S33','S12','S13','S23']])
 assert len(a[0])==19000 and np.max(abs(a[:,:,0]-a[0,:,0]))<1e-6
 x,y,z,u,v,w=a[:,:,1]/1e6+g[key][:,None]
 vm=np.sqrt(.5*((x-y)**2+(x-z)**2+(y-z)**2)+3*(u*u+v*v+w*w))
 j=int(vm.argmax())
 out.append([float(vm[j]),float(a[0,j,0]),key[0],key[1]])
print(len(out),list(st.historyRegions.keys())[:3])
assert len(out)==48
json.dump(sorted(out,reverse=True),open('plate_peaks_MPa_s_el_ip.json','w'),indent=2)
db.close()

