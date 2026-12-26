"""Compare A100 through-thickness stress moments on fixed physical sampling lines.
Execute from stage2_material_20261227 with python -B column_analysis.py.
No FE jobs, ODB editing, extrapolation to nodes, or code stress classification.
"""
from pathlib import Path as P
import os,sys,numpy as np,pandas as pd,io,json
root=P.cwd();m=P('../mesh_20261226').resolve();src=P('../stage1_synthesis_20261226').resolve()
os.chdir(m);sys.path.insert(0,str(m))
from compare_mesh import Data,vm,weighted,fsha,plate,info
A=Data(3);B=Data(6)
os.chdir(root)
assert __debug__ and root.drive.upper()=='D:'
from hashlib import sha256
coarse=m.parent/'operating_20261226'
cap=src/'C48'
load6=np.load(m/'L6/critical.npz')
load48=np.load(cap/'critical.npz')
G48=np.load(cap/'initial.npz')
for key in ['plate_conn','plate_xyz']:
 assert np.array_equal(B.h[key],G48[key])
def save(name,rows):
 pd.DataFrame(rows).to_csv('column_'+name+'.csv',index=False,lineterminator='\n',float_format='%.12g')
sources=[]
for folder,meta,keys in [(m,m/'mesh_evidence.json',['run.inp','L3/initial.npz','L6/initial.npz','L6/critical.npz']),(src,src/'circ_evidence.json',['run.inp','C48/initial.npz','C48/critical.npz'])]:
 h=json.loads(meta.read_text())['hashes']
 for path in keys:
  observed=fsha(folder/path)
  assert observed==h[path]
  sources.append(dict(folder=folder.name,item=path,sha256=observed))
sources.append(dict(folder=coarse.name,item='run.inp',sha256=info['source_sha256']))
# Global solid stresses. Verify plate part, instance, solid section, no section orientation.
for folder,model in [(coarse,A),(m,B),(src,B)]:
 raw=(folder/'run.inp').read_bytes()
 part=raw.split(b'*Part, name=FLANGE_SOLID\n*Node\n')[1].split(b'*End Part')[0]
 assert part.count(b'*Solid Section')==1 and b'orientation' not in part.lower()
 assert b'*Element, type=C3D8I\n' in part and b'nlgeom=yes' not in raw.lower()
 nd,el=part.split(b'*Element, type=C3D8I\n')
 nums=np.loadtxt(io.BytesIO(nd),delimiter=',')
 conn=np.loadtxt(io.BytesIO(el.split(b'*Elset')[0]),delimiter=',',dtype=int)
 assert np.array_equal(conn[:,0],np.arange(1,1+len(conn))) and np.array_equal(model.h['plate_conn'],conn[:,1:])
 assert np.array_equal(nums[:,0],np.arange(1,1+len(nums)))
 pts=nums[conn[:,1:]-1,1:]
 assert np.max(abs(pts[:,:4,:][:,:,[0,2]]-pts[:,4:,:][:,:,[0,2]]))<1e-10
 assert abs(nums[:,2].min())<1.e-12 and abs(nums[:,2].max()-.1)<2.e-9
 instance=raw.split(b'*Instance, name=FLANGE_SOLID-1, part=FLANGE_SOLID\n')[1].split(b'*End Instance')[0]
 assert np.array_equal(np.loadtxt(io.BytesIO(instance),delimiter=','),[0.,112.,0.])
 assert np.max(abs(nums[:,1:]+[0,112,0]-model.h['plate_xyz']))<1e-5
 if folder==m:reference=part
 if folder==src:assert reference==part
def lines(d):
 x=d.xyz.reshape(-1,3);xz=x[:,[0,2]];w=d.w.ravel()
 elem,col,n=np.unique(xz.round(9),axis=0,return_inverse=True,return_counts=True)
 assert len(elem)==9216 and np.all(n==2*d.L)
 i=np.lexsort((x[:,1],col.ravel())).reshape(9216,-1)
 assert np.max(abs(xz[i]-elem[:,None]))<1.e-9
 ww=w[i];vol=ww.sum(1);p=ww/vol[:,None]
 y=x[i,1];mid=np.sum(p*y,axis=1);depth=y-mid[:,None]
 second=np.sum(p*depth**2,axis=1);t=np.sqrt(12*second)
 assert np.max(abs(mid-112.05))<1.e-9 and np.max(abs(t-.1))<2.e-9
 assert np.all(np.diff(y,axis=1)>0) and np.max(abs((p*depth).sum(1)))<1.e-12
 return dict(i=i,xz=elem,vol=vol,p=p,y=y,eta=depth*2/t[:,None],t=t,w=ww)
