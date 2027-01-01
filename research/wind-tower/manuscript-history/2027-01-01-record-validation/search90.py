"""Exact (to floating point) maxima over a specified discrete grid.
MS/Windows: zig cc -O3 -ffast-math -march=haswell -shared -o interval_v2.dll interval_v2.c
Unix: cc -O3 -march=native -shared -fPIC -o interval_v2.so interval_v2.c -lm
Use double precision and test check90.py; all lengths in m and stresses in MPa.
"""
from response import *
import ctypes as ct,time
DLL=ct.CDLL(str(P('interval_v2.dll' if os.name=='nt'else 'interval_v2.so').resolve()))
p=ct.c_void_p;i=ct.c_int
DLL.envelope.argtypes=[i,i,p,p];DLL.envelope.restype=None
DLL.refine.argtypes=[i,i,i,i]+[p]*12+[ct.c_double];DLL.refine.restype=None
GUARD=2.e-6
def addr(*arrays):
 assert all(a.flags.c_contiguous and a.dtype in [np.dtype(x)for x in ('d','i4','i8')] for a in arrays)
 return [a.ctypes.data for a in arrays]
def grid(n,k):return np.r_[np.arange(0,n-1,k,dtype=np.int32),n-1]
def measure(x,kind):return vm(x) if kind==0 else first(x) if kind==1 else first(-x) if kind==2 else x[...,1]
def opnorm(x,kind):
 if kind==0:return vm(x)
 if kind==3:return abs(x[...,1])
 return np.maximum(first(x),first(-x))
class Time:
 def __init__(self,Q):
  self.q=np.ascontiguousarray(Q.T,dtype=float);self.n=len(self.q)
  assert self.q.shape==(self.n,90) and self.n>=2 and np.isfinite(self.q).all()
  self.a=grid(self.n,50);self.b=grid(self.n,10)
  self.base=self.q[self.a]
  self.maxima=np.maximum(self.q.max(0),-self.q.min(0))
  def rad(inc,m):
   v=np.empty((len(m)-1,90))
   DLL.envelope(self.n,inc,*addr(self.q,v))
   assert np.isfinite(v).all() and v.min()>=0.
   return v
  self.r10=rad(10,self.b);self.r50=rad(50,self.a)
def from_modal(S,G,ns,k):
 sl=sliceidx(ns,k)
 # [ip,6,90] and [ip,6] 
 n=sl.stop-sl.start
 a=np.empty((n,6,90),float)
 for j in range(0,n,4096):
  sel=slice(j,j+4096)
  a[sel]=S[:,sl,:][:,sel,:].transpose(1,2,0)
 a*=1e-6
 g=G['Gravity'][sl].astype(float)*1.e-6
 assert a.shape==(len(g),6,90) and g.flags.c_contiguous
 return a,g
