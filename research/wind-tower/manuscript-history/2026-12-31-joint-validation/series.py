"""Signed arrays in Pa. Axis order, label, grid, time and frame checks precede comparison."""
from pathlib import Path as P
import numpy as np,sys,json,io,zipfile,csv,hashlib
from types import SimpleNamespace as NS
names={'F':'FLANGE_SOLID','S':'SSEG_01','P':'PT_36X15P2','C':'CSEG_31'}
steps={'WE':'WE_114_D05','W':'W_114','E':'E_D05'}
def csvout(n,rows):
 assert len(rows)>0
 with P(n+'.csv').open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
  writer.writeheader();writer.writerows(rows)
def xyz(inp):
 a=inp.read_bytes().split(b'*Part, name=CSEG_31\n*Node\n')[1]
 text=a.split(b'*Element,')[0]
 xx=np.loadtxt(io.BytesIO(text),delimiter=',')
 conn=np.loadtxt(io.BytesIO(a.split(b'*Element,')[1].split(b'\n',1)[1].split(b'*')[0]),delimiter=',',dtype=int)
 assert np.array_equal(xx[:,0],np.arange(1,len(xx)+1)) and np.array_equal(conn[:,0],np.arange(1,len(conn)+1))
 return xx[:,1:]+np.array([0.,109.2,0.]),conn[:,1:]
def older(root,case,action):
 d=root/'I8R'/'NEW21_pilot_20261226'
 p={'G624':d/'mesh_20261226/L6','G324':d/'mesh_20261226/L3','G648':d/'stage1_synthesis_20261226/C48'}[case]
 z=np.load(p/'initial.npz')
 r=NS(F_xyz=z['plate_xyz'],F_cn=z['plate_conn'],freq=z['freq'],delta={},g={},pt={})
 q=d/'operating_20261226'/steps[action] if case=='G324' else p
 r.C_xyz,r.C_cn=xyz(q.parent/'run.inp')
 n=421 if action=='E' else 541
 r.t=np.arange(n)*.25;r.t[-1]-=.005
 for k,v in names.items():
  r.g[k]=z['Gravity_'+v].astype(float).reshape(-1,1 if k=='P' else 6)
  r.pt[k]=z['PT_BALANCE_'+v].astype(float).reshape(r.g[k].shape)
  if case=='G324':
   if k=='P':
    a=np.load(q/'extra.npz')
    assert np.max(abs(a['time_s']-r.t))<1.e-5 and np.array_equal(a['element'],np.arange(1,37))
    assert np.allclose(a['base_MPa'],r.g[k][:,0]*1.e-6)
    r.delta[k]=(a['increment_MPa']*1.e6).reshape(n,36,1);continue
   assert np.array_equal(np.load(q/(v+'_G.npy')).reshape(r.g[k].shape),r.g[k])
  else:assert action=='WE'
  r.delta[k]=np.load(q/(v+'_dS.npy'),mmap_mode='r').reshape((n,)+r.g[k].shape)
 return r
def native(folder,action):
 p=P(folder);q=p/steps[action]
 z=np.load(p/'base.npz')
 r=NS(F_xyz=z['F_xyz'],F_cn=z['F_cn'],C_xyz=z['C_xyz'],C_cn=z['C_cn'],freq=z['freq'],t=np.load(q/'time.npy'),g={},pt={},delta={})
 assert json.loads((p/'receipt.json').read_text())['unchanged']
 for k in names:
  r.g[k]=z['Gravity_'+k].astype(float)
  r.pt[k]=z['PT_BALANCE_'+k].astype(float)
  r.delta[k]=np.load(q/(k+'.npy'),mmap_mode='r')
  assert r.delta[k].shape==(len(r.t),)+r.g[k].shape
  if k=='P':
   # T3D2 bulk output may pad S11 with zeros. Check before reducing to the axial component.
   for arr in (r.pt,r.g,r.delta):
    assert not np.any(arr[k][...,1:])
    arr[k]=arr[k][...,:1]
 return r
def vm(s):
 return np.sqrt(((s[...,0]-s[...,1])**2+(s[...,1]-s[...,2])**2+(s[...,2]-s[...,0])**2)*.5+3.*np.sum(s[...,3:]**2,axis=-1))