a=lines(A);b=lines(B)
assert np.array_equal(a['xz'],b['xz']) and np.max(abs(a['vol']-b['vol']))<1e-12
xz=a['xz'];rad=np.linalg.norm(xz,axis=1);ang=np.degrees(np.arctan2(xz[:,1],xz[:,0]))%360
groups={'inner':rad<2.35,'outer':rad>=2.35}
assert groups['outer'].sum()==1728
def head(k):
 return dict(line_id=k+1,x_m=xz[k,0],z_m=xz[k,1],r_m=rad[k],angle_deg=ang[k])
def analyze(d,gravity,delta):
 # eta = 2(y-y0)/h; sum p eta**2 = 1/3. Orthogonal residual has zero moments.
 p=d['p'];eta=d['eta']
 S=(gravity.astype(float)+delta)/1e6
 S=S.reshape(-1,6)[d['i']]
 M=np.einsum('ij,ijk->ik',p,S)
 Bf=3*np.einsum('ij,ijk->ik',p*eta,S)
 LIN=M[:,None]+eta[:,:,None]*Bf[:,None]
 R=S-LIN
 assert np.max(abs(np.einsum('ij,ijk->ik',p,R)))<1.e-7
 assert np.max(abs(np.einsum('ij,ijk->ik',p*eta,R)))<1.e-7
 vmS=vm(S);vmM=vm(M);vmB=vm(Bf);vmR=vm(R)
 face0=vm(M-Bf);face1=vm(M+Bf)
 face=np.maximum(face0,face1)
 energy=np.sum(p*vmS**2,axis=1)
 assert np.allclose(energy,vmM**2+vmB**2/3+np.sum(p*vmR**2,axis=1),rtol=1e-10,atol=1e-8)
 return dict(geo=d,tensor=S,M=M,B=Bf,F=face,upper=face1,lower=face0,V=vmS,vmM=vmM,vmB=vmB,vmR=vmR,linear=vm(LIN))
def anchor(result,k):
 g=result['geo'];j=int(result['V'][k].argmax());ip=g['i'][k,j]
 return dict(element=ip//8+1,ip=ip%8+1,y_m=g['y'][k,j],ip_peak_MPa=result['V'][k,j],mem_MPa=result['vmM'][k],bend_MPa=result['vmB'][k],top_fit_MPa=result['upper'][k],bottom_fit_MPa=result['lower'][k],fit_at_ip_MPa=result['linear'][k,j],residual_at_ip_MPa=result['vmR'][k,j])
def l2(v,q,map_w):
 return 100*np.sqrt(np.sum(map_w[:,None]*(v-q)**2*[1,1,1,2,2,2])/np.sum(map_w[:,None]*v**2*[1,1,1,2,2,2]))
records=[];fixed=[];change=[];profiles=[];signed=[]
z3=pd.read_csv(m/'mesh_zones.csv')
z48=pd.read_csv(src/'circ_zones.csv')
for frame in [None,237,242,374]:
 state='Gravity' if frame is None else 'WE_'+str(frame);t=None if frame is None else frame*.25
 tensors=[A.h,B.h,G48]
 if frame is None:delta=[0,0,0]
 else:
  key=plate+'_'+str(frame)+'_dS_Pa'
  delta=[A.tensors[plate][frame],load6[key],load48[key]]
  assert np.array_equal(delta[1],B.tensors[plate][frame])
  for f,array in zip(['operating_20261226','mesh_20261226','stage1_synthesis_20261226'],delta):
   sources.append(dict(folder=f,item=key+' (little-endian float32, C order)',sha256=sha256(array.astype('<f4').tobytes()).hexdigest()))
 cases={id:analyze(g,h['Gravity_'+plate],d) for id,g,h,d in zip(['L3S24','L6S24','L6S48'],[a,b,b],tensors,delta)}
 for group,mask in groups.items():
  base=dict(state=state,time_s=t,zone=group)
  W=a['vol'][mask]
  peakIds={}
  for code,r in cases.items():
   V=r['V'];g=r['geo'];w=g['w'][mask]
   idx=np.flatnonzero(mask);k=idx[V[mask].max(axis=1).argmax()]
   peakIds[code]=k
   pk=anchor(r,k)
   row=dict(**base,model=code,n_columns=len(idx),volume_m3=W.sum(),**head(k),**pk)
   row['ip_q99_MPa']=weighted(V[mask],w,.99)
   for field,label in [('vmM','mem'),('vmB','bend'),('F','face')]:
    val=r[field][mask]
    row[label+'_peak_MPa']=val.max()
    row[label+'_q99_MPa']=weighted(val,W,.99)
    row[label+'_peak_line']=idx[val.argmax()]+1
   row['res_q99_MPa']=weighted(r['vmR'][mask],w,.99)
   if code!='L6S48':
    ref=z3.query('state==@state and zone==@group and layers==@A.L') if code=='L3S24' else z3.query('state==@state and zone==@group and layers==@B.L')
    assert len(ref)==1 and abs(row['ip_peak_MPa']-ref.peak_MPa.iloc[0])<2.e-5 and abs(row['ip_q99_MPa']-ref.q99_MPa.iloc[0])<2.e-5
   elif frame is not None:
    ref=z48.query('frame==@frame and region==@group')
    assert len(ref)==1 and abs(row['ip_peak_MPa']-ref.peak48.iloc[0])<2.e-5 and abs(row['ip_q99_MPa']-ref.q99_48.iloc[0])<2.e-5
   records.append(row)
  for selected in sorted(set(peakIds.values())):
   for code,r in cases.items():
    fixed.append(dict(**base,**head(selected),selected_by='+'.join(k for k,v in peakIds.items() if v==selected),model=code,**anchor(r,selected)))
  for left,right in [('L3S24','L6S24'),('L6S24','L6S48')]:
   first=cases[left];second=cases[right]
   row=dict(**base,before=left,after=right,mem_tensor_L2_pct=l2(first['M'][mask],second['M'][mask],W),bend_tensor_L2_pct=l2(first['B'][mask],second['B'][mask],W))
   for field,label in [('V','ip'),('vmM','mem'),('vmB','bend'),('F','face')]:
    p=first[field][mask];q=second[field][mask]
    i1=first['geo']['w'][mask] if label=='ip' else W
    i2=second['geo']['w'][mask] if label=='ip' else W
    row[label+'_peak_pct']=100*(q.max()/p.max()-1)
    row[label+'_q99_pct']=100*(weighted(q,i2,.99)/weighted(p,i1,.99)-1)
   change.append(row)
  # Reconstruct each layer's shape on the same steel-24, six-layer peak line.
  site=peakIds['L6S24']
  for code,r in cases.items():
   g=r['geo']
   entry=dict(**base,model=code,**head(site))
   for f in ['M','B']:
    for suffix,value in zip(['11','22','33','12','13','23'],r[f][site]):
     entry[f+'_'+suffix+'_MPa']=value
   signed.append(entry)
   for j,ip in enumerate(g['i'][site]):
    signed_s={'S'+suffix+'_MPa':value for suffix,value in zip(['11','22','33','12','13','23'],r['tensor'][site,j])}
    profiles.append(dict(**base,model=code,line_id=site+1,**signed_s,element=ip//8+1,ip=ip%8+1,y_m=g['y'][site,j],weight=g['p'][site,j],eta=g['eta'][site,j],VM_MPa=r['V'][site,j],fit_MPa=r['linear'][site,j],residual_MPa=r['vmR'][site,j]))
save('moments',signed);save('summary',records);save('same_line',fixed);save('change',change);save('profiles',profiles);save('sources',sources)
print(len(records),len(fixed),len(change),len(profiles))
