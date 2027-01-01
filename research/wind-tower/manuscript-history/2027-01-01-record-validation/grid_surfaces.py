"""Surface and topology audit, not contact or constraint force recovery."""
from rotation_deck import mesh,split
from response import filehash,csvout,js,P
import numpy as np,io,hashlib
def digest(b):return hashlib.sha256(b).hexdigest()
def check(c):
 p=P(c)/'run.inp'
 raw=p.read_bytes();h=digest(raw)
 assert h==js(c+'_input.json')['new_sha256']
 text=raw.split(b'*Amplitude,',1)[0]
 part=split(raw)[1]
 fl=text.split(b'*Part, name=FLANGE_SOLID\n')[1].split(b'*End Part')[0]
 m=text.index(b'*Tie, name=TIE_C31_FLANGE-1,')
 tie=b'\n'.join(text[m:].split(b'\n')[:2])
 assert tie.endswith(b'CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING')and b'adjust=no' in tie
 tp,x,con=mesh(raw);X=x[con]
 a,b=fl.split(b'*Node\n')[1].split(b'*Element, type=',1)
 flx=np.loadtxt(io.BytesIO(a),delimiter=',')[:,1:]
 fld=np.loadtxt(io.BytesIO(b.split(b'\n',1)[1].split(b'*')[0]),delimiter=',',dtype=int)[:,1:]-1
 r=fl.split(b'*Elset, elset=_SURF_BEARING_S1, internal, generate\n')[1].split(b'\n')[0]
 low,high,gap=map(int,r.split(b','))
 idx=np.arange(low-1,high,gap)
 w=flx[fld[idx,:4]]
 assert abs(w[:,:,1]).max()<1.e-6
 A1=.5*abs((w[:,:,0]*np.roll(w[:,:,2],1,axis=1)-w[:,:,2]*np.roll(w[:,:,0],1,axis=1)).sum(axis=1)).sum()
 rows=[]
 for nm,label,hi,j,tno in [('top','_SURF_TOP_S4',2.8,[1,2,6,5],4),('bottom','_SURF_BOTTOM_S6',0.,[0,3,7,4],6)]:
  s=part.split(b'*Elset, elset='+label.encode()+b', internal\n')[1].split(b'*')[0]
  ls=[int(i)-1 for i in s.replace(b'\n',b',').split(b',')if i.strip()]
  ii=np.flatnonzero((abs(X[:,j,1]-hi)<1.e-6).all(1))
  np.testing.assert_equal(sorted(ls),ii)
  eds=con[ii][:,j];f=x[eds]
  uv=np.unique(eds);vs=x[uv];r=np.hypot(vs[:,0],vs[:,2])
  assert len(ii)==(96 if len(x)==720 else 192)
  assert len(uv)==(144 if len(x)==720 else 240)
  area=.5*abs((f[:,:,0]*np.roll(f[:,:,2],1,axis=1)-f[:,:,2]*np.roll(f[:,:,0],1,axis=1)).sum(axis=1)).sum()
  assert len(idx)>0 and area>0 and A1>0
  rows.append(dict(model=c,part='C31',face=nm,element=tp,side=tno,nfaces=len(ii),unique_nodes=len(uv),area_m2=area,min_radius_m=r.min(),max_radius_m=r.max(),y_m=109.2+hi,
   flange_bearing_faces=len(idx),bearing_area_m2=A1,flange_part_sha256=digest(fl),tie_keyword_sha256=digest(tie),input_sha256=h))
 return rows
if __name__=='__main__':
 rows=sum([check(k)for k in ['A90','B90','RA9','RB9','IA9','IB9']],[])
 for key in ['flange_part_sha256','tie_keyword_sha256']:assert len(set(r[key] for r in rows))==1
 for face in ['top','bottom']:
  z=[r for r in rows if r['face']==face]
  for f in ('area_m2','min_radius_m','max_radius_m'):assert np.ptp([r[f]for r in z])<1.e-6,(f,z)
  print(face,z[0]['area_m2'],z[0]['bearing_area_m2'],z[0]['min_radius_m'],z[0]['max_radius_m'])
 csvout('grid_surfaces.csv',rows)
 print('OK',len(rows))