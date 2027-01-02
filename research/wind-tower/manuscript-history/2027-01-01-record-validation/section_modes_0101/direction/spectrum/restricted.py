"""Response differences on the *same* rotations accepted by the group spectrum screen.
Run from the record-validation root after spectrum.py. Uses the original modal histories.
"""
from pathlib import Path as P
import os,sys,math,csv,json,time
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import numpy as np
import run as native
import circle
from analyse import rows,H
TOL=.00004
def save(name,t):
    with (here/name).open('w',encoding='utf8',newline='')as fp:
        w=csv.DictWriter(fp,list(t[0]),lineterminator='\n')
        w.writeheader();w.writerows(t)
def interval_map():
    out={}
    for r in rows(here/'intervals.csv'):
        l=float(r['left_deg']);u=float(r['right_deg'])
        assert 0<=l<u<=90+1e-9
        for i in range(4):out.setdefault(r['scenario'],[]).append((l+90*i,u+90*i))
    return {k:np.deg2rad(sorted(v))for k,v in out.items()}
def scan(w,a,b,arcs):
    F=circle.coef(w,a,b)
    V=np.vstack((F[0].sum(0),circle.coef(w[1:]-w[0],a[1:]-a[0],b[1:]-b[0]).sum(1)))
    C=[circle.reduce_exact(c)for c in F]
    left=[];right=[]
    for l,r in arcs:
        seg=np.linspace(l,r,1+math.ceil((r-l)*16/math.pi))
        left.extend(seg[:-1]);right.extend(seg[1:])
    angles=np.array([left,right])
    low=-np.ones((2,3));arg=np.zeros_like(low);done=low.copy()
    count=0
    for depth in range(33):
        count+=angles.shape[1]
        h=np.max(angles[1]-angles[0])
        assert h>0
        basis=circle.basis(angles)
        triples=[circle.grid(z,*basis,h)for z in C]
        val,E,D=map(np.stack,zip(*triples))
        D=D[:,None,:];E=E[:,None,None]
        U=(basis@V.T).transpose(2,0,1)
        vE=(np.hypot(V[:,1],V[:,2])+4*np.hypot(V[:,3],V[:,4]))[:,None,None]*h*h/8+np.max(abs(V),axis=1)[:,None,None]*4e-13
        assert val.min()>0 and U[0].min()>0
        # The maximum width of active arcs gives a conservative remainder for each.
        A=abs(1.-np.sqrt(val[1:]/val[0]))*100.
        B=np.sqrt(np.maximum(U[1:],0)/U[0])*100.
        obs=np.stack((A,B)).reshape(2,3,-1)
        ix=np.argmax(obs,axis=-1);candidate=obs.max(-1)
        arg=np.where(candidate>low,angles.ravel()[ix],arg);low=np.maximum(low,candidate)
        over=np.sqrt((val[1:]+E[1:])/np.maximum(val[0]-D[0]-E[0],1.e-90))-1.
        under=1.-np.sqrt(np.maximum(0.,val[1:]-D[1:]-E[1:])/(val[0]+E[0]))
        tr=np.sqrt(np.maximum(U[1:]+vE[1:],0.)/np.maximum(U[0]-vE[0],1.e-90))
        upper=100.*np.stack((np.maximum(over,under),tr)).max(2)
        active=((upper>low[...,None]+TOL)|((upper>1.)&(low[...,None]<=1.))).any((0,1))
        if not np.all(active):done=np.maximum(done,upper[:,:,~active].max(2))
        if not np.any(active):break
        L,R=angles[:,active];M=(L+R)/2
        angles=np.array([np.r_[L,M],np.r_[M,R]])
    else:raise RuntimeError("unresolved intervals")
    hi=np.maximum(done,low)
    assert np.all(hi-low<TOL+1.e-11) and np.all((low>1.)==(hi>1.))
    return low,hi,arg,depth,count
def calc(model):
    begin=time.perf_counter()
    path=here.parent/(model+'_bounds.csv')
    old={(r['key'],r['method']):r for r in rows(path)}
    mapping=interval_map()
    group={r['scenario']:r['group'] for r in rows(here/'groups.csv')}
    keys={k for k,m in old if 'I'+k.split('_')[-1][:2] in mapping}
    assert len(keys)==252
    data=[]
    for i,(key,w,a,b) in enumerate(native.loops(model,keys,check=True)):
        sc='I'+key.split('_')[-1][:2];tag=group[sc]
        low,hi,arg,depth,count=scan(w,a,b,mapping[sc])
        for j,method in enumerate(native.rules):
            r=old[key,method];P4=float(r['four_peak_pct'])
            assert low[0,j]<=float(r['peak_hi_pct'])+1.e-8
            assert low[1,j]<=float(r['L2_hi_pct'])+1.e-8
            if tag=='cardinal':
                assert low[0,j]>=P4-1e-8 and low[1,j]>=float(r['L2_four_pct'])-1.e-8
            q=circle.at(w,a,b,arg[0,j]);qt=circle.at(w,a,b,arg[1,j])
            assert abs(abs(q[0][j])-low[0,j])<1.e-8 and abs(qt[1][j]-low[1,j])<1.e-8
            def when(i):return int(r['shift_s'])+.005*q[2][i]
            data.append(dict(model=model,key=key,group=tag,scenario=sc,method=method,
              samples=r['samples'],event=r['event'],record=r['record'],wind=r['wind'],shift_s=r['shift_s'],
              four_peak_pct=P4 if tag=='cardinal' else '',missed=int(P4<=1 and low[0,j]>1)if tag=='cardinal'else '',
              full_peak_lo_pct=r['peak_lo_pct'],full_trace_lo_pct=r['L2_lo_pct'],
              peak_lo_pct=low[0,j],peak_hi_pct=hi[0,j],theta_peak=np.rad2deg(arg[0,j])%360,
              signed_pct=q[0][j],M90_MNm=q[3][0],M39_MNm=q[3][1+j],t90_s=when(0),t39_s=when(1+j),
              trace_lo_pct=low[1,j],trace_hi_pct=hi[1,j],theta_trace=np.rad2deg(arg[1,j])%360,
              both_pass=int(np.all(hi[:,j]<=1.)),depth=depth,subarcs=count))
        if not (i+1)%63:print(model,i+1,round(time.perf_counter()-begin,2),'s',flush=True)
    assert len(data)==756 and len({(q['key'],q['method'])for q in data})==756
    save(model+'_valid.csv',data)
    print('completed',model,'after',round(time.perf_counter()-begin,2),'s',flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:
        assert m in native.models
        calc(m)