def principal(s):
 return np.linalg.eigvalsh(s[...,[0,3,4,3,1,5,4,5,2]].reshape(s.shape[:-1]+(3,3)))
def sigma(r,k,i):
 if i==-2:return r.pt[k]*1.e-6
 if i==-1:return r.g[k]*1.e-6
 return (r.g[k]+r.delta[k][i])*1.e-6
def zones(r):
 c=r.F_xyz[r.F_cn-1].mean(1)
 inner=np.repeat(np.hypot(c[:,0],c[:,2])<2.35,8)
 assert len(inner)==len(r.g['F']) and np.sum(~inner)==int(len(inner)/110592*20736)
 return dict(inner=np.flatnonzero(inner),outer=np.flatnonzero(~inner))
def measure(r,i,idx):
 c=principal(sigma(r,'C',i));f=vm(sigma(r,'F',i));st=vm(sigma(r,'S',i));p=sigma(r,'P',i)[:,0]
 return dict(C31=c[:,2],compression=c[:,0],inner=f[idx['inner']],outer=f[idx['outer']],S01=st,strand=p)
def site(r,k,j,idx):
 pos=int(idx[k][j]) if k in idx else j
 stride={'inner':8,'outer':8,'S01':8,'strand':1}.get(k,len(r.g['C'])//len(r.C_cn))
 return pos//stride+1,pos%stride+1
def signed(r,k,j,i,idx):
 obj={'S01':'S','inner':'F','outer':'F','C31':'C','compression':'C','strand':'P'}[k]
 pos=int(idx[k][j]) if k in idx else j
 return (r.g[obj][pos]+r.delta[obj][i,pos])*1.e-6
def paired(root,code,action,folder,original=None):
 a=older(root,code,action) if not original else native(original,action)
 b=native(folder,action)
 assert np.max(abs(a.t-b.t))<.00002 and np.array_equal(a.F_cn,b.F_cn) and np.array_equal(a.C_cn,b.C_cn)
 assert np.max(abs(a.F_xyz-b.F_xyz))<.00001 and np.max(abs(a.C_xyz[:,1]-b.C_xyz[:,1]))<.00001
 assert all(a.g[k].shape==b.g[k].shape for k in names)
 idx=zones(a);assert np.array_equal(idx['inner'],zones(b)['inner'])
 out=[];aux=[];tensor=[];pre=[]
 frames=len(a.t)
 for i in range(-2,frames):
  u,v=[measure(r,i,idx) for r in [a,b]]
  data=dict(frame=i,t_s=round(float(a.t[i]),3) if i>=0 else ('PT' if i==-2 else 'G'))
  loc=data.copy()
  for k in u:
   f=np.argmin if k=='compression' else np.argmax
   j=int(f(u[k]));l=int(f(v[k]))
   e,ip=site(a,k,j,idx);h,g=site(b,k,l,idx)
   data.update({k+'_A':u[k][j],k+'_B':v[k][l],k+'_d':v[k][l]-u[k][j],k+'_fixed_d':v[k][j]-u[k][j]})
   loc.update({k+'_eA':e,k+'_ipA':ip,k+'_eB':h,k+'_ipB':g})
   if i>=0 and k in ['C31','outer']:
    for r,t in [(a,'A'),(b,'B')]:
     s=signed(r,k,j,i,idx)
     tensor.append(dict(frame=i,t_s=data['t_s'],part=k,model=t,element=e,ip=ip,**dict(zip(['S11','S22','S33','S12','S13','S23'],s))))
  data['PT_A']=u['strand'].sum()*.00112;data['PT_B']=v['strand'].sum()*.00112;data['PT_d']=data['PT_B']-data['PT_A']
  if i>=0:out.append(data);aux.append(loc)
  else:pre.append({**data,**loc})
  if i%150==0:print(code,action,i,flush=True)
 tag=code+'_'+action
 csvout(tag+'_clock',out);csvout(tag+'_sites',aux);csvout(tag+'_static',pre);csvout(tag+'_point',tensor)
 csvout(tag+'_modes',[dict(mode=j+1,original_Hz=x,modified_Hz=y) for j,(x,y) in enumerate(zip(a.freq,b.freq,strict=True))])
 print('OK',tag,len(out))
if __name__=='__main__':paired(P(sys.argv[1]).resolve(),*sys.argv[2:])
