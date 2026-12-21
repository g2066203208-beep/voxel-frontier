"""Validate the supplied templates offline. The output is a mesh test, not an Abaqus result."""
from pathlib import Path
import csv,numpy as np,hashlib,json
p=Path(__file__).resolve().parent
meta=json.loads((p/'audit.json').read_bytes())
with (p/'surfaces.csv').open(encoding='utf8') as f: rows=list(csv.DictReader(f))
def distance(X,F):
    # Project the node to the horizontal plane, then compute the nearest point on each convex quad.
    px=X[[0,2]]
    a=F[:,:,[0,2]];b=np.roll(a,-1,axis=1)
    d=b-a;w=px-a
    cr=d[:,:,0]*w[:,:,1]-d[:,:,1]*w[:,:,0]
    ok=(cr.min(axis=1)>=0)|(cr.max(axis=1)<=0)
    u=np.clip((w*d).sum(2)/(d*d).sum(2),0,1)
    dr=np.linalg.norm(w-u[:,:,None]*d,axis=2).min(axis=1)
    dr[ok]=0
    return float(np.hypot(dr,F[:,0,1]-X[1]).min())
out=[]
for mm,tag in [('100','A'),('120','A120')]:
    source=(p/('joint_'+mm+'.inp')).read_bytes()
    assert hashlib.sha256(source).hexdigest()==meta[tag]['output_sha256']
    assert source.count(b'*Equation\n')==108 and source.count(b'*Tie, name=')==2
    def faces(part):
        return np.array([[float(r[k])for k in ['x_m','y_m','z_m']] for r in rows if r['part']==part and r['mm']==mm]).reshape(-1,4,3)
    C,F=faces('CSEG_31'),faces('FLANGE_SOLID')
    assert len(C)==96 and len(F)==1080
    for A,B,name in [(C,F,'C_to_F'),(F,C,'F_to_C')]:
        nodes=np.unique(A.reshape(-1,3),axis=0)
        G=np.array([distance(x,B)for x in nodes])
        out.append(dict(mm=mm,direction=name,node_count=len(G),max_distance_mm=float(G.max()*1e3),above_0p1_mm=int((G>1e-4).sum())))
        assert G.max()<.0001
    old=b'CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING\n'
    assert source.count(old)==1
    alt=source.replace(old,b'FLANGE_SOLID-1.SURF_BEARING, CSEG_31-1.SURF_TOP\n')
    assert sum(i!=j for i,j in zip(source.splitlines(),alt.splitlines()))==1
    (p/f'joint_{mm}_reversed.inp').write_bytes(alt)
(p/'projection.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(out)
