"""Geometrically nested refinement of C31 only. Halve the axial and wall intervals.
All old nodes retained, element children in parent order, one C3D8R integration point each.
"""
import build as b
import numpy as np,re,json
from pathlib import Path as P
def subdivide(x,el):
 p=list(x);mid={};cells=[]
 def nd(ids):
  key=tuple(sorted(ids))
  if len(key)==1:return key[0]
  if key not in mid:mid[key]=len(p);p.append(x[list(key)].mean(0))
  return mid[key]
 def half(f,i,j):
  a=np.array([[f[0],f[3]],[f[1],f[2]]])
  return nd(a[i//2:(i+1)//2+1,j//2:(j+1)//2+1].ravel())
 for q in el:
  for i in range(2):
   for j in range(2):
    cells.append([half(f,y,r)for f in [q[:4],q[4:]]for y,r in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))])
 return np.array(p),np.array(cells)
def ids(v):
 return ''.join(', '.join(str(int(k))for k in v[j:j+16])+'\n'for j in range(0,len(v),16))
def V(x,e):
 data=x[e];v=np.zeros(len(e))
 for pt in b.signs/np.sqrt(3):
  D=np.stack([b.signs[:,i]*np.prod(np.delete(1+b.signs*pt,i,axis=1),axis=1)/8 for i in range(3)])
  jac=np.linalg.det(D@data);assert jac.min()>0;v+=jac
 return v
def make(t):
 x,el,_=b.part(t,b.C);v,c=subdivide(x,el)
 assert v.shape==(2160,3)and c.shape==(1536,8)and np.array_equal(x,v[:720])
 assert np.allclose(v[c.reshape(384,4,8)[:,0,0]],x[el[:,0]])
 head='*Part, name=CSEG_31\n';old=t.split(head)[1].split('*End Part')[0]
 assert '*Element, type=C3D8R\n' in old
 block='*Node\n'+''.join('%7d, %.14g, %.14g, %.14g\n'%(i+1,*p)for i,p in enumerate(v))
 block+='*Element, type=C3D8R\n'+''.join(', '.join(str(k)for k in [i+1,*(cells+1)])+'\n'for i,cells in enumerate(c))
 block+='*Nset, nset=SET_ALL, generate\n  1, 2160, 1\n*Elset, elset=SET_ALL, generate\n  1, 1536, 1\n'
 for name,side,y,face in [('BOTTOM','S6',0.,[0,3,7,4]),('TOP','S4',v[:,1].max(),[1,2,6,5])]:
  sel=np.flatnonzero(v[:,1]==y)
  ens=np.flatnonzero(np.isin(c[:,face],sel).all(1))
  assert len(sel)==240 and len(ens)==192
  block+='*Nset, nset=FACE_'+name+'\n'+ids(sel+1)+'*Elset, elset=FACE_'+name+'\n'+ids(ens+1)+'*Elset, elset=_SURF_'+name+'_'+side+', internal\n'+ids(ens+1)
 block+=old[old.index('*Surface, type=ELEMENT, name=SURF_BOTTOM'):]
 anchor='*Elset, elset=AUDIT_C_TOP, instance=CSEG_31-1\n'
 ss=t.split(anchor)[1].split('*')[0];cs=np.array([int(q)for q in re.split(r'[\s,]+',ss)if q]);assert len(cs)==32
 changes=[(head+old,head+block),(anchor+ss,anchor+ids(((cs[:,None]-1)*4+np.arange(1,5)).ravel()))]
 for key,oldn,newn in [('Nset',720,2160),('Elset',384,1536)]:
  lab='*'+key+', '+key.lower()+'=SET_CSEG_ALL_ACTIVE, instance=CSEG_31-1, generate\n'
  prefix=lab+t.split(lab)[1].split('*')[0];assert str(oldn)in prefix
  changes.append((prefix,lab+'  1, %d, 1\n'%newn))
 u=t
 for a,z in changes:
  assert u.count(a)==1;u=u.replace(a,z)
 back=u
 for a,z in reversed(changes):
  assert back.count(z)==1;back=back.replace(z,a)
 assert back==t and t[t.index('*End Assembly'):]==u[u.index('*End Assembly'):]
 v1,c1,_=b.part(u,b.C);assert np.array_equal(c1,c) and np.max(abs(v-v1))<1e-12
 err=np.max(abs(V(v1,c1).reshape(-1,4).sum(1)-V(x,el)))
 assert err<1e-11
 return u,b.jac(v1,c1),err
def main():
 g=json.loads(P('geometry_matched.json').read_text())
 for src,tag in [('R60','GR'),('B60','GB'),('REF','G0'),('M4','GM')]:
  t=(P(src)/'trial.inp').read_bytes();assert b.h(t)==g[src]['sha256']
  u,cv,err=make(t.decode('ascii'));d=P(tag);(d/'scratch').mkdir(exist_ok=True,parents=True)
  target=u.encode('ascii');dest=d/'trial.inp'
  if dest.exists():assert dest.read_bytes()==target
  else:dest.write_bytes(target)
  g[tag]={**g[src],'case':tag,'parent':src,'sha256':b.h(target),'bytes':len(target),'concrete':cv,'parent_volume_error_m3':err,'C31_grid':'48 x 4 x 8'}
  print(tag,src,b.h(target)[:10],cv['min_scaled'],err)
 P('geometry_grid.json').write_text(json.dumps(g,indent=2)+'\n')
if __name__=='__main__':main()