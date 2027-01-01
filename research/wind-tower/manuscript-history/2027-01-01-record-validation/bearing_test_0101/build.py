"""Build three displacement-compatible research variants of the unmodified prestress-only deck.
Python 3 with numpy. Run in a new folder containing the supplied source.inp.gz.
All dimensions are metres internally. No job is submitted by this script.
"""
from pathlib import Path as P
import math,numpy as np,re,io,csv,json,hashlib,gzip,sys
from collections import Counter
refhash='d0623e20af5b0fbbe59419c3170ad64fcba6e01071ea7e852e617b6cbefe0082'
h=lambda p:hashlib.sha256(p).hexdigest()
def get():
 raw=gzip.decompress(P('source.inp.gz').read_bytes())
 assert h(raw)==refhash and b'\r'not in raw
 t=raw.decode('ascii')
 assert t.count('*Step,')==1 and '*Step, name=PT_BALANCE, nlgeom=YES'in t
 assert t.count('*Contact Pair')==1 and t.count('*Equation\n5\n')==108
 assert 'PT_36X15P2-1.SET_PT_ALL_ELEMS, 1.28e+09' in t and ' 0.57,'in t
 assert '*Plastic\n 3.15e+08,0.'in t
 return t
F='FLANGE_SOLID';C='CSEG_31';T='PT_36X15P2'
def part(t,key):
 a=t.split('*Part, name='+key+'\n')[1].split('*End Part')[0]
 block=a.split('*Node\n')[1].split('*')[0]
 p=np.loadtxt(io.StringIO(block),delimiter=',')
 assert np.array_equal(p[:,0],np.arange(len(p))+1)
 txt=a.split('*Element, type=')[1].split('\n',1)[1].split('*')[0]
 el=np.loadtxt(io.StringIO(txt),delimiter=',',dtype=np.int64)
 assert np.array_equal(el[:,0],np.arange(len(el))+1)
 return p[:,1:].copy(),el[:,1:]-1,block
def node_replace(t,key,x):
 p,e,block=part(t,key)
 mod=np.any(p!=x,axis=1)
 assert p.shape==x.shape and np.array_equal(p[:,1],x[:,1])
 lines=block.splitlines(True)
 assert len(lines)==len(x) and block.endswith('\n')
 for j in np.flatnonzero(mod):
  lines[j]='%7d, %.13g, %.13g, %.13g\n'%(j+1,*x[j])
 if mod.any():
  assert t.count(block)==1
  t=t.replace(block,''.join(lines))
 assert np.max(abs(part(t,key)[0]-x))<2e-11
 return t,int(mod.sum())
def unit(p):
 m=np.hypot(p[...,0],p[...,2])
 assert np.min(m)>0
 return np.stack([p[...,0]/m,np.zeros_like(m),p[...,2]/m],axis=-1)
rad=lambda p:np.hypot(p[...,0],p[...,2])
def holes(t,conn):
 cnt=Counter(tuple(sorted((int(a),int(b))))for c in conn[4608:,4:]for a,b in zip(c,np.roll(c,1)))
 loop={}
 for (i,j),n in cnt.items():
  if n==1:
   loop.setdefault(i,[]).append(j);loop.setdefault(j,[]).append(i)
 ids={k:int(v)-1 for k,v in re.findall(r'\*Nset, nset=(FL_A\d+_[1-4]|SET_PT_TOP_NODE_\d+), instance=[A-Z0-9_-]+\n\s*(\d+)',t)}
 assert len(ids)==180
 out=[]
 for i in range(1,37):
  cn='%02d'%i;pts=[ids['FL_A'+cn+'_'+str(n)]for n in range(1,5)]
  pt=ids['SET_PT_TOP_NODE_'+cn]
  a=[pts[0]]
  while len(a)<6:
   a.append(sorted(set(loop[a[-1]])-set(a))[0])
  assert a[0]in loop[a[-1]]and set(pts)<=set(a)
  out.append((cn,pt,np.array(pts),np.array(a)))
 assert len({int(p)for _,_,_,f in out for p in f})==216
 return out
