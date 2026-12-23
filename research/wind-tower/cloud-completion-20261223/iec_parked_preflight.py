"""Preflight the ACTUAL TurbSim field before spending a native OpenFAST solve."""
from pathlib import Path
import hashlib, struct, sys, json, math
import numpy as np
p=Path(sys.argv[1]);target=float(sys.argv[2]);output=Path(sys.argv[3])
with p.open('rb') as f:
    h=struct.unpack('<h4i6f6fi',f.read(70)); f.read(h[-1]);offset=f.tell()
ident,nz,ny,ntr,nt=h[:5]
dz,dy,dt,uh,hub,z0=h[5:11]
assert (ident,nz,ny,ntr,nt)==(8,51,51,16,14000),(ident,nz,ny,ntr,nt)
assert abs(dt-.05)<1e-7 and abs(hub-161.368806)<1e-4
assert p.stat().st_size==offset+nt*3*(nz*ny+ntr)*2
sc=np.array(h[11:16:2]);ofs=np.array(h[12:17:2]);assert np.all(sc!=0)
a=np.memmap(p,dtype='<i2',mode='r',offset=offset,shape=(nt,nz*ny+ntr,3))
v=(a[2000:14000,(nz//2)*ny+ny//2,:].astype(float)-ofs)/sc
m=v.mean(0);angle=math.degrees(math.atan2(m[2],math.hypot(m[0],m[1])))
assert abs(angle-8)<1.,(angle,m)
assert abs(np.linalg.norm(m)/target-1)<.03,m
with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
record=dict(bts_sha256=digest,target_speed_mps=target,mean_uvw_mps=m.tolist(),angle_deg=angle,samples=len(v),dt_s=dt,scope='actual hub-grid velocity vectors, 100–699.95 s')
output.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
