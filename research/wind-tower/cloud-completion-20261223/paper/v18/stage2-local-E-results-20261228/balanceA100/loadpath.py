"""No jobs. Reintegrate +Y section stresses on original A100 sections.
Pa and m in arrays. Tables use MPa, MN, m and seconds. No stress nodal averaging.
Run after read_initial.py from stage2_joint_20261227/localE_20261228/balanceA100.
"""
from pathlib import Path as P
import numpy as np, csv,json,io,hashlib,os,re
home=P(__file__).resolve().parent
assert __debug__ and home.drive.upper()=='D:'
os.chdir(home)
pilot=home.parents[2]; op=pilot/'operating_20261226'; ptf=pilot/'stage2_identification_20261226'
six=pilot/'stage1_synthesis_20261226'; geo=pilot/'NEW21_I8R_R05_A100/geometry'
C,T,F,S='CSEG_31','PT_36X15P2','FLANGE_SOLID','SSEG_01'
sources={}
def src(f):
    f=P(f).resolve()
    if f not in sources:
        h=hashlib.sha256()
        with f.open('rb') as a:
            while b:=a.read(1024**2):h.update(b)
        sources[f]=h.hexdigest()
    return f
def rows(f):
    with src(f).open(encoding='utf-8-sig',newline='') as a:yield from csv.DictReader(a)
def save(name,data):
    with open(name+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def verify(x,y,tol):
    d=np.max(np.abs(np.asarray(x)-np.asarray(y)))
    assert d<tol,(d,tol);return float(d)
g=np.load(src(geo/'geometry.npz'))
meta=json.loads(src(geo/'geometry.json').read_text())
cuts={c['key']:c for c in meta['cuts']}
z3=np.load(src('initial3.npz'));receipt=json.loads(src('initial3.json').read_text())
assert receipt['initial3_sha256']==sources[src('initial3.npz')]
assert receipt['inp_sha256']==sources.get(src(op/'run.inp'))
K=['CUT%d'%j for j in range(120,128)]
deck=(op/'run.inp').read_text()
def nodes(block):
    s=block.split('*Node\n')[1].split('*Element,')[0]
    a=np.loadtxt(io.StringIO(s),delimiter=',')
    assert np.array_equal(a[:,0],np.arange(1,len(a)+1))
    return a[:,1:]
def geom_check(f):
    s=src(f).read_text()
    def part(key):return s.split('*Part, name='+key+'\n')[1].split('*End Part')[0]
    c=part(C);x=nodes(c);x[:,1]+=109.2
    el=np.loadtxt(io.StringIO(c.split('*Element, type=C3D8R\n')[1].split('*')[0]),delimiter=',',dtype=int)
    assert np.array_equal(el[:,0],np.arange(1,385))
    Pn=nodes(part(T));Fn=nodes(part(F));Fn[:,1]+=112
    assert 'CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING' in s and 'SSEG_01-1.SURF_BOTTOM, FLANGE_SOLID-1.SURF_TOP' in s
    assert 'material=STRAND_1860\n0.00112,' in part(T) and ', GRAV, 9.81, 0., -1., 0.' in s
    ns={k:int(n)-1 for k,n in re.findall(r'\*Nset, nset=(SET_PT_TOP_NODE_\d+|FL_A\d+_\d+), instance=.*\n +(\d+),',s)}
    eq=[]
    for b in s.split('*Equation\n5\n')[1:]:
        if not b.startswith('SET_PT_TOP_NODE_'):continue
        abc=[l.split(',') for l in b.splitlines()[:5]]
        t=abc[0][0];d=int(abc[0][1]);p=Pn[ns[t]]
        w=np.array([-float(i[2])for i in abc[1:]])
        a=np.array([Fn[ns[i[0]]]for i in abc[1:]])
        assert float(abc[0][2])==1 and all(int(i[1])==d for i in abc) and abs(w.sum()-1)<1.e-7
        err=np.linalg.norm((w@a-p)[[0,2]])
        assert err<1.e-5
        eq.append((t,d,err))
    assert len(eq)==len(set((i,j)for i,j,v in eq))==108
    rad=np.linalg.norm(x[np.isclose(x[:,1],112.),:][:,[0,2]],axis=1)
    pr=np.linalg.norm(Pn[1::2][:,[0,2]],axis=1)
    verify(pr,1.75,1.e-6)
    return x,el[:,1:]-1,dict(n_eq=len(eq),tendon_radius_m=float(pr.mean()),top_inner_m=float(rad.min()),top_outer_m=float(rad.max()),max_planar_error_m=float(max(v for _,_,v in eq)))
x,el,geo3=geom_check(op/'run.inp')
x6,el6,geo6=geom_check(six/'run.inp');verify(x,x6,1.e-8);assert np.array_equal(el,el6)
print(geo3,geo6)
# shape-function independent area and centroid check for each horizontal slice
cell=x[el];cent=cell.mean(1)
mapping={}
for k in K[:4]:
    a=g[k+'_area'];xyz=g[k+'_r'];id=g[k+'_element_ids']-1
    ref_y=cuts[k]['height_m']
    verify(cent[id,1],ref_y,1.e-5)
    ordered=[]
    for he in cell[id]:
        top=he[he[:,1]>ref_y];bot=he[he[:,1]<ref_y]
        # Abaqus C3D8 edges, one end per face
        mids=[]
        for j,l in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
            if (he[j,1]-ref_y)*(he[l,1]-ref_y)<0:
                mids.append((he[j]+he[l])/2)
        assert len(mids)==4
        pts=np.asarray(mids)[:,[0,2]];u=pts-pts.mean(0)
        pts=pts[np.argsort(np.arctan2(u[:,1],u[:,0]))];other=np.roll(pts,-1,axis=0)
        cross=pts[:,0]*other[:,1]-pts[:,1]*other[:,0]
        ordered.append([cross.sum()/2,*((pts+other)*cross[:,None]).sum(0)/(3*cross.sum())])
    ar=np.array(ordered)
    verify(a,ar[:,0],1.e-6);verify(xyz[:,[0,2]],ar[:,1:],1.e-5)
    r=np.linalg.norm(xyz,axis=1);inside=r<r.mean()
    assert sum(inside)==48
    mapping[k]=(id,a,xyz,r,inside)
# integrate the volume between first and last cut using isoparametric Gauss quadrature
sign=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
volume=0.
for he in cell:
    lo,hi=he[:,1].min(),he[:,1].max()
    f0=max(0.,(109.55-lo)/(hi-lo));f1=min(1.,(111.65-lo)/(hi-lo))
    assert f0<f1
    slab=he.copy()
    for j,y in enumerate(he[:,1]):
        end=[l for l in range(8) if (sign[j]!=sign[l]).sum()==1 and abs(he[l,1]-y)>.2]
        assert len(end)==1
        l=end[0];t=f0 if abs(y-lo)<1.e-5 else 1.-f1
        slab[j]=he[j]+t*(he[l]-he[j])
    for q in sign/np.sqrt(3):
        D=np.array([sign[:,i]*np.prod(np.delete(1+sign*q,i,axis=1),axis=1)/8 for i in range(3)])
        det=np.linalg.det(D@slab);assert det>0;volume+=det
print('volume',volume,'weight kN',volume*2.4*9.81)