def area(pts):
 x,z=pts[:,0],pts[:,2];return abs(x@np.roll(z,-1)-z@np.roll(x,-1))/2
signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def jac(p,e):
 x=p[e];vol=np.zeros(len(e));det0=1e6;scaled=1.0
 for k,point in enumerate(np.vstack((signs/np.sqrt(3),signs))):
  d=np.stack([signs[:,a]*np.prod(np.delete(1+signs*point,a,axis=1),axis=1)/8 for a in range(3)])
  J=d@x;dd=np.linalg.det(J)
  if k<8:vol+=dd
  det0=min(det0,dd.min());scaled=min(scaled,(dd/np.linalg.norm(J,axis=2).prod(1)).min())
 assert det0>0 and scaled>.1,(det0,scaled)
 return dict(volume_m3=float(vol.sum()),min_det=float(det0),min_scaled=float(scaled))
def config(t,tag,dP,dC):
 f,fe,_=part(t,F);c,ce,_=part(t,C);p,pe,_=part(t,T)
 assert (len(f),len(c),len(p))==(10368,720,72)
 f0=f.copy();c0=c.copy();p0=p.copy()
 R=1.985;A=1.750;B=R-dC
 # Relocate each of the six aperture vertices by the same vector, on all four layers.
 # The hole perimeter, opening area and assigned four-point first moment are invariant.
 rings=holes(t,fe)
 rads=[1.6,1.70,1.735,1.765,1.82,1.90,1.985,2.100,2.220,2.340,2.440,2.485]
 for ring,r in enumerate(rads):
  idx=np.where((np.arange(len(f))%2592)//216==ring)[0];assert len(idx)==864
  old=f[idx]
  assert max(abs(rad(old)-r))<.006
  if ring in [0,10,11]:continue
  if ring<=2:d=dP*(r-1.6)/.135
  elif ring<=6:d=dP-(dP+dC)*(r-1.765)/.220
  else:d=-dC*(2.44-r)/.455
  if ring>=6:f[idx]+=d*(old*np.array([1.,0.,1.]))/r
  else:f[idx]+=d*unit(old)
 rows=[]
 for code,it,pts,loop in rings:
  assert p[it,1]>112
  v=unit(p[it])*dP;p[it]+=v
  for l in range(4):
   nodes=loop-2592*l;f[nodes]=f0[nodes]+v
  matches=[v for v in t.split('*Equation\n') if v.startswith('5\nSET_PT_TOP_NODE_'+code+',')]
  assert len(matches)==3
  a=np.array([[-float(r.split(',')[2])for r in m.splitlines()[2:6]]for m in matches])
  assert np.max(abs(a-a[0]))<1e-11 and abs(a[0].sum()-1)<1e-11
  w=a[0]
  off=np.fromstring(t.split('*Instance, name=FLANGE_SOLID-1, part=FLANGE_SOLID\n')[1].splitlines()[0],sep=',')
  assert np.array_equal(off,[0,112,0])
  rr=w@f[pts]+off;rr0=w@f0[pts]+off
  assert max(abs((rr-p[it])-(rr0-p0[it])))<1e-10
  assert np.linalg.norm(rr-p[it])<4e-6
  assert abs(area(f[loop])-area(f0[loop]))<1e-11
  rows.append(dict(name=tag,bundle=int(code),tendon_node=int(it+1),radius_mm=rad(p[it])*1000,offset_um=np.linalg.norm(rr-p[it])*1e6,aperture_mm2=area(f[loop])*1.e6,min_aperture_to_bearing_mm=1000*(B*math.cos(math.pi/48)-max(rad(f[loop]))),upper_hole_nodes=' '.join(str(int(i+1))for i in loop)))
 assert np.array_equal(p[pe[:,0]],p0[pe[:,0]])
 # Keep outer surface, lower joint and bottom attachments. Vary inner radius linearly over the top concrete segment.
 for z in np.unique(c[:,1]):
  ids=np.flatnonzero(c[:,1]==z)
  idx=ids[np.argsort(rad(c[ids]))].reshape(3,48)
  for g,ii in enumerate(idx):
   assert np.ptp(rad(c[ii]))<1e-6
   c[ii]-=dC*(1-g/2)*z/c[:,1].max()*unit(c[ii])
 assert np.array_equal(c[c[:,1]==0],c0[c[:,1]==0])
 # Audit contact footprint of both 48-sided polygons before assembly.
 co=c[c[:,1]==c[:,1].max()];ang=np.arctan2(co[:,2],co[:,0])
 q=co[np.argsort(rad(co))[:48]]
 assert max(abs(rad(q)-B))<1e-6
 inner=f[1296:1512];a=np.arctan2(inner[:,2],inner[:,0]);ang0=((a%(math.pi/24))-math.pi/48)
 miss=rad(inner)*np.cos(ang0)-B*math.cos(math.pi/48)
 assert max(abs(miss))<6e-7,max(abs(miss))
 assert np.max(abs(f[:,1]-f0[:,1]))==0
 details=dict(case=tag,RT_mm=round((A+dP)*1000),Ri_mm=round(B*1000),e_mm=round((B-A-dP)*1000),hole_min_mm2=min(q['aperture_mm2']for q in rows),hole_max_mm2=max(q['aperture_mm2']for q in rows),minimum_hole_clearance_mm=min(q['min_aperture_to_bearing_mm']for q in rows),axis_to_inner_face_lower_bound_mm=1000*(B*math.cos(math.pi/48)-A-dP),inclination_deg=math.degrees(math.atan(dP/112.1)),max_mismatch_um=max(abs(miss))*1.e6,flange=jac(f,fe),concrete=jac(c,ce))
 assert details['minimum_hole_clearance_mm']>0
 out=t
 for key,x in [(F,f),(C,c),(T,p)]:out,details['moved_'+key]=node_replace(out,key,x)
 check=out
 for key in [F,C,T]:
  if details['moved_'+key]:
   bb=part(t,key)[2];cc=part(out,key)[2]
   assert check.count(cc)==1;check=check.replace(cc,bb)
 assert check==t
 target=out.encode('ascii');details['sha256']=h(target)
 details['bytes']=len(target)
 assert tag!='REF' or details['sha256']==refhash
 d=P(tag);d.mkdir(exist_ok=True)
 (d/'scratch').mkdir(exist_ok=True)
 if (d/'trial.inp').exists():assert (d/'trial.inp').read_bytes()==target
 else:(d/'trial.inp').write_bytes(target)
 if not (d/'trial.inp.gz').exists():(d/'trial.inp.gz').write_bytes(gzip.compress(target,compresslevel=9,mtime=0))
 return details,rows
def main():
 t=get();records=[];holes1=[]
 for p in [('REF',0.,0.),('R60',.060,0.),('B60',0.,.060),('RB60',.060,.060)]:
  d,c=config(t,*p);records.append(d);holes1.extend(c)
  d['weight_delta_kg']=2400*(d['concrete']['volume_m3']-records[0]['concrete']['volume_m3'])+7850*(d['flange']['volume_m3']-records[0]['flange']['volume_m3'])
  d['strip_ratio']=6*1120*1280*d['e_mm']/(2*math.pi*d['Ri_mm']/36*100**2*315)
  print(d['case'],d['sha256'][:10],round(d['strip_ratio'],5),round(d['minimum_hole_clearance_mm'],3),round(d['weight_delta_kg'],5),d['flange']['min_scaled'])
 P('geometry.json').write_text(json.dumps({d['case']:d for d in records},indent=2)+'\n',encoding='utf8')
 with P('aperture.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,list(holes1[0]),lineterminator='\n');w.writeheader();w.writerows(holes1)
if __name__=='__main__':main()
