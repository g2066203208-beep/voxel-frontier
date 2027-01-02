"""Find intervals of active ground rotations that meet the project's spectrum screen.

Run from the record-validation folder with WT_RECORDS set as in analyse.py.
The CSV reference is the V34 source, not the result of the present analysis.
"""
from pathlib import Path as P
import sys,os,csv,json,math,hashlib
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent))
from analyse import base,loadrec,rows,H
import numpy as np
from scipy.linalg import expm
from scipy.signal import lfilter
from scipy.spatial import ConvexHull
p2=math.pi/2
dt=.005
damping=.05
book=P(os.environ.get('WT_V34','V34' if P('V34').exists() else '../2027-01-01-hybrid-tower-v34'))/'paper/data'
def save(name,t):
    with (here/name).open('w',encoding='utf8',newline='')as fp:
        w=csv.DictWriter(fp,list(t[0]),lineterminator='\n')
        w.writeheader();w.writerows(t)
def parts(T):
    om=2*np.pi/T
    G=np.array([[0,1,0,0],[-om**2,-2*damping*om,-1,0],[0,0,0,1],[0,0,0,0.]])
    E=expm(dt*G)
    F=E[:2,:2]
    fb=E[:2,3]/dt
    fa=E[:2,2]-fb
    return om,F,fa,fb
def response(g,T):
    # First-order hold for the two acceleration components; resting initial state.
    assert g.shape[0]==2 and not np.any(g[:,0])
    om,F,fa,fb=parts(T)
    U=F-np.trace(F)*np.eye(2)
    b=om**2*np.array([fb[0],(U@fb+fa)[0],(U@fa)[0]])
    return lfilter(b,[1,-np.trace(F),np.linalg.det(F)],g,axis=-1)
def vectors(t):
    t=np.atleast_1d(t)
    return np.stack((np.cos(t),np.sin(t)),1)
def support(z):
    h=ConvexHull(z)
    uv=z[h.vertices]
    proj=np.vstack((uv,-uv))
    return proj[ConvexHull(proj).vertices]
def scale(hlist,target):
    # Ground actively rotated by theta: g'x = gx cos(theta) - gz sin(theta).
    # Axis order x,z. The central symmetry handles the absolute peak.
    return [[h*np.array([1.,-1.])/(7*target) for h in hlist],
            [h[:,::-1]/(7*target) for h in hlist]]
def ratios(axes,t):
    v=vectors(t)
    return np.stack([sum((v@h.T).max(1) for h in ax) for ax in axes],axis=1)
def gap(axes,t):return 100*np.max(abs(ratios(axes,t)-1),1)
def breakpoints(ax):
    # For a hull vertex change, two adjacent vertices tie. Their supporting
    # direction is an outward facet normal. Use all normals for the seven pairs.
    z=[]
    for h in ax:
        n=ConvexHull(h).equations[:,:2]
        t=np.arctan2(n[:,1],n[:,0])
        z.extend(t[(0<t)&(t<p2)])
    t=np.unique(np.r_[0.,z,p2])
    mid=vectors((t[:-1]+t[1:])*.5)
    s=sum(h[np.argmax(mid@h.T,axis=1)] for h in ax)
    r=np.linalg.norm(s,axis=1)
    phi=np.arctan2(s[:,1],s[:,0])
    out=[]
    for lim in [.8,1.2]:
        for sign in [-1.,1.]:
            th=phi+sign*np.arccos(np.minimum(1,lim/r))
            th%=2*math.pi
            inc=(r>=lim-1.e-14)&(th>=t[:-1]-2e-13)&(th<=t[1:]+2e-13)
            out.extend(np.clip(th[inc],0.,p2))
    return out
def bands(axes):
    r=[0.,p2]
    for ax in axes:r.extend(breakpoints(ax))
    t=np.unique(r)
    t=t[np.r_[True,np.diff(t)>2e-12]]
    assert abs(t[-1]-p2)<1e-9;t[-1]=p2
    mid=(t[:-1]+t[1:])*.5
    ok=gap(axes,mid)<=20.
    ids=np.flatnonzero(ok)
    # A singleton would need separate handling and is not silently discarded.
    for j in np.where(gap(axes,t)<=20.+1.e-9)[0]:
        assert (j>=1 and ok[j-1])or(j<len(ok)and ok[j]),('singleton',j)
    arcs=[]
    for j in ids:
        if arcs and arcs[-1][1]==t[j]:arcs[-1][1]=t[j+1]
        else:arcs.append([t[j],t[j+1]])
    for l,r in arcs:
        assert np.max(gap(axes,[l,r]))<=20.+1e-8
        if l>1e-10:assert abs(gap(axes,l)[0]-20.)<1e-8
        if r<p2-1.e-10:assert abs(gap(axes,r)[0]-20.)<1.e-8
    return np.array(arcs).reshape(-1,2)
def readv34():
    v=rows(book/'records_individual.csv')
    assert len(v)==630
    specs={};modes={}
    for z in v:
        k=z['scenario'];j=int(z['mode'])
        specs.setdefault(k,{}).setdefault(j,{})[z['record']]=z
        if j in modes:assert float(z['T_s'])==modes[j]
        modes[j]=float(z['T_s'])
    assert len(specs)==9 and len(modes)==10
    return specs,modes
