"""Finite, completely crossed grids. Equal cell weights describe this design, not environmental probabilities."""
from pathlib import Path as P
import itertools,math,hashlib,json,sys,re
import pandas as pd,numpy as np
assert __debug__
s=P('../stage1_synthesis_20261226');r=P('../stage1_20261226');b=P('../stage2_identification_20261226')
files={}
def rd(p):
    files[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return pd.read_csv(p)
def write(name,records):
    f=pd.DataFrame(records)
    assert f.shape[0] and np.isfinite(f.select_dtypes(include='number').to_numpy()).all()
    f.to_csv(name+'.csv',index=False,lineterminator='\n',float_format='%.10g')
def prepare():
    w=rd(s/'wind_inputs.csv')
    w=w.loc[(w.kind=='dynamic') & (w.speed_mps==50)]
    assert len(w)==12 and w.bts_sha256.nunique()==6 and w.groupby('seed_index').bts_sha256.nunique().eq(1).all() and set(w.yaw_deg)=={-8,8}
    w=w.rename(columns={'case':'wind','seed_index':'seed','yaw_deg':'yaw'})[['wind','seed','yaw','bts_sha256']]
    w.seed=w.seed.astype(int)
    wind=rd(s/'wind_yaw.csv')
    wh=wind[wind.speed_mps==50].copy()
    assert np.max(abs((wh.plus/wh.minus-1)*100-wh.change_pct))<1e-6
    pure=pd.concat([wh.pivot(index='seed_index',columns='metric',values=op).abs().assign(yaw=yaw) for op,yaw in [('minus',-8),('plus',8)]]).reset_index().rename(columns={'seed_index':'seed'})
    g=rd(r/'angles_rna7.csv').merge(rd(r/'angles_local7.csv'),on=['eq','deg'],validate='1:1')
    g['C31S3']=g.C31S3.abs()
    H=rd(r/'angles_wind_eq.csv')
    J=pd.concat([rd(s/('combo_%d.csv'%j)) for j in [30,40,50]],ignore_index=True)
    assert (len(pure),len(g),len(H),len(J))==(12,168,2520,630)
    rep=J[J.onset_s==30].merge(H,on=['eq','wind','deg'],validate='1:1')
    assert len(rep)==210 and abs(rep.U160-rep.U).max()<=1.e-7 and abs(rep.A160-rep.A).max()<=1.e-7
    h=H.merge(w,on='wind',validate='m:1');j=J.merge(w,on='wind',validate='m:1')
    assert (len(h),len(j))==(2016,504)
    assert set(h.deg)==set(range(0,360,15)) and set(j.deg)=={0,180} and set(j.onset_s)=={30,40,50}
    assert j.groupby('eq').field_n.nunique().eq(1).all() and j.groupby('eq').plate_n.nunique().eq(1).all()
    j=j.rename(columns={'deg':'polarity','onset_s':'onset'})
    m=['U160','A160','base_dM','U158','A158','A72','C31_dM','FL_dM','S01_dM','rot_lower','rot_upper','PTmax','PTmin','PT_high_MN','PT_low_MN','inner','outer']
    return {'W50':(pure,['seed','yaw'],list(wh.metric.unique())),
            'EQ_24':(g,['eq','deg'],['U','A','C31S1','C31S3','S01','inner','outer']),
            'WE_24':(h,['eq','seed','yaw','deg'],['U','A']),
            'WE_3':(j,['eq','seed','yaw','polarity','onset'],m)}
def components(y):
    mu=y.mean();vq=((y-mu)**2).mean()
    assert vq>0 and mu>0
    idx=range(y.ndim);cs={():np.array(mu)};vs={}
    for k in range(1,y.ndim+1):
        for u in itertools.combinations(idx,k):
            v=y.mean(axis=tuple(i for i in idx if i not in u),keepdims=True)
            for a,p in cs.items():
                if set(a)<set(u):v=v-p
            cs[u]=v
            vs[u]=float((v*v).mean())
    e1=abs(y-sum(cs.values())).max()/mu
    e2=abs(sum(vs.values())-vq)/vq
    assert max(e1,e2)<1.e-9
    return vs,vq,e1,e2
def quantities(y):
    mu=y.mean();v=y.var()
    assert v>0 and mu>0
    for i in range(y.ndim):
        a=y.mean(axis=tuple(j for j in range(y.ndim) if j!=i)).var()
        t=y.var(axis=i).mean()  # includes every interaction involving this factor
        yield (100*a/v,100*t/v,100*np.sqrt(a)/mu,100*np.sqrt(t)/mu)
def analyse(groups):
    terms=[];summary=[];checks=[];cond=[];drop=[]
    for label,(f,dims,mets) in groups.items():
        df=f.sort_values(dims);shape=tuple(df[d].nunique() for d in dims)
        assert len(df)==math.prod(shape) and not df.duplicated(dims).any()
        for k in mets:
            y=df[k].to_numpy(dtype=float).reshape(shape)
            assert y.min()>0 and np.isfinite(y).all()
            vs,vq,e1,e2=components(y)
            checks.append(dict(grid=label,metric=k,n=y.size,mean=y.mean(),sd=y.std(),CV_pct=100*y.std()/y.mean(),
                     pure_interactions_pct=100*sum(v for U,v in vs.items() if len(U)>1)/vq,reconstruction_err=e1,variance_err=e2))
            for U,v in vs.items():
                terms.append(dict(grid=label,metric=k,term='*'.join(dims[i] for i in U),order=len(U),V=v,share_pct=100*v/vq,relative_RMS_pct=100*np.sqrt(v)/y.mean()))
            for i,(a,t,c,d) in enumerate(quantities(y)):
                assert abs(a-100*vs[(i,)]/vq)<1.e-8 and abs(t-100*sum(v for u,v in vs.items() if i in u)/vq)<1.e-8
                medm=y.mean(axis=tuple(j for j in range(y.ndim) if j!=i))
                summary.append(dict(grid=label,metric=k,factor=dims[i],main_share_pct=a,total_share_pct=t,
                   main_RMS_pct=c,total_RMS_pct=d,levels=shape[i],max_marginal=df[dims[i]].unique()[medm.argmax()],min_marginal=df[dims[i]].unique()[medm.argmin()]))
            for block in ['eq','seed']:
                if block not in dims:continue
                ax=dims.index(block)
                for ii,lev in enumerate(df[block].unique()):
                    v=np.delete(y,ii,axis=ax)
                    for i,(a,t,c,d) in enumerate(quantities(v)):
                        drop.append(dict(grid=label,metric=k,removed_block=block,omitted=lev,factor=dims[i],main_share_pct=a,total_share_pct=t,total_RMS_pct=d))
            if 'eq' in dims and label.startswith('WE'):
                # Keep each event's duration, scaling and observation count fixed while changing the remaining factors.
                assert dims[0]=='eq'
                for record,z in zip(df['eq'].unique(),y):
                    for name,(a,t,c,d) in zip(dims[1:],quantities(z)):
                        cond.append(dict(grid=label,metric=k,record=record,factor=name,main_share_pct=a,total_share_pct=t,main_RMS_pct=c,total_RMS_pct=d))
    write('factor_terms',terms);write('factor_main',summary);write('factor_quality',checks)
    df=pd.DataFrame(drop)
    out=df.groupby(['grid','metric','removed_block','factor'],as_index=False).agg(main_min_pct=('main_share_pct','min'),main_max_pct=('main_share_pct','max'),total_min_pct=('total_share_pct','min'),total_max_pct=('total_share_pct','max'),rms_min_pct=('total_RMS_pct','min'),rms_max_pct=('total_RMS_pct','max'))
    write('factor_delete_one',out)
    gc=pd.DataFrame(cond).groupby(['grid','metric','factor'],as_index=False)
    write('factor_within_record',gc.agg(n=('record','size'),total_share_median_pct=('total_share_pct','median'),rms_pct_min=('total_RMS_pct','min'),rms_pct_median=('total_RMS_pct','median'),rms_pct_max=('total_RMS_pct','max')))
    write('recordwise_effects',cond)
    return dict(grids={k:{'cells':len(v[0]),'metrics':len(v[2]),'axes':v[1]} for k,v in groups.items()},metrics=len(checks),decomposed_terms=len(terms),
       max_reconstruction_error=max(r['reconstruction_err'] for r in checks),max_variance_error=max(r['variance_err'] for r in checks),
       equal_weight_scope='Finite crossed grid only. No fitted site probability or significance test.',source_sha256=files)
if __name__=='__main__':
    result=analyse(prepare())
    P('factor_evidence.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print({k:v for k,v in result.items() if k not in ['source_sha256','grids']})
