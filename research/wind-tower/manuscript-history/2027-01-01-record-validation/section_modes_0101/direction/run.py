"""Rotate the *pair* of ground accelerations at fixed wind. No Abaqus submission.
From the record-validation folder: python section_modes_0101/direction/run.py A90 B90 S90 T90
Use WT_RECORDS to point to the original manifest63 package if stored elsewhere.
"""
from pathlib import Path as P
import csv,json,math,sys,time,os,hashlib
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import numpy as np
import circle
import analyse as src
from analyse import rows,H
rules=('frequency','mass','section')
models=('A90','B90','S90','T90')
def save(file,v):
    with (here/file).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(v[0]),lineterminator='\n')
        w.writeheader();w.writerows(v)
def sets(model,k=39):
    # Follow the published order, never split a cluster.
    masks=np.ones((4,90))
    masks[1:,30:]=0
    order=rows(here.parent/(model+'_ranking.csv'))
    for i,name in enumerate(rules,1):
        for r in order:
            if r['rule']==name and int(r['count'])<=k:
                for j in r['modes'].split():masks[i,int(j)-1]=1
    assert list(masks.sum(1))==[90,k,k,k]
    return masks
def setup(model,check=True,k=39):
    hdr=json.loads((here.parent/(model+'_input.json')).read_text('utf8'))
    if check:
        for key,digest in hdr['sources'].items():assert H(key)==digest,key
    cfg={r['scenario'][1]+r['record_id']:r for r in rows(src.base/'input_manifest63.csv')}
    assert {key:r['input_sha256'] for key,r in cfg.items()}==hdr['records']
    assert len(cfg)==63
    phi=np.load(model+'_operators.npz')['M'][:,146,1:]
    masks=sets(model,k)
    coeff=(masks[:,None,:]*phi.T).reshape(8,90)
    def proj(q):return (coeff@q).reshape(4,2,-1)
    h=[np.load(model+'_extract/'+ax+'_GU.npy',mmap_mode='r') for ax in ('PX','PZ')]
    wind={}
    for w in ('W11','W25','W50'):
        tag='AW90' if model=='A90' else model
        Q=np.load(tag+'_extract/'+w+'_GU.npy').astype(float)
        if model=='A90':Q=np.load('AW_to_A.npy')@Q
        wind[w]=proj(Q)
        del Q
    return cfg,h,proj,wind
def loops(model,chosen=None,check=True,k=39):
    cfg,h,proj,wind=setup(model,check,k)
    for rec in sorted(q[1:] for q in cfg if q.startswith('8')):
        if chosen and not any(v.endswith(rec) for v in chosen):continue
        ref=cfg['8'+rec];G=src.loadrec(ref)
        A=proj(src.seismic(h,G))
        B=proj(src.seismic(h,np.stack((-G[1],G[0]))))
        n=G.shape[1]
        for deg in '678':
            j=deg+rec;r=cfg[j];ratio=float(r['target_instrument_PGA_mps2'])/float(ref['target_instrument_PGA_mps2'])
            assert np.max(abs(src.loadrec(r)-ratio*G))<1.e-8
            a=ratio*A;b=ratio*B
            for w in wind:
                for shift in (30,300):
                    key=w+'_'+str(shift)+'_'+j
                    if chosen and key not in chosen:continue
                    i=shift*200
                    yield key,wind[w][:,:,i:i+n].copy(),a,b
def run(model,test=False):
    begin=time.perf_counter()
    old={r['key']:r for r in rows(here.parent/(model+'_windows.csv')) if r['kind']=='WE'}
    assert len(old)==378
    old39=np.load(here.parent/(model+'_sweep.npz'))
    assert list(old39['rules'])==list(rules)
    bykey=dict(zip(old39['keys'],old39['stats'][:,:,9,:]))
    sample={'W11_30_6D01','W25_300_7R02','W50_30_8D05','W50_300_8D07'} if test else None
    out=[];chk=0.;pkerr=0.
    for idx,(key,w,a,b) in enumerate(loops(model,sample),1):
        t=old[key];n=int(t['n']);shift=int(t['shift_s'])
        assert a.shape==b.shape==w.shape==(4,2,n)
        low,hi,arg,x0,principal,depth,na,nc=circle.evaluate(w,a,b)
        err=float(np.max(abs(x0.T-bykey[key][:,:2])))
        chk=max(chk,err)
        assert err<1.e-7,(key,err)
        z=circle.at(w,a,b,0)
        pkerr=max(pkerr,abs(float(z[3][0])-float(t['p90'])))
        assert pkerr<2.e-6 and abs(float(t['t90'])-shift-.005*z[2][0])<1.e-7
        for j,rule in enumerate(rules):
            theta=arg[0,j];sign,E,I,P1=circle.at(w,a,b,theta)
            assert abs(abs(sign[j])-low[0,j])<1.e-8
            assert abs(circle.at(w,a,b,arg[1,j])[1][j]-low[1,j])<1.e-8
            out.append(dict(model=model,key=key,record=t['record'],event=t['event'],wind=t['wind'],shift_s=shift,degree=t['intensity'],samples=n,
               method=rule,kept=39,initial_signed_pct=x0[0,j],four_peak_pct=principal[0,j],witness_deg=np.rad2deg(theta)%360,
               peak_lo_pct=low[0,j],peak_hi_pct=hi[0,j],witness_signed_pct=sign[j],M90_MNm=P1[0],M39_MNm=P1[j+1],
               t90_s=shift+I[0]*.005,t39_s=shift+I[j+1]*.005,L2_initial_pct=x0[1,j],L2_four_pct=principal[1,j],
               L2_deg=np.rad2deg(arg[1,j])%360,L2_lo_pct=low[1,j],L2_hi_pct=hi[1,j],pass_peak=int(hi[0,j]<=1.),
               pass_trace=int(hi[1,j]<=1.),depth=depth,arcs=na,ticks_ref=nc[0],ticks_sel=nc[j+1],original_gap_pp=err))
        if test or idx%63==0:
            print(model,idx,key,round(time.perf_counter()-begin,2),np.round(low,5).tolist(),depth,na,nc,flush=True)
    if not test:
        assert len(out)==3*378
        save(model+'_bounds.csv',out)
        files=[here.parent/(model+v) for v in ('_windows.csv','_sweep.npz','_input.json','_ranking.csv')]
        files.extend([here/'run.py',here/'circle.py',here.parent/'analyse.py',here/(model+'_bounds.csv')])
        stamp=dict(model=model,ref_peak_difference_MNm=pkerr,zero_degree_max_gap_pp=chk,rows=len(out),array_version=np.__version__,
            source_sha256={f.name:H(f) for f in files},max_arc_gap_pp=max(float(r[j+'hi_pct'])-float(r[j+'lo_pct']) for r in out for j in ('peak_','L2_')))
        (here/(model+'_check.json')).write_text(json.dumps(stamp,indent=2)+'\n','utf8')
        for name in rules:
            d=[r for r in out if r['method']==name];top=max(d,key=lambda r:r['peak_lo_pct'])
            print(model,name,sum(abs(r['initial_signed_pct'])>1 for r in d),sum(r['four_peak_pct']>1 for r in d),sum(r['peak_lo_pct']>1 for r in d),
                top['key'],top['witness_deg'],top['peak_lo_pct'],max(r['L2_hi_pct'] for r in d),flush=True)
if __name__=='__main__':
    for code in sys.argv[1:]:
        if code=='test':continue
        assert code in models
        run(code,'test' in sys.argv)
