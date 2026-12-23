import os,sys,json,csv,hashlib,re,shutil
from pathlib import Path
import numpy as np
from odbAccess import openOdb
def require(b,msg):
 if not b:raise RuntimeError(msg)
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def save(n,v):Path(n).write_text(json.dumps(v,indent=2),encoding='ascii')
def blocks(f,k,n):
 a=[b for b in f.fieldOutputs[k].bulkDataBlocks if b.instance and b.instance.name==n]
 require(len(a)==1,n+' blocks')
 b=a[0]
 return np.column_stack((b.elementLabels,b.integrationPoints)).copy(),np.array(b.data,dtype=float)
def vm(x):
 a,b,c,d,e,f=x.T
 return np.sqrt(.5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(d*d+e*e+f*f))
p=Path(sys.argv[1]).resolve()
r=p.parent
o=r/'audit_v1';o.mkdir(exist_ok=True)
os.chdir(o)
require(not p.with_suffix('.lck').exists(),'active')
require(shutil.disk_usage(o).free>1024**3,'low disk')
require('THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in p.with_suffix('.sta').read_text(),'sta')
h=digest(p)
require(h== (r/'odb.sha256').read_text().strip().lower(),'odb sha')
require(digest(p.with_suffix('.inp'))==json.loads((r/'preflight.json').read_bytes())['deck_sha256'],'inp sha')
db=openOdb(path=str(p),readOnly=True)
s=list(db.steps.values())[-1];g=db.steps['Gravity'].frames[-1]
F='FLANGE_SOLID-1';T='PT_36X15P2-1'
ext=r/'extracted'
j=np.loadtxt(str(ext/'joint_frames.csv'),delimiter=',',skiprows=1)
a=np.loadtxt(str(ext/'RNA_reference.csv'),delimiter=',',skiprows=1)
base=np.loadtxt(str(r/'base_motion_mps2.csv'),delimiter=',',skiprows=1)
require(len(a)==len(base) and np.allclose(a[:,0],base[:,0],atol=2e-5,rtol=0),'samples')
require(len(j)==len(s.frames) and np.isfinite(j).all() and np.isfinite(a).all(),'frames')
info={n:dict(frames=len(v.frames),fields=list(v.frames[-1].fieldOutputs.keys()),regions=len(v.historyRegions)) for n,v in db.steps.items()}
save('inventory.json',info)
ids,G=blocks(g,'S',F);G*=1e-6
pt,P=blocks(g,'S',T)
pi,pe=blocks(g,'PEEQ',F)
require(np.array_equal(pi,ids),'peeq labels')
inst=db.rootAssembly.instances[F]
np.savez_compressed('mesh_and_gravity.npz',ids=ids,G_MPa=G,PEEQ=pe,nodes=np.asarray([[n.label]+list(n.coordinates) for n in inst.nodes]),elements=np.asarray([[e.label]+list(e.connectivity) for e in inst.elements]),pt_ids=pt)
envelope=vm(G);when=np.zeros(len(ids));tendons=[]
events={'flange':int(j[:,1].argmax()),'outer':int(j[:,5].argmax()),'concrete_tension':int(j[:,8].argmax()),'steel':int(j[:,10].argmax()),'top_displacement':int(np.argmin(abs(j[:,0]-a[a[:,9].argmax(),0]))),'top_acceleration':int(np.argmin(abs(j[:,0]-a[a[:,10].argmax(),0])))}
for i,fr in enumerate(s.frames):
 idx,D=blocks(fr,'S',F);ti,V=blocks(fr,'S',T)
 require(np.array_equal(ids,idx) and np.array_equal(ti,pt),'ip order')
 total=G+D*1e-6;v=vm(total);k=v.argmax()
 require(abs(fr.frameValue-j[i,0])<1e-5 and abs(v[k]-j[i,1])<.0001 and np.isfinite(v).all(),'peak mismatch')
 mask=v>envelope;when[mask]=fr.frameValue;envelope[mask]=v[mask]
 tendons.append((P[:,0]+V[:,0])*1e-6)
 if i in events.values():np.savez_compressed('stress_%04d.npz'%i,total_MPa=total,delta_MPa=D*1e-6)
 if i%100==0:print(i,flush=True)
np.savetxt('flange_envelope.csv',np.c_[ids,envelope,when,pe],delimiter=',',header='element,ip,max_total_VM_MPa,time_s,PEEQ_gravity',comments='',fmt=['%d','%d','%.9g','%.6f','%.9g'])
np.savetxt('tendons.csv',np.c_[j[:,0],tendons],delimiter=',',header='time_s,'+','.join('S11_MPa_E%d_IP%d'%tuple(x) for x in pt),comments='')
hist={}
for name,reg in s.historyRegions.items():
 if 'FLANGE_SOLID' not in name.upper():continue
 vals=np.asarray([reg.historyOutputs[k].data for k in ('S11','S22','S33','S12','S13','S23')])
 require(vals.shape==(6,len(a),2) and np.allclose(vals[:,:,0],a[:,0]) and np.isfinite(vals).all(),'history')
 hist[name]=vals[:,:,1].T.astype('f4')
require(len(hist)==48,'plate count')
np.savez_compressed('plate_delta_Pa.npz',time=a[:,0],**hist)
rings={}
with (ext/'ring_outputs.csv').open() as f:
 for row in csv.reader(f):
  if row[0]=='set':continue
  rings.setdefault(row[0],[]).append(list(map(float,row[1:])))
require(len(rings)==36,'ring count')
with open('rings.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['ring','nodes','Umax_m','tU_s','Amax_mps2','tA_s'])
 for n in sorted(rings):
  x=np.asarray(rings[n]);require(len(x)==len(j) and np.isfinite(x).all() and np.allclose(x[:,0],j[:,0]) and min(x[:,1])>0,n)
  u=np.hypot(x[:,2],x[:,3]);ac=np.hypot(x[:,4],x[:,5])
  w.writerow([n,int(x[0,1]),u.max(),x[u.argmax(),0],ac.max(),x[ac.argmax(),0]])
require(len(ids)==55296 and len(pt)==36 and len(a)==int(round(a[-1,0]/.005))+1,'size')
save('verified.json',dict(sha256=h,step=s.name,frames=len(j),samples=len(a),events=events,event_seconds={n:j[i,0] for n,i in events.items()},ips=len(ids),tendons=len(pt),max_mpa=float(envelope.max()),offsite_backup_verified=False,limitations=['No verified off-device ODB backup','No direct full-height section forces','No dynamic PEEQ or contact slip','Envelope sampled at field times; full dynamic flange tensors kept only for selected frames']))
db.close()

