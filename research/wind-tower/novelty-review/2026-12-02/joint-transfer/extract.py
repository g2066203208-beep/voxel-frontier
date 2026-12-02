from odbAccess import openOdb
from pathlib import Path
import sys, numpy as np,json
out=Path(__file__).resolve().parent
db=openOdb(sys.argv[1],readOnly=True)
part=db.rootAssembly.instances['PT_36X15P2-1'];els=sorted(part.elements,key=lambda e:e.label)
labels=np.array([e.label for e in els]);assert len(els)==36 and all(e.type=='T3D2' for e in els)
pairs=np.array([e.connectivity for e in els]);coords={v.label:np.array(v.coordinates,dtype=float) for v in part.nodes}
def field(fr,name):
 v=fr.fieldOutputs[name].getSubset(region=part).values
 if name=='U':return {a.nodeLabel:np.asarray(a.data,dtype=float) for a in v}
 return np.array([dict((a.elementLabel,float(a.data[0])) for a in v)[i] for i in labels])
g=db.steps['GRAVITY_CHECK'].frames[-1];ug=field(g,'U');base=field(g,'S');p=np.array([[coords[i]+ug[i] for i in ab] for ab in pairs]);delta=p[:,1]-p[:,0];L=np.linalg.norm(delta,axis=1);dirs=delta/L[:,None]
def strain(u):return np.sum(np.array([u[j]-u[i] for i,j in pairs])*dirs,axis=1)/L
mode=list(db.steps['MODAL_30'].frames)[1:];b=np.array([strain(field(fr,'U')) for fr in mode])
def chords(u):return np.array([u[j]-u[i] for i,j in pairs])
B=np.array([chords(field(fr,'U')) for fr in mode])
s=db.steps['NTM_PILOT'];raw=[];du=[];ucheck=[];ts=[]
for fr in s.frames:
 if 'S' in fr.fieldOutputs and 'U' in fr.fieldOutputs:
  raw.append(field(fr,'S'));u=field(fr,'U');du.append(chords({i:u[i]-ug[i] for i in u}));ucheck.append(strain({i:u[i]-ug[i] for i in u}));ts.append(fr.frameValue)
hist={}
for k,h in s.historyRegions.items():
 if 'Element PT_36X15P2-1.' in k and 'S11' in h.historyOutputs:
  hist[k]=list(h.historyOutputs['S11'].data)
np.savez_compressed(str(out/'section_modes.npz'),modal_chords=B,observed_chords=du,labels=labels,pairs=pairs,ends=p,base_S11=base,strain_modes=b,frequencies=[f.frequency for f in mode],time=ts,S11=raw,observed_strain=ucheck)
(out/'history.json').write_text(json.dumps(hist));print('frames, history',ts,len(hist));db.close()
