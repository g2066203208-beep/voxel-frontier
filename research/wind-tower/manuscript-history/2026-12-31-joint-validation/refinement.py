"""Map the original four-by-two parent mesh perturbation to archived refined decks.
No projection to a smooth cylinder, no change to loads, boundary conditions or material.
"""
from pathlib import Path as P
from make_pair import h,split,load,check
from mechanics import der
import numpy as np,sys,json,io,re
def readmesh(s):
 a,n,z=split(s)
 x=np.loadtxt(io.BytesIO(n),delimiter=',');el=np.loadtxt(io.BytesIO(z.split(b'\n',1)[1].split(b'*')[0]),delimiter=',',dtype=int)
 assert np.array_equal(x[:,0],np.arange(1,len(x)+1)) and np.array_equal(el[:,0],np.arange(1,len(el)+1))
 return x[:,1:],el[:,1:]-1
def vol(x,c):
 J=np.einsum('iak,eac->eikc',der,x[c]);jac=np.linalg.det(J);assert jac.min()>0
 return jac.sum(1),jac.min()
def interpolate(x,conn,mode):
 if mode=='C96B':
  edges=np.stack([conn[:,:4],conn[:,4:]],axis=2).reshape(-1,2)
  rays=np.unique(np.sort(edges,axis=1),axis=0)
  y=np.vstack([x,x[rays].mean(1)])
  return y,np.tile(np.arange(384),2)
 cache={};out=list(x)
 def vid(ids):
  key=tuple(sorted(ids))
  if len(key)==1:return key[0]
  if key not in cache:
   cache[key]=len(out);out.append(x[list(key)].mean(0))
  return cache[key]
 def mid(face,i,j):
  g=np.array([[face[0],face[3]],[face[1],face[2]]])
  return vid(g[i//2:(i+1)//2+1,j//2:(j+1)//2+1].flatten())
 for v in conn:
  for i in (0,1):
   for j in (0,1):
    for face in (v[:4],v[4:]):
     for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):mid(face,a,b)
 return np.array(out),np.repeat(np.arange(384),4)
def create(root,mode):
 assert __debug__ and mode in ('C96B','R4B','I4B') and P.cwd().drive.upper()=='D:'
 d=root/'I8R/NEW21_pilot_20261226'
 assert not (d/'PAUSE_EQ').exists()
 base=load(d/'stage1_synthesis_20261226/run.inp','c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50')
 mod=load(root/'WE50_R05_7308_20261229/CONC10/run.inp','e389a8b7768e63cf73ccea592cf9bb39e6c1d75891b3bab087a9a48562f3680c')
 x,c=readmesh(base);v,cm=readmesh(mod)
 assert np.array_equal(c,cm) and len(check(split(base)[1],split(mod)[1]))==288
 arc={}
 if mode=='C96B':
  source='stage2_identification_20261226'
  orig=load(d/source/'run.inp','6d53754d00ea3ecebe7314775ef0801274d5f0bc2d063062509137cbce99e9b4')
  assert orig[orig.index(b'*Amplitude'):]==base[base.index(b'*Amplitude'):]
  ref=h(orig)
 else:
  source='stage1_synthesis_20261226'
  code=mode[:2]
  pp=d/'stage2_joint_20261227/localE_20261228/balanceA100'/code
  rr=d/'stage2_transfer_20261229'/code
  pre=load(pp/'run.inp',{'R4':'d385854b08fd68a899dc8fbcbdf5795a08678e39b0f14030afdc8a477507da57','I4':'745abf6ab2db575136ee1b27abe66d4c45abfe5df13c99c370be5c455ea62529'}[code])
  dyn=(rr/'restart.inp').read_bytes()
  expected=json.loads((rr/'case.json').read_text())
  assert h(dyn)==expected['sha256'] and expected['parent_inp']==h(pre) and expected['base']==h(base)
  assert b'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (rr/'cont.sta').read_bytes()
  assert pre.endswith(b'*End Step\n') and pre.count(b'*Step,')==1
  rem=dyn.split(b'*Restart, read, step=1, inc=20\n',1)[1].lstrip(b'\n')
  orig=pre+b'\n'+rem
  assert orig[orig.index(b'*Amplitude'):orig.rindex(b'*Output, field, op=NEW,')]==base[base.index(b'*Amplitude'):base.rindex(b'*Output, field, op=NEW,')]
  assert orig[orig.rindex(b'*Output, history, op=NEW'):]==base[base.rindex(b'*Output, history, op=NEW'):]
  assert orig.count(b'*Step,')==4 and orig.count(b'*Restart, read')==0 and orig.endswith(b'*End Step\n')
  arc=dict(parent_sha256=h(pre),continuation_sha256=h(dyn),control_odb=json.loads((rr/'extraction.json').read_text())['odb_sha256'])
  ref=h(base)
 old,conn=readmesh(orig);y,par=interpolate(x,c,mode);t,par1=interpolate(v,c,mode)
 assert np.max(abs(old-y))<1.e-8 and np.array_equal(par1,par)
 a,n,z=split(orig);lines=n.splitlines(True);nchg=0
 for i in range(len(lines)):
  delta=t[i]-y[i]
  if np.max(abs(delta))<1.e-10:continue
  assert delta[1]==0 and .001<y[i,1]<2.799 and np.hypot(delta[0],delta[2])<=.0100001
  parts=lines[i].split(b',');lines[i]=b','.join([parts[0],(' %.14g'%t[i,0]).encode(),parts[2],(' %.14g\n'%t[i,2]).encode()]);nchg+=1
 new=a+b''.join(lines)+z
 nv,nc=readmesh(new)
 assert np.array_equal(nc,conn) and np.array_equal(nv[:,1],old[:,1]) and np.max(abs(nv-t))<1.e-8
 assert split(new)[0]==a and split(new)[2]==z
 assert np.array_equal(nv[np.isclose(old[:,1],2.8)],old[np.isclose(old[:,1],2.8)])
 vo,mo=vol(old,conn);vn,mn=vol(nv,nc)
 err=[float(abs(np.bincount(par,weights=u)-vol(q,c)[0]).max())for u,q in [(vo,x),(vn,v)]]
 assert max(err)<1.e-8 and len(par)==len(conn)
 assert new.count(b'*Cload, op=NEW')==150 and new.count(b'*Base Motion')==2 and new.count(b'*Modal Dynamic, CONTINUE=NO')==1
 dst=P(mode);(dst/'scratch').mkdir(exist_ok=True,parents=True)
 info=dict(case=mode,source=source,old_sha256=ref,paired_unmodified_input_sha256=h(orig),new_sha256=h(new),nodes=len(nv),elements=len(nc),
  element_type=z.split(b'\n')[0].decode(),nodes_changed=nchg,common_unchanged_suffix=h(z),unchanged_combination_load=h(z[z.index(b'*Step, name=WE_114_D05,'):z.rindex(b'*Output, field, op=NEW,')]),
  volume_m3=[vo.sum(),vn.sum()],mass_change_kg=(vn.sum()-vo.sum())*2400.,min_J=[mo,mn],max_parent_volume_residual_m3=err,
  steps=['PT_BALANCE','Gravity','MODAL_30','WE_114_D05'],**arc)
 for f,b in [(dst/'run.inp',new),(P(mode+'_input.json'),(json.dumps(info,indent=2)+'\n').encode())]:
  if f.exists():assert f.read_bytes()==b
  else:
   with f.open('xb') as out:out.write(b)
 print(mode,len(nv),len(conn),nchg,info['mass_change_kg'],err,h(new))
if __name__=='__main__':
 for mode in sys.argv[2:]:create(P(sys.argv[1]).resolve(),mode)
