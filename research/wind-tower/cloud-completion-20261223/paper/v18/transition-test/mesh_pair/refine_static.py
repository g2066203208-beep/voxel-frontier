"""Refine only flange thickness. Each child preserves its mother's isoparametric map."""
from pathlib import Path as P
import io,hashlib,json
import numpy as np
assert __debug__ and P.cwd().drive.upper()=='D:' and P.cwd().name=='mesh_pair'
sha=lambda x: hashlib.sha256(x).hexdigest()
root=P('D:/WT52/W98/static/strain/DMP/IR120_SOLVE')
meta=json.loads(P('../preflight.json').read_text())
s=next(r for r in meta['profiles'] if r['job']=='GRADE')
cases=[('IR6',root/'IR120_EWM_STATIC.inp',meta['input_base']),('GRADE6',P('../GRADE/run.inp'),s['sha256'])]
env=(root/'abaqus_v6.env').read_bytes()
assert sha(env)==meta['source_env']
def create(p,b):
 if p.exists():assert p.read_bytes()==b,str(p)
 else:
  with p.open('xb') as f:f.write(b)
sign=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
g=sign/np.sqrt(3.)
shape=np.stack([sign[None,:,k]*np.prod(np.delete(1+g[:,None,:]*sign[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
def det(a,e):
 d=np.linalg.det(np.einsum('iak,eac->eikc',shape,a[e[:,1:]-1,1:]))
 assert d.min()>0
 return d
out=[]
for tag,mother,h in cases:
 b=mother.read_bytes()
 assert sha(b)==h
 pre=b'*Part, name=FLANGE_SOLID\n*Node\n'; i=b.index(pre)+len(pre)
 j=b.index(b'*Element, type=C3D8I\n',i);k=b.index(b'*Elset',j);l=b.index(b'*End Part',k)
 a=np.loadtxt(io.BytesIO(b[i:j]),delimiter=',')
 e=np.loadtxt(io.BytesIO(b[j:k].split(b'\n',1)[1]),delimiter=',',dtype=int)
 assert a.shape==(10368,4) and e.shape==(6912,9)
 assert np.array_equal(a[:,0],np.arange(1,len(a)+1)) and np.array_equal(e[:,0],np.arange(1,len(e)+1))
 assert np.array_equal(e[:,5:],e[:,1:5]+2592) and np.array_equal(a[:-2592,[1,3]],a[2592:,[1,3]])
 mid=a[:-2592].copy();mid[:,0]+=len(a);mid[:,2]=(a[:-2592,2]+a[2592:,2])*.5
 aa=np.vstack([a,mid])
 lo=e.copy();lo[:,5:]=e[:,1:5]+len(a)
 hi=e.copy();hi[:,0]+=len(e);hi[:,1:5]=lo[:,5:]
 ee=np.vstack([lo,hi])
 assert np.array_equal(ee[:2304,1:5],e[:2304,1:5]) and np.array_equal(ee[-2304:,5:],e[-2304:,5:])
 assert np.array_equal(ee[:len(e),5:],ee[len(e):,1:5]) and len(np.unique(ee[:,1:]))==len(aa)
 v0=det(a,e).sum(axis=1); ds=det(aa,ee);v1=ds.sum(axis=1)
 rel=np.abs((v1[:len(e)]+v1[len(e):])/v0-1.)
 assert rel.max()<1e-10
 assert np.allclose(v1[:len(e)]*2,v0,rtol=1.e-10,atol=1e-15)
 st=io.StringIO();np.savetxt(st,mid,fmt=['%d','%.17g','%.17g','%.17g'],delimiter=', ')
 st.write('*Element, type=C3D8I\n');np.savetxt(st,ee,fmt='%d',delimiter=', ')
 sets=b[k:l].replace(b'    1,  6912,     1',b'    1, 13824,     1').replace(b' 4609,  6912,     1',b'11521, 13824,     1')
 assert sets.count(b'11521')==2 and sets.count(b'13824')==3 and sets.count(b'1225')==2
 tail=b[l:];selection=b'4849,4992,6082,6114,6546,6756'
 assert tail.count(selection)==1 and tail.count(b'PLATE_CHECK')==1
 mapped=(','.join(str(int(x)+len(e)) for x in selection.split(b','))).encode()
 new=b[:j]+st.getvalue().encode()+sets+tail.replace(selection,mapped)
 assert new[new.index(b'*End Part',j):].replace(mapped,selection)==tail
 ops=new[new.index(b'*Step, name=PT_BALANCE'):]
 assert sha(ops)==meta['unchanged_steps_sha256'] and ops.count(b', perturbation')==4
 assert np.array_equal(aa,np.loadtxt(io.BytesIO(new[i:new.index(b'*Element, type=C3D8I\n',i)]),delimiter=','))
 d=P(tag);d.mkdir(exist_ok=True);(d/'scratch').mkdir(exist_ok=True)
 create(d/'run.inp',new);create(d/'abaqus_v6.env',env)
 delta=new[:new.index(b'*Rotary Inertia')].count(b'\n')-b[:b.index(b'*Rotary Inertia')].count(b'\n') if b'*Rotary Inertia' in b and b.index(b'*Rotary Inertia')>i else 14688
 assert delta==14688
 out.append(dict(job=tag,source_sha256=h,sha256=sha(new),mother_volume_m3=v0.sum(),volume_m3=v1.sum(),max_mother_error=rel.max(),minimum_gauss_det_m3=ds.min(),element_count=13824,node_count=18144,equal_boundary_mesh=True,step_sha256=sha(ops),sets_remapped=['SET_ALL','PLATE_TOP','_SURF_TOP_S2','PLATE_CHECK'],added_lines=delta))
 print(tag,sha(new),rel.max(),v0.sum(),v1.sum())
meta.update(issue=8119398803,profiles=out,unchanged_topology=False,through_thickness_split_only=True,changed_nodes=0,added_nodes=7776,added_elements=6912)
create(P('preflight.json'),(json.dumps(meta,indent=2)+'\n').encode())
