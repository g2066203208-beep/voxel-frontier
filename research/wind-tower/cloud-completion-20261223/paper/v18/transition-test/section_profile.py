"""One-row flange profile experiment. No FE solution and no edit to the source models."""
from pathlib import Path as P
import re,io,csv,json,hashlib,shutil
import numpy as np
source=P('D:/WT52/W98/static/strain/DMP/IR120_SOLVE');src=source/'IR120_EWM_STATIC.inp'
sha=lambda a:hashlib.sha256(a).hexdigest()
assert __debug__ and P.cwd().drive.upper()=='D:' and P.cwd().name=='transition_test'
raw=src.read_bytes();assert sha(raw)=='b099ab12e6edd32f22c3a3732e8d1ca48eda6fc806b519ecfd254eead7d369cd'
beg=b'*Part, name=FLANGE_SOLID\n*Node\n'
pref,n=raw.split(beg);nodes,post=n.split(b'*Element, type=C3D8I\n',1)
conn=np.loadtxt(io.BytesIO(post.split(b'*')[0]),delimiter=',',dtype=int)[:,1:]-1
a=np.loadtxt(io.BytesIO(nodes),delimiter=',')
assert np.array_equal(a[:,0],np.arange(1,10369)) and conn.shape==(6912,8)
base=a[:,1:].reshape(4,2592,3)
assert np.max(abs(base[:,:,[0,2]]-base[-1:,:,[0,2]]))==0
rad=np.hypot(base[-1,:,0],base[-1,:,2])
groups=[np.where(abs(rad-v)<.008)[0]for v in (2.1,2.22,2.34)]
i0,im,i1=groups
assert all(len(z)==216 for z in groups)
phi=np.arctan2(base[-1,:,2],base[-1,:,0])
assert np.max(np.abs(np.diff(phi[groups],axis=0)))<1e-6
r0,rm,r1=rad[groups];h0,hb,h1=base[-1,:,1][groups]
d0=rm-r0;d1=r1-rm;la=d0/(d0+d1)
goal=np.exp((1-la)*np.log(h0)+la*np.log(h1))
slopes=lambda h:np.array([3*np.log(h0/h)/d0,3*np.log(h/h1)/d1])
assert np.max(abs(np.diff(slopes(goal),axis=0)))<1.e-10
corn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def gauss(xyz):
 gp=corn/np.sqrt(3)
 J=np.stack([corn[None,:,k]*np.prod(np.delete(1+gp[:,None,:]*corn[None,:,:],k,axis=2),axis=2)/8 for k in range(3)],axis=2)
 mat=np.einsum('iak,eac->eikc',J,xyz.reshape(-1,3)[conn])
 det=np.linalg.det(mat);assert det.min()>0
 return float(det.sum()),float(det.min())
vol0,mn=gauss(base)
def put(x,b):
 if not x.exists():
  with x.open('xb') as w:w.write(b)
 assert x.read_bytes()==b
def jsonfile(x,v):put(P(x),(json.dumps(v,indent=2,ensure_ascii=False)+'\n').encode())
def csvfile(x,rows):
 rr=io.StringIO(newline='');w=csv.DictWriter(rr,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 put(P(x),rr.getvalue().encode())
cases={'GRADE':goal,'LOW1':.99*hb,'HIGH1':1.01*hb,'LOW05':.995*hb,'HIGH05':1.005*hb}
sheets=[];rows=[]
ids=np.arange(2592)[im]
ix=np.concatenate([ids+k*2592 for k in (1,2,3)])
assert len(ix)==648
ops=raw[raw.index(b'*Step, name=PT_BALANCE'):]
assert ops.count(b'*Step, name=')==6 and ops.count(b', perturbation')==4
steps=[v.decode() for v in re.findall(rb'(?m)^\*Step, name=(\w+)',ops)]
assert steps==['PT_BALANCE','Gravity','S70_M_CONTROL','S70_F_CONTROL','S56_M_CONTROL','S56_F_CONTROL']
def row(name,h,V,dmin,sha256):
 return dict(job=name,h_min_mm=float(min(h)*1000),h_max_mm=float(max(h)*1000),g1_max_m_inv=max(slopes(h)[0]),g2_max_m_inv=max(slopes(h)[1]),g_max_m_inv=float(slopes(h).max()),flange_volume_m3=V,mass_kg=7850*V,delta_mass_kg=7850*(V-vol0),minimum_gauss_det_m3=dmin,sha256=sha256)
rows.append(row('IR120',hb,vol0,mn,sha(raw)))
for name,h in cases.items():
 assert np.all(h<h0)and np.all(h>h1)
 vals=base.copy();vals[1:,im,1]*=h/hb
 lines=nodes.splitlines(keepends=True)
 for j in ix:
  fields=lines[j].split(b',');assert int(fields[0])==j+1 and len(fields)==4
  fields[2]=(' %.15g'%vals.reshape(-1,3)[j,1]).encode();lines[j]=b','.join(fields)
 nod=b''.join(lines);new=pref+beg+nod+b'*Element, type=C3D8I\n'+post
 assert new[new.index(b'*Step, name=PT_BALANCE'):]==ops
 tab=np.loadtxt(io.BytesIO(nod),delimiter=',')
 assert np.array_equal(a[:,[0,1,3]],tab[:,[0,1,3]])
 assert np.array_equal(np.where(tab[:,2]!=a[:,2])[0],ix)
 old=nodes.splitlines(keepends=True)
 for j in ix:lines[j]=old[j]
 assert b''.join(lines)==nodes
 V,dmin=gauss(tab[:,1:]);rec=row(name,h,V,dmin,sha(new));rows.append(rec)
 root=P(name);root.mkdir(exist_ok=True);(root/'scratch').mkdir(exist_ok=True)
 put(root/'run.inp',new);put(root/'abaqus_v6.env',(source/'abaqus_v6.env').read_bytes())
 assert (root/'abaqus_v6.env').read_text().strip()=='direct_solver=DMP'
 if name=='GRADE':
  for j,ind in enumerate(im):
   sheets.append(dict(node=int(ind+7777),phi_deg=float(np.degrees(phi[ind])%360),r_in_m=r0[j],r_mid_m=rm[j],r_out_m=r1[j],t_in_mm=1000*h0[j],t_mid_base_mm=1000*hb[j],t_mid_grade_mm=1000*h[j],t_out_mm=1000*h1[j],gradient1=slopes(h)[0,j],gradient2=slopes(h)[1,j]))
 print(name,round(rec['h_min_mm'],5),round(rec['h_max_mm'],5),round(rec['g_max_m_inv'],6),round(rec['delta_mass_kg'],4),rec['sha256'][:12])
csvfile('profiles.csv',rows);csvfile('radial_lines.csv',sheets)
jsonfile('preflight.json',dict(issue=8119091952,input_base=sha(raw),changed_nodes=len(ix),steps=steps,unchanged_steps_sha256=sha(ops),unchanged_nodes_xz=True,unchanged_topology=True,all_determinants_positive=True,source_env=sha((source/'abaqus_v6.env').read_bytes()),read_static=sha(P('D:/WT52/W98/read_static.py').read_bytes()),profiles=rows))
