"""Compare Viewer field values with CSV source fields then archive unmodified rendered PNGs."""
import json,zipfile,struct
from pathlib import Path as P
import numpy as np
from bundle import put
import hoop
import hashlib
def archive(label,tags,src='cuts'):
 dest=P('records')/(label+'_cuts.zip')
 with zipfile.ZipFile(dest,'w')as z:
  for t in tags:
   d=P(src)/t;p=json.loads((d/'check.json').read_text())
   m,a,h=hoop.aszip(t)
   assert p['case']==t and int(h['frame'])==p['frame']
   e=m['C_el']-1;x=m['C_x'][e].mean(1);phi=np.degrees(np.arctan2(x[:,2],x[:,0]))
   j=np.flatnonzero(abs(phi+48.75)<0.01);assert np.array_equal(j+1,p['labels'])
   S=a['C_S'][j].astype(float)[:,[[0,3,4],[3,1,5],[4,5,2]]]/1.e6
   a1=np.radians(phi[j]);tt=np.stack((-np.sin(a1),np.zeros(len(j)),np.cos(a1)),axis=1)
   for k,v in [('Hoop_MPa',hoop.elemproj(S,tt)),('Axial_MPa',S[:,1,1]),('Smax_MPa',np.linalg.eigvalsh(S)[:,2])]:
    assert np.max(abs(np.array(p['data'][k])-v))<1e-9
    png=(d/(k+'.png')).read_bytes()
    assert png[:8]==b'\x89PNG\r\n\x1a\n'and struct.unpack('>II',png[16:24])==(1160,1160)
    put(z,t+'/'+k+'.png',png)
   put(z,t+'/check.json',(d/'check.json').read_bytes())
 with zipfile.ZipFile(dest)as z:assert z.testzip()is None and len(z.namelist())==4*len(tags)
 print(dest,len(tags)*3,hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=='__main__':
 archive('grid',['REF','R60','B60','M4','G0','GR','GB','GM'])
 archive('tangent',['ZR','ZB'])
 archive('pair',['GR','GB','ZR','ZB'],'interface')

 archive('interior',['IR','IB'],'interface')
