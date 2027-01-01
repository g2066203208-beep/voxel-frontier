"""Horizontal response envelopes at 72 physical rings and RNA, 146 mid-cuts.
Do not identify the first mid-cut with the support or infer opening from a tie.
All moments give the magnitude of the signed DYNAMIC INCREMENT.
"""
from response import *
signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
gp=signs[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
fun=np.prod(1+gp[:,None,:]*signs[None,:,:],axis=2)/8
der=np.stack([signs[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*signs[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)

def plate(code,g):
 s=(P(code)/'run.inp').read_bytes()
 nodes=s.split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1].split(b'*Element,')[0]
 a=np.loadtxt(io.BytesIO(nodes),delimiter=',')
 assert np.array_equal(a[:,0],np.arange(1,len(a)+1))
 pts=a[:,1:]+[0,112,0];assert np.max(abs(pts-g['F_x']))<1.e-5
 geom=pts[g['F_e']];J=np.einsum('iak,eaj->eikj',der,geom)
 w=np.linalg.det(J);assert w.min()>0 and abs(w.sum()-1.127175707)<1.e-7
 pos=np.einsum('ia,eaj->eij',fun,geom)
 return w.reshape(-1),pos.reshape(-1,3),geom
def midpoints(el,f=False):
 low,hi=([0,1,2,3],[4,5,6,7])if f else([0,3,7,4],[1,2,6,5])
 assert np.max(np.ptp(el[:,low,1],axis=1))<1e-6 and np.min(el[:,hi,1]-el[:,low,1])>.001
 b=.5*(el[:,low,:]+el[:,hi,:])
 x=b[:,:,0];z=b[:,:,2]
 ar=.5*abs(np.sum(x*np.roll(z,1,axis=1)-z*np.roll(x,1,axis=1),axis=1))
 assert np.min(ar)>1.e-8
 return ar,b.mean(axis=1)
def stress_positions(code,g):
 w,pos,a=plate(code,g)
 out={'F':pos}
 for k in ['C31','S01','P']:
  geom=g[k+'_x'][g[k+'_e']]
  out[k]=geom.mean(1) if k!='S01' else (fun@geom).reshape(-1,3)
 return out,w
def bending(code,G,ns,S):
 lines=[];Z=[];mp=[]
 pt=G['P_x'][G['P_e']]
 assert np.max(abs(pt[:,0,[0,2]]-pt[:,1,[0,2]]))<1.e-9 and len(pt)==36
 u=pt[:,0]
 assert u[:,1].max()<.0001 and abs(pt[:,1,1].min()-112.1)<.0001
 ps=S[:,sliceidx(ns,'P'),0].astype(float)*1e-6
 W=.00112*np.c_[np.ones(36),-u[:,2],u[:,0]]
 Pmom=ps@W;P0=G['Gravity'][sliceidx(ns,'P'),0].astype(float)*1e-6@W
 for k in [f'C{i:02}' for i in range(1,32)]+['F']+[f'S{i:02}' for i in range(1,5)]:
  f=k=='F';el=plate(code,G)[2] if f else G[k+'_x'][G[k+'_e']]
  area,pos=midpoints(el,f)
  layer=np.round(pos[:,1],4)
  sl=sliceidx(ns,k)
  H=np.ascontiguousarray(S[:,sl,1],dtype=float).reshape(90,len(el),-1).mean(axis=2)*1e-6
  base=G['Gravity'][sl,1].astype(float).reshape(len(el),-1).mean(axis=1)*1e-6
  assert len(np.unique(layer))==(6 if f else 4)
  for j,y in enumerate(sorted(np.unique(layer))):
   pick=np.flatnonzero(layer==y);x=pos[pick]
   m=area[pick,None]*np.c_[np.ones(len(pick)),-x[:,2],x[:,0]]
   ptcross=y<112.1
   B=H[:,pick]@m+(Pmom if ptcross else 0.)
   z=base[pick]@m+(P0 if ptcross else 0.)
   lines.append(dict(index=len(lines),section=f'{k}_{j+1}',y_m=y,area_m2=sum(area[pick]),n_el=len(pick),n_strands=36 if ptcross else 0,N0_MN=z[0],Mx0_MNm=z[1],Mz0_MNm=z[2]))
   Z.append(z);mp.append(B)
 assert len(mp)==146
 # Average the signed section resultants about y=112.05, then take the norm.
 assert [lines[i]['section'] for i in [0,123,126,127,130]]==['C01_1','C31_4','F_3','F_4','S01_1']
 Z.append((Z[126]+Z[127])/2);mp.append((mp[126]+mp[127])/2)
 lines.append(dict(index=146,section='F_mid',y_m=112.05,area_m2=(lines[126]['area_m2']+lines[127]['area_m2'])/2,n_el=lines[126]['n_el'],n_strands=36,N0_MN=Z[-1][0],Mx0_MNm=Z[-1][1],Mz0_MNm=Z[-1][2]))
 csvout(code+'_sections.csv',lines)
 return np.stack(mp,axis=1),np.asarray(Z)
def findmax(a):
 j=a.argmax(1)
 return np.stack((a[np.arange(len(a)),j],j),axis=1)
def vecpeaks(mat,q,base=0):
 n=mat.shape[1]
 a=(mat.reshape(90,n*2).T@q).reshape(n,2,-1)
 if not np.isscalar(base):a+=base.T
 val=np.square(a[:,0]);val+=np.square(a[:,1])
 h=findmax(val);h[:,0]=np.sqrt(h[:,0]);return h
class Profile:
 def __init__(self,model):
  d,g,ns,S=fields(model.code)
  self.M,self.Z=bending(model.code,g,ns,S)
  self.U=np.ascontiguousarray(g['U'][:,:,[0,2]])
  # two real fitted ring slope differences, NOT opening/relative shear.
  assert list(g['ring_tags'][[60,61,62,63,64,65,71]])==['R46_31_L','R46_31_U','R46_32_L','R46_32_U','R46_33_L','R46_33_U','R46_36_U']
  self.R=np.stack((g['R'][:,65]-g['R'][:,60],g['R'][:,64]-g['R'][:,61]),axis=1)
  self.pt=model.pt
  self.h=np.r_[np.nan,g['ring_h']]
  self.spatial,self.w=stress_positions(model.code,g)
  csvout(model.code+'_levels.csv',[dict(index=j,ring=name,y_m=self.h[j]if j else '') for j,name in enumerate(['RNA']+list(g['ring_tags']))])
  np.savez_compressed(model.code+'_operators.npz',M=self.M,Z=self.Z,U=self.U,R=self.R,pt=self.pt[0],pt_base=self.pt[1])
 def examine(self,q,qa,ground):
  res={}
  res['U']=vecpeaks(self.U,q)
  res['A']=vecpeaks(self.U,qa,ground)
  res['R']=vecpeaks(self.R,q)
  res['M']=vecpeaks(np.ascontiguousarray(self.M[:,:,1:]),q)
  # N is signed. Store signed extrema alongside bending magnitudes.
  N=np.ascontiguousarray(self.M[:,:,0].T)@q+self.Z[:,0,None]
  res['Nmax']=findmax(N)
  res['Nmin']=findmax(-N);res['Nmin'][:,0]*=-1
  pt=self.pt[0]@q+self.pt[1][:,None]
  res['Pmax']=findmax(pt);res['Pmin']=findmax(-pt);res['Pmin'][:,0]*=-1
  total=pt.sum(0)*.00112
  res['Pt']=np.array([[total.max(),total.argmax()],[total.min(),total.argmin()]])
  return res
if __name__=='__main__':
 from search90 import Target
 model=Target(sys.argv[1]);b=Profile(model)
 eq=record('8R02');q=conv(model.d,eq);qa=conv(model.d,eq,'GA')
 h=b.examine(q,qa,eq)
 for k in ['U','A','M','R','Pt']:
  i=h[k][:,0].argmax()
  print(k,i,h[k][i],flush=True)
 print('U and A at top',h['U'][-1],h['A'][-1])
 print('moments and ticks',h['M'][[0,123,146,130]])