class Space:
 def __init__(self,a,g,kind):
  self.a=a;self.g=g;self.kind=kind;self.base=measure(g,kind)
  self.c=np.empty((len(g),90),float)
  for j in range(0,len(g),4096):
   h=slice(j,j+4096)
   self.c[h]=opnorm(a[h].transpose(0,2,1),kind)
 def coarse(self,ids,t):
  a=self.a[ids]
  g=self.g[ids];c=self.c[ids]
  h=(a.reshape(-1,90)@t.base.T).reshape(len(ids),6,-1).transpose(0,2,1)
  return g,a,c,np.ascontiguousarray(h+g[:,None,:])
 def peak(self,t,ids,lim=None):
  ids=np.asarray(ids,dtype=np.int32)
  bound=self.base[ids]+self.c[ids]@t.maxima if lim is None else lim[ids]
  cap=min(20,len(ids));s=np.argpartition(bound,len(ids)-cap)[-cap:]
  _,_,_,h=self.coarse(ids[s],t)
  v=measure(h,self.kind)
  w,y=np.unravel_index(v.argmax(),v.shape)
  best=np.tile([v[w,y],float(t.a[y]),float(ids[s[w]])],(3,1)).astype(float)
  z=np.flatnonzero(bound+GUARD>=v[w,y])
  z=ids[z[np.argsort(-bound[z])]]
  stats=np.zeros(3,np.int64)
  ub=np.array([best[0,0],best[0,0]],dtype=float)
  step=max(30,min(768,600000//len(t.a)))
  for b in range(0,len(z),step):
   ij=z[b:b+step]
   g,a,c,h=self.coarse(ij,t)
   radii=c@t.r50.T
   DLL.refine(t.n,len(ij),len(t.a),self.kind,*addr(ij,t.q,g,a,c,t.r10,t.r50,h,radii,best,stats,ub),GUARD)
  assert np.isfinite(best).all() and np.all(np.diff(best[:,0])>=-2e-8)
  for row,k in zip(best,[50,10,1]):
   u,ii,jj=row;j=int(jj)
   assert int(ii)%k==0 or int(ii)==t.n-1
   chk=measure(self.g[j]+self.a[j]@t.q[int(ii)],self.kind)
   assert abs(chk-u)<GUARD,(chk,row)
  ub=np.maximum(ub,best[:2,0])+GUARD
  if ub[1]>ub[0]+1.e-7 or min(ub)<best[2,0]:raise ArithmeticError((ub,best))
  self.last_bounds=ub
  return best,[len(z),*stats.tolist()]
class Target:
 def __init__(self,code):
  d,g,ns,S=fields(code)
  assert js(code+'_quality.json')['ok'] and code in ('A90','B90','S90','T90')
  self.code=code;self.d=d;self.geom=g;self.ns=ns
  self.x={};self.pos={};self.sets={};self.part={}
  # Raw and reduced spaces refer to the same signed native fields.
  for k in ('C31','S01','P','F'):
   a,b=from_modal(S,g,ns,k)
   m=g[k+'_x'][g[k+'_e']].mean(1)
   self.pos[k]=m
   def put(key,kind,ids):
    if (k,kind) not in self.x:self.x[k,kind]=Space(a,b,kind)
    self.sets[key]=(self.x[k,kind],np.asarray(ids,np.int32));self.part[key]=k
   allp=np.arange(len(b))
   if k=='F':
    inner=np.repeat(np.hypot(m[:,0],m[:,2])<2.35,8)
    assert (sum(inner),sum(~inner))==(89856,20736)
    old=np.isin(allp//8+1,[11761,11904,12994,13026,13458,13668])
    for zone,sel in [('Fi',inner),('Fo',~inner)]:
     put(zone,0,allp[sel]);put(zone+'6',0,allp[sel&old])
    put('Fo7',0,allp[(~inner)&(old|(allp//8+1==13452))])
   if k=='C31':
    top=np.flatnonzero(abs(m[:,1]-111.65)<.001)
    sel=top[np.argsort(np.hypot(m[top,0],m[top,2]))[48:]]
    assert len(sel)==48 and 161 in sel
    put('Ct',1,allp);put('Cc',2,allp);put('C22',3,sel);put('Ct4',1,np.array([162,138,186,174])-1)
   if k=='S01':
    put('S',0,allp);put('S2',0,allp[np.isin(allp//8+1,[1,97])])
   if k=='P':
    self.pt=(a[:,0],b[:,0])
 def examine(self,Q,debug=False):
  t0=time.perf_counter();t=Time(Q);res={};check={}
  self.caps={}
  lim={sp:sp.base+sp.c@t.maxima for k,sp in self.x.items()}
  for key,(sp,ids) in self.sets.items():
   st=time.perf_counter()
   ans,stats=sp.peak(t,ids,lim[sp])
   res[key]=ans;self.caps[key]=sp.last_bounds.copy()
   check[key]=stats
   if debug:print(key,len(ids),stats,np.round(ans[:,0],6),ans[2,1:],round(time.perf_counter()-st,3),flush=True)
  for base,sub in [('Fi','Fi6'),('Fo','Fo6'),('Fo','Fo7'),('Ct','Ct4'),('S','S2')]:
   assert np.min(res[base][:,0]-res[sub][:,0])>-GUARD
  for key,i1,i2 in [('F','Fi','Fo'),('F6','Fi6','Fo6'),('F7','Fi6','Fo7')]:
   res[key]=np.where((res[i1][:,0]>=res[i2][:,0])[:,None],res[i1],res[i2])
   self.part[key]='F'
   self.caps[key]=np.maximum(self.caps[i1],self.caps[i2])
  if debug:print('elapsed',time.perf_counter()-t0,flush=True)
  return res,check
if __name__=='__main__':
 model=Target(sys.argv[1])
 pair=record('8R02')
 Q=conv(model.d,pair)
 for q in [Q,Q*.1]:
  r,_=model.examine(q,True)
