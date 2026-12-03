from odbAccess import openOdb
import numpy as np,json,csv
from pathlib import Path
w=Path('work/v15');o=openOdb('D:/temp/BF8_EQ01_design/BF8_bounded.odb',readOnly=True);a=o.rootAssembly;f=o.steps['PT_BALANCE'].frames[-1]
cs=a.instances['CSEG_31-1'];fl=a.instances['FLANGE_SOLID-1']
def coords(n):return np.asarray(n.coordinates,dtype=float)
nds={n.label:coords(n) for n in cs.nodes}; els={e.label:e for e in cs.elements}
top=max(v[1] for v in nds.values());rs=[np.hypot(v[0],v[2]) for v in nds.values() if abs(v[1]-top)<1e-5]
U={v.nodeLabel:np.asarray(v.data,dtype=float) for v in f.fieldOutputs['U'].getSubset(region=fl).values};fn={n.label:coords(n) for n in fl.nodes}
anchors=[]
for j in range(1,37):
 n=a.nodeSets['SET_PT_TOP_NODE_%02d'%j].nodes[0][0];x,y,z=coords(n);anchors.append(np.hypot(x,z))
bands=[]
for lab,x in fn.items():
 bands.append([lab,*x,np.hypot(x[0],x[2]),U[lab][1]])
with (w/'flange_nodes.csv').open('w',newline='') as fp:
 out=csv.writer(fp);out.writerow(['node','x_m','y_m','z_m','radius_m','uy_m']);out.writerows(bands)
by={}
for v in f.fieldOutputs['DAMAGET'].getSubset(region=cs).values:
 ctr=np.mean([nds[n] for n in els[v.elementLabel].connectivity],axis=0);by.setdefault(round(ctr[1],3),[]).append(float(v.data))
res=dict(frame=float(f.frameValue),top=top,inner=min(rs),outer=max(rs),anchor_radius_min=min(anchors),anchor_radius_max=max(anchors),levels={str(k):[len(v),sum(x>0 for x in v),max(v)] for k,v in sorted(by.items())})
b=np.array(bands);bot=b[np.isclose(b[:,2],b[:,2].min(),rtol=0,atol=.00001)]
for k,target in [('anchor',np.mean(anchors)),('inner',min(rs)),('outer',max(rs))]:
 delta=abs(bot[:,4]-target);r=bot[delta<=delta.min()+.0001];res[k+'_band']=[len(r),r[:,4].min(),r[:,4].max(),r[:,-1].mean()*1000]
print(res);(w/'result.json').write_text(json.dumps(res,indent=2))
