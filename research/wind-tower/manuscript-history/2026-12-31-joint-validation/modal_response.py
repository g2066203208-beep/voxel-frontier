"""Read derived 90-mode data with Python, numpy and scipy.
python -B modal_response.py [mode90_20261227 source directory]
If omitted, use the private cache previously made with the source directory.
The independent diagonal-damping calculation below is a rejected diagnostic.
It is never used in modal_peaks.py apart from the original extracted records.
"""
import numpy as np,hashlib,json,sys,csv,re,io
from pathlib import Path as P
from scipy.linalg import expm
def read(p):return p.read_text(encoding='utf-8-sig')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,rows):
 with open(n,'w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
proof=json.loads(read(P('modal_rings.json')))
assert sha(P('modal_rings.npz'))==proof['modal_rings.npz']
z=np.load('modal_rings.npz',allow_pickle=False)
fr=z['EIGFREQ'];lam=z['EIGVAL'];pf=np.stack([z['PF1'],z['PF3']],axis=1);em=np.stack([z['EM1'],z['EM3']],axis=1)
phi=z['Umode'][:,:,[0,2]]
tags=['RNA','R46_33_L','R46_33_U','R46_36_U']
steps=['E_D05','W_114','WE_114_D05']
idx=[int(np.where(z['tags']==k)[0][0])for k in tags]
dt=.005;nt=21000;time=np.arange(nt)*dt
assert np.allclose(lam,(fr*2*np.pi)**2,rtol=3e-7)and np.all(z['GM']==1)and np.allclose(z['GM'][:,None]*pf**2,em,rtol=3e-7)
if len(sys.argv)>1:
 d=P(sys.argv[1])
 assert sha(d/'run.inp')==proof['run.inp'] and sha(d/'run.dat')==proof['run.dat']
 inp=read(d/'run.inp');dat=read(d/'run.dat')
 def amp(n):
  x=inp.split('*Amplitude, name='+n+', time=STEP TIME\n')[1].split('*')[0]
  return np.loadtxt(io.StringIO(x),delimiter=',')
 X,Y=amp('PE_X'),amp('PE_Z')
 base=np.stack((X[:,1],Y[:,1]),axis=-1)
 for i,k in enumerate(['X','Z']):
  a=amp('PE_'+k);b=amp('CE_'+k)
  assert np.max(abs(a[:,0]-time))<1e-10 and len(b)==nt+1 and np.all(b[0]==0)
  assert np.max(abs(b[1:,0]-a[:,0]-30))<1e-10 and np.array_equal(a[:,1],b[1:,1])
 m=float(dat.split('TOTAL MASS OF MODEL')[1].splitlines()[2].strip())
 damp=set(re.findall(r'^\*Damping, alpha=(\S+), beta=(\S+)',inp,re.M|re.I))
 assert len(damp)==1 and '*modal damping' not in inp.lower()
 alpha,beta=map(float,next(iter(damp)))
 # Independently read the frequency and effective masses printed in the DAT.
 def table(title):
  num=[]
  for v in dat.split(title)[1].splitlines():
   if re.match(r'^\s*\d+\s+[-+.\d]',v):
    num.append([float(x) for x in v.split()])
    if len(num)==90:break
  a=np.array(num);assert np.array_equal(a[:,0],np.arange(1,91))
  return a
 fd=table('E I G E N V A L U E    O U T P U T')[:,3]
 md=table('E F F E C T I V E   M A S S')[:,[1,3]]
 refs={};meta={}
 for j,k in enumerate(steps):
  inp90=d/(k+'.npz');meta[k]=sha(inp90)
  with np.load(inp90,allow_pickle=False)as r:
   off=6000 if j else 0
   refs[k]=np.stack([r[tag][off:]for tag in tags],axis=1).astype('float64')
   assert refs[k].shape==(nt,4,4)
   if j==0:
    refs['step_frame']=np.rint(r['t']/dt).astype(int)
    refs['A']=r['A'][:,:,[0,2]];refs['U']=r['U'][:,:,[0,2]]
 for k in ['E_D05','W_114','WE_114_D05']:
  assert np.isfinite(refs[k]).all()
 # Store only response comparisons and derived modes, no redistribution of ground-motion files.
 np.savez_compressed('modal_response_local.npz',base=base,m=m,alpha=alpha,beta=beta,fd=fd,md=md,**refs)
else:
 f=np.load('modal_response_local.npz',allow_pickle=False)
 base=f['base'];m=float(f['m']);alpha=float(f['alpha']);beta=float(f['beta']);fd=f['fd'];md=f['md']
 refs={q:f[q]for q in steps+['step_frame','U','A']}
assert abs(m-2485357.)<.00001 and np.allclose(fd,fr,rtol=.00006)and np.allclose(md,em,rtol=.00006,atol=1e-6)
ratio=em*100/m;rank=np.argsort(np.argsort(-ratio,axis=0),axis=0)+1
print('input',m,alpha,beta,'modal mass',ratio[:4].sum(0),ratio[:30].sum(0),ratio.sum(0),flush=True)
masses=[dict(mode=j+1,f_Hz=fr[j],period_s=1/fr[j],X_pct_total=ratio[j,0],Z_pct_total=ratio[j,1],rank_X=rank[j,0],rank_Z=rank[j,1],
 cum_X_pct=ratio[:j+1,0].sum(),cum_Z_pct=ratio[:j+1,1].sum(),PF1=pf[j,0],PF3=pf[j,1],EM1=em[j,0],EM3=em[j,1],DAT_Hz=fd[j],DAT_X_kg=md[j,0],DAT_Z_kg=md[j,1])for j in range(90)]
write('modal_mass.csv',masses)
# Piecewise linear base acceleration. The augmented state is [q, qdot, forcing, forcing slope].
decay=alpha+beta*lam
trans=np.stack([expm(dt*np.array([[0.,1,0,0],[-l,-k,1,0],[0,0,0,1],[0,0,0,0]]))[:2]for l,k in zip(lam,decay)])
load=-base@pf.T
q=np.zeros((nt,90,2))
for j in range(1,nt):
 q[j]=np.einsum('aij,aj->ai',trans[:,:,:2],q[j-1])+trans[:,:,2]*load[j-1,:,None]+trans[:,:,3]*((load[j]-load[j-1])/dt)[:,None]
du=q[:,:,0];da=load-lam*du-decay*q[:,:,1]
U=np.einsum('ta,aij->tij',du,phi[:,idx],optimize=True)
A=np.einsum('ta,aij->tij',da,phi[:,idx],optimize=True)
native=refs['E_D05'];other=refs['WE_114_D05']-refs['W_114']
def stats(a,b):
 delta=a-b
 return np.max(np.abs(delta)),np.linalg.norm(delta)/np.linalg.norm(b)
reject=[]
for key,v,l in [('U',U,slice(0,2)),('A',A,slice(2,4))]:
 md,nr=stats(v,native[:,:,l])
 reject.append(dict(assumption='global_uniform_Rayleigh',input='D05',variable=key,channels=8,time_points=nt,max_abs=md,relative_L2=nr,accepted='NO'))
 print(key,'versus E',stats(v,native[:,:,l]),'WE−W versus E',stats(other[:,:,l],native[:,:,l]))
 obs=np.einsum('ta,aij->tij',(da if key=='A'else du)[refs['step_frame']],phi[:,1:],optimize=True)
 print('rings',stats(obs,refs[key]))
 for j,tag in enumerate(tags):
  a=v[:,j]+(base if key=='A' else 0.)
  b=native[:,j,l]+(base if key=='A' else 0.)
  i=np.linalg.norm(b,axis=1).argmax()
  print(key,j,round(time[i],5),round(np.linalg.norm(a[i]),7),round(np.linalg.norm(b[i]),7),round(time[np.linalg.norm(a,axis=1).argmax()],5))

write('modal_rejected.csv',reject)
