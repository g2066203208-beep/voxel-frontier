from pathlib import Path
import sys
tools=Path(__file__).resolve().parent
src=(tools/'audit3.py').read_text()
exec(src[:src.index("o=r/'audit_v1'")])
exec(src[src.index("db=openOdb"):src.index("info={")])
exec('def flange_coords'+(tools/'extract.py').read_text().split('def flange_coords')[1].split('def main')[0])
ids,G=blocks(g,'S',F);G*=1e-6
ins=db.rootAssembly.instances[F]
xyz=flange_coords(ins)
require(np.array_equal(ids[:,0],np.repeat(sorted(e.label for e in ins.elements),8)) and np.array_equal(ids[:,1],np.tile(np.arange(1,9),len(ids)//8)),'ip labels')
radius=np.hypot(xyz[:,0],xyz[:,2])
zones=[np.where(radius<2.35)[0],np.where(radius>=2.35)[0]]
rings=[];coords=[];names=[]
for i in range(1,37):
 name='R46_%02d_U'%i
 nodes=[n for group in db.rootAssembly.nodeSets[name].nodes for n in group]
 rings.append([(n.instanceName,n.label) for n in nodes]);coords.append(np.array([n.coordinates for n in nodes],float));names.append(name)
counts=np.array(list(map(len,rings)));require(counts.min()>=3,'nodes');mask=np.arange(counts.max())[None,:]<counts[:,None];coords=[np.pad(c,((0,counts.max()-len(c)),(0,0))) for c in coords];rings=[row+[row[0]]*(counts.max()-len(row)) for row in rings]
x=np.array(coords);x-=x.sum(1,keepdims=True)/counts[:,None,None];x*=mask[:,:,None]
B=np.zeros(x.shape+(3,))
B[:,:,0,1]=x[:,:,2];B[:,:,0,2]=-x[:,:,1];B[:,:,1,0]=-x[:,:,2];B[:,:,1,2]=x[:,:,0];B[:,:,2,0]=x[:,:,1];B[:,:,2,1]=-x[:,:,0]
pinv=np.linalg.pinv(B.reshape(36,-1,3))
maps={}
def field(fr,key):
 data=[];keys=[]
 for b in fr.fieldOutputs[key].bulkDataBlocks:
  if b.instance and b.nodeLabels is not None:
   keys.append((b.instance.name,np.array(b.nodeLabels)));data.append(np.array(b.data))
 if key not in maps:
  flat=[(n,int(l)) for n,ls in keys for l in ls];idx={v:i for i,v in enumerate(flat)}
  require(len(idx)==len(flat),'duplicates')
  maps[key]=(keys,np.array([[idx[k] for k in row] for row in rings]))
 prev,take=maps[key]
 require(len(prev)==len(keys) and all(n==m and np.array_equal(u,v) for (n,u),(m,v) in zip(prev,keys)),'node reorder')
 return np.vstack(data)[take].astype(float)
out=[];peaks=[]
for i,fr in enumerate(s.frames):
 u=field(fr,'U');a0=field(fr,'A')
 rot=(pinv@u.reshape(36,-1,1))[:,:,0]
 out.append(np.hstack([(u*mask[:,:,None]).sum(1)/counts[:,None],(a0*mask[:,:,None]).sum(1)/counts[:,None],rot]))
 idx,D=blocks(fr,'S',F);require(np.array_equal(idx,ids),'label')
 q=G+D*1e-6;v=vm(q)
 require(abs(v.max()-j[i,1])<.001 and abs(v[zones[1]].max()-j[i,5])<.001,'vm')
 eig=np.linalg.eigvalsh(q[:,[0,3,4,3,1,5,4,5,2]].reshape(-1,3,3))
 for z,region in enumerate(zones):
  for key,data0,fn in [('VM',v,np.argmax),('P1',eig[:,2],np.argmax),('P3',eig[:,0],np.argmin)]:
   k=region[fn(data0[region])]
   peaks.append([fr.frameValue,z,key,data0[k],*ids[k],*xyz[k]])
 if i%100==0:print(i,flush=True)
db.close()
y=np.array(out);require(np.isfinite(y).all(),'finite')
with open('extracted/ring_outputs.csv') as f:
 for h,row in enumerate(csv.DictReader(f)):
  t=h//36;k=names.index(row['set'])
  require(abs(float(row['t_s'])-j[t,0])<1e-5 and np.allclose(y[t,k,[0,2]],list(map(float,[row['U1_rel'],row['U3_rel']])),atol=1e-5),'ring check')
np.savez_compressed('screen52.npz',t=j[:,0],rings=names,valid_nodes=mask,xyz=coords,node_ids=np.array([[k[1] for k in row] for row in rings]),instances=np.array([[k[0] for k in row] for row in rings]),U_rel_m=y[:,:,:3],A_rel_mps2=y[:,:,3:6],rotation_rad=y[:,:,6:],rot32_minus31_rad=y[:,31,6:]-y[:,30,6:])
with open('zones52.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('t_s,outer,metric,MPa,element,ip,X,Y,Z'.split(','));w.writerows(peaks)
print('verified',len(y))

