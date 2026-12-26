"""C31 chord bisection at fixed A100, six plate layers, 48 steel sectors. No new wind, ground motion, material or BC."""
from pathlib import Path as P
import numpy as np,sys,os,json,hashlib,io,re
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.inp').exists()
wd=P.cwd();os.chdir('../mesh_20261226');sys.path.insert(0,str(P.cwd()))
from compare_mesh import D
os.chdir(wd)
def sha(b):return hashlib.sha256(b).hexdigest()
b=P('../stage1_synthesis_20261226/run.inp').read_bytes()
assert sha(b)=='c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50'
head,tail=b.split(b'*Amplitude',1);s=head.decode('ascii')
i=s.index('*Node\n',s.index('*Part, name=CSEG_31\n'))+6
j=s.index('*Element, type=C3D8R\n',i);k=s.index('*Nset',j);l=s.index('*End Part',k)
x=np.loadtxt(io.StringIO(s[i:j]),delimiter=',');e=np.loadtxt(io.StringIO(s[j:k].split('\n',1)[1]),delimiter=',',dtype=int)
assert x.shape==(720,4) and e.shape==(384,9)
assert np.array_equal(x[:,0],np.arange(1,721)) and np.array_equal(e[:,0],np.arange(1,385))
links=np.stack([e[:,1:5],e[:,5:9]],axis=2).reshape(-1,2)
nodes,inv=np.unique(np.sort(links,axis=1),axis=0,return_inverse=True)
assert len(nodes)==720
new=np.column_stack([np.arange(721,1441),x[nodes-1,1:].mean(1)])
y=np.vstack([x,new])
mids=inv.reshape(384,4)+721
ec=e.copy();ec[:,5:]=mids;ed=e.copy();ed[:,0]+=384;ed[:,1:5]=mids
a=np.vstack([ec,ed])
def volumes(x,e):
 J=np.einsum('iak,eac->eikc',D,x[e[:,1:]-1,1:])
 jac=np.linalg.det(J)
 assert jac.min()>0
 return jac.sum(1)
v=volumes(x,e);w=volumes(y,a)
assert np.allclose(v,w[:384]+w[384:],rtol=1e-10,atol=1e-14)
def sets(t):
 pattern=r'(?m)^(\*(?:Nset|Elset), [^\n]+)\n((?:[ ,\d]+\n)+)'
 def edit(m):
  h=m[1];nums=np.array(list(map(int,re.findall(r'\d+',m[2]))))
  if 'SET_ALL' in h:
   assert len(nums)==3 and nums[0]==nums[2]==1
   return h+'\n1, %d, 1\n'%(2*nums[1])
  assert 'TOP' in h or 'BOTTOM' in h
  if h.startswith('*Nset'):
   z=0 if 'BOTTOM' in h else 2.8
   data=np.where(np.isclose(y[:,2],z,rtol=0,atol=1e-6))[0]+1
   assert len(data)==288 and set(data[:144])==set(nums)
  else:
   data=np.r_[nums,nums+384]
   assert len(data)==192
   iface=[0,3,7,4] if 'BOTTOM' in h else [1,2,6,5]
   assert np.max(abs(y[a[data-1,1:][:,iface]-1,2]-(0 if 'BOTTOM' in h else 2.8)))<1e-6
  return h+'\n'+''.join(', '.join(map(str,data[r:r+16]))+'\n' for r in range(0,len(data),16))
 out,n=re.subn(pattern,edit,t);assert n==8,n
 return out
f=io.StringIO();np.savetxt(f,new,delimiter=', ',fmt=['%d','%.14g','%.14g','%.14g'])
f.write('*Element, type=C3D8R\n');np.savetxt(f,a,delimiter=', ',fmt='%d')
s=s[:j]+f.getvalue()+sets(s[k:l])+s[l:]
for field,n in [('Nset',720),('Elset',384)]:
 key='*'+field+', '+field.lower()+'=SET_CSEG_ALL_ACTIVE, instance=CSEG_31-1, generate\n'
 assert s.count(key)==1
 i=s.index(key)+len(key);j=s.index('\n',i);assert int(s[i:j].split(',')[1])==n
 s=s[:i]+'1, %d, 1'%(2*n)+s[j:]
def unchanged(t):return re.findall(r'(?m)^\*(?:Tie,|Nonstructural Mass,|Nset, nset=R46_|Coupling,)[^\n]*\n[^\n]+',t)
assert unchanged(s)==unchanged(head.decode('ascii'))
out=s.encode('ascii')+b'*Amplitude'+tail
assert out.count(b'*Cload, op=NEW')==150 and out.count(b'*Base Motion')==2 and out.count(b'*Modal Dynamic, CONTINUE=NO')==1
assert sha(b'*Amplitude'+tail)=='f8d4616cad35885b225297060d13bbbb82463f0a97bc1c289e1452bdc47dc7d8'
info=dict(source_sha256=sha(b),new_sha256=sha(out),unchanged_from_first_amplitude_sha256=sha(b'*Amplitude'+tail),mesh='C31 only, bisected circumferentially along chords',plate_layers=6,steel_sectors=48,concrete_top_sectors=[48,96],nodes=[720,1440],elements=[384,768],volume_m3=[v.sum(),w.sum()],max_parent_vol_delta_m3=abs(v-w[:384]-w[384:]).max(),node_ids_old=True,lower_and_upper_face_nodes=[144,288],unchanged_tie_definitions=True)
with P('run.inp').open('xb') as f:f.write(out)
P('c31_input.json').write_text(json.dumps(info,indent=2)+'\n')
print(sha(out))