def readg():
    cfg={r['scenario'][1]+r['record_id']:r for r in rows(base/'input_manifest63.csv')}
    assert {key:r['input_sha256']for key,r in cfg.items()}==json.loads((here.parent.parent/'A90_input.json').read_text('utf8'))['records']
    return cfg
def calc():
    ref,Ts=readv34()
    cfg=readg()
    old=rows(book/'records_curves.csv')
    prev=rows(book/'records_rotation.csv')
    sums=[];spans=[];cuts=[];hulls=[];checks=[];groups={}
    for sc,group in ref.items():
        valid=[k for k in cfg if 'I'+k[:2]==sc]
        assert len(valid)==7
        z={k[1:]:loadrec(cfg[k]) for k in valid}
        axes=[]
        for j,T in sorted(Ts.items()):
            case=group[j];assert set(z)==set(case)
            tgt={float(row['target'])for row in case.values()};assert len(tgt)==1
            tg=tgt.pop();hl=[]
            for rid,g in sorted(z.items()):
                row=case[rid]
                y=response(g,T).T
                h=support(y);hl.append(h)
                x0,z0=np.abs(y).max(0)
                checks.append(dict(scenario=sc,record=rid,mode=j,T_s=T,target=tg,n=len(y),
                    gap_x=abs(x0-float(row['X'])),gap_z=abs(z0-float(row['Z'])),vertices=len(h)))
                # Keep acceleration-response hull vertices, not the source motion.
                for i,(x,b)in enumerate(h):hulls.append(dict(scenario=sc,mode=j,record=rid,vertex=i,px=x,pz=b,target=tg))
            axes.extend(scale(hl,tg))
        groups[sc]=axes
        curve=[r for r in old if r['scenario']==sc]
        u=np.deg2rad([float(r['angle_deg'])for r in curve]);expected=np.array([float(r['worst_pct']) for r in curve])
        # V34 rotates the measuring axes in positive sense. Here we rotate
        # the records, hence the negative sign; checking both catches a swap.
        err=np.max(abs(gap(axes,-u)-expected));opposite=np.max(abs(gap(axes,u)-expected))
        print(sc,'negative and positive angle errors',round(err,9),round(opposite,8),flush=True)
        assert err<1.e-7 and opposite>.01,(sc,err,opposite)
        arcs=bands(axes)
        gr=np.arange(9000)*p2/9000
        y=gap(axes,gr)
        inside=np.logical_or.reduce([(gr>=l)&(gr<=r) for l,r in arcs])if len(arcs)else np.zeros(len(gr),bool)
        assert np.all((inside==(y<=20))|(abs(y-20)<1.e-8))
        length=100*np.sum(arcs[:,1]-arcs[:,0])/p2
        prior=next(r for r in prev if r['scenario']==sc)
        assert float(prior['coverage_lower_pct'])-1.e-7<=length<=float(prior['coverage_upper_pct'])+1e-7
        assert abs(float(prior['min_pct'])-min(y))<1e-7
        tag='cardinal' if y[0]<=20 else 'oblique' if len(arcs)else 'none'
        sums.append(dict(scenario=sc,group=tag,reference_axis_pct=y[0],grid_min_pct=y.min(),
           fraction_pct=length,n_arcs=len(arcs),V34_gap_pp=err,wrong_sign_gap_pp=opposite))
        for j,(l,r) in enumerate(arcs):
            spans.append(dict(scenario=sc,interval=j+1,left_deg=np.rad2deg(l),right_deg=np.rad2deg(r),
             left_error_pct=gap(axes,l)[0],right_error_pct=gap(axes,r)[0]))
        for angle,d in zip(np.arange(360)/4.,y[::25]):cuts.append(dict(scenario=sc,rotation_deg=angle,maximum_pct=d))
    print('max fixed gap',max(max(t['gap_x'],t['gap_z'])for t in checks),len(hulls))
    assert max(max(t['gap_x'],t['gap_z'])for t in checks)<1e-8
    assert [sum(row['group']==s for row in sums) for s in ('cardinal','oblique','none')]==[4,2,3]
    save('groups.csv',sums);save('intervals.csv',spans);save('curves.csv',cuts);save('axis_checks.csv',checks)
    import gzip,io
    c=io.StringIO()
    w=csv.DictWriter(c,hulls[0].keys(),lineterminator='\n');w.writeheader();w.writerows(hulls)
    (here/'hulls.csv.gz').write_bytes(gzip.compress(c.getvalue().encode('ascii'),mtime=0))
    check={p.name:H(p) for p in [book/('records_'+f+'.csv') for f in ('rotation','curves','individual')]}
    (here/'basis.json').write_text(json.dumps({'V34':check,'source_manifest':H(base/'input_manifest63.csv'),'inputs':{k:r['input_sha256'] for k,r in cfg.items()},
      'axis_compared':len(checks)*2,'archived_angles_compared':len(old),'hull_vertices':len(hulls),'dt':dt,'damping':damping},indent=1)+'\n','utf8')
if __name__=='__main__':calc()
