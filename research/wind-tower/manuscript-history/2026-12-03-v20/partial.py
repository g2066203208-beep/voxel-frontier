from odbAccess import openOdb
from pathlib import Path
import json,sys,math,hashlib,re
n=int(sys.argv[1]);d=Path('D:/temp/TendonPair_EQ04')/('S%d'%n)
if n==8:d=Path('D:/temp/BF8_EQ01_design');job='BF8_bounded';inp=d/'BF8_EQ01.inp'
else:job='P%d_EQ04'%n;inp=d/('S%d_EQ04.inp'%n)
area=float(re.search(r'\*Solid Section, elset=SET_PT_ALL_GEOM[^\n]+\n\s*([\d.Ee+-]+)',inp.read_text(),re.I)[1])
odb=openOdb(str(d/(job+'.odb')),readOnly=True);st=odb.steps['PT_BALANCE'];ins=odb.rootAssembly.instances['PT_36X15P2-1'];ans=[]
for f in st.frames:
 if not all(k in f.fieldOutputs.keys() for k in ('S','U')):continue
 u={v.nodeLabel:v.data for v in f.fieldOutputs['U'].getSubset(region=ins).values};s={v.elementLabel:v.data[0] for v in f.fieldOutputs['S'].getSubset(region=ins).values}
 if len(s)!=36:continue
 pos={node.label:[float(x)+float(y) for x,y in zip(node.coordinates,u[node.label])] for node in ins.nodes}
 forces=[]
 for el in ins.elements:
  a,b=el.connectivity;dv=[x-y for x,y in zip(pos[a],pos[b])];forces.append(float(s[el.label])*area*abs(dv[1])/math.sqrt(sum(x*x for x in dv)))
 ans.append(dict(frame=f.frameId,step_time=f.frameValue,vertical_MN=sum(forces)/1e6,min_kN=min(forces)/1e3,max_kN=max(forces)/1e3))
odb.close()
Path(sys.argv[2]).write_text(json.dumps(dict(n=n,job=job,area_m2=area,frames=ans),indent=2));print(n,ans)
