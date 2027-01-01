"""Equalise the FE footprint loaded on the hole perimeter. Physical openings/support unchanged.
Requires build.py and six.py outputs. Writes two separate variants, no solve.
"""
from pathlib import Path as P
import build as b,six as sx
import numpy as np,json,csv,re
def pg(file):return P(file+'/trial.inp').read_bytes().decode('ascii')
def do():
 g=json.loads(P('geometry.json').read_text())
 A,fe,_=b.part(pg('R60'),b.F);B,e,_=b.part(pg('RB60'),b.F)
 assert np.array_equal(e,fe)
 rin=(np.arange(len(A))%2592)//216
 assert np.array_equal(A[rin<4],B[rin<4])
 B2=B.copy();B2[rin==4]=A[rin==4]
 # Remaining interval from 1865 to 1925 mm. Retain original relative spacing (80:85).
 old=b.part(b.get(),b.F)[0];k=rin==5
 B2[k]=old[k]*(np.array([(1.865+.060*80/165)/1.9,1,(1.865+.060*80/165)/1.9]))
 assert np.array_equal(B2[rin<=4],A[rin<=4])
 assert np.array_equal(B2[rin>=6],B[rin>=6])
 assert np.all(B2[:,1]==B[:,1])
 data=[]
 for tag,parent,peer in [('M4','RB60','R60'),('M6','RB606','R606')]:
  t=pg(parent);s,n=b.node_replace(t,b.F,B2)
  assert n==1728
  x,cc,block=b.part(s,b.F)
  assert s.replace(block,b.part(t,b.F)[2])==t
  assert np.array_equal(cc,e)
  assert np.array_equal(A[rin<=4],x[rin<=4])
  assert np.array_equal(B[rin>=6],x[rin>=6])
  h=b.h(s.encode())
  if tag=='M6':assert s==sx.change(pg('M4'))
  w=b.jac(x,cc)
  assert abs(w['volume_m3']-g[parent]['flange']['volume_m3'])<1e-10
  target=P(tag);(target/'scratch').mkdir(parents=True,exist_ok=True)
  to=target/'trial.inp'
  if to.exists():assert to.read_bytes()==s.encode()
  else:to.write_bytes(s.encode())
  g[tag]={**g[parent],'case':tag,'sha256':h,'bytes':len(s),'flange':w,'matched_to':peer,'mesh_nodes_moved_after_parent':n,'transfer':int(tag[-1])}
  print(tag,h,n,w)
  if tag=='M6':
   u0=sx.tr(pg('R606'));u1=sx.tr(pg('RB606'));u2=sx.tr(s)
   upper=cc[4608:,4:]
   for u in sorted(u2):
    if u[1]!=2:continue
    for ui in (u0,u1):
     assert np.array_equal(ui[u][0],u2[u][0]) and ui[u][1]==u2[u][1] and np.array_equal(ui[u][2],u2[u][2])
    for node,wt in zip(u2[u][1],u2[u][2]):
     neighbors=upper[np.any(upper==node,axis=1)]
     neighbors3D=cc[np.any(cc==node,axis=1)]
     assert np.array_equal(x[neighbors3D],A[neighbors3D])
     # Equal quarter-area convention for a local mesh descriptor only.
     area=lambda y:sum(b.area(y[face])for face in neighbors)*1e6/4
     data.append(dict(tendon=u[0],label=node+1,weight=wt,r_mm=b.rad(x[node])*1000,faces=len(neighbors),area_R60_mm2=area(A),area_RB60_mm2=area(B),area_matched_mm2=area(x),relative_change_pct=(area(B)/area(A)-1)*100,matched_3d=True))
 assert len(data)==216
 with P('mesh_footprint.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 P('geometry_matched.json').write_text(json.dumps(g,indent=2)+'\n')
if __name__=='__main__':do()