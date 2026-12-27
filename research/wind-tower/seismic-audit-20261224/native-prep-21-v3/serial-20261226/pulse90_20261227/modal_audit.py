"""Check reported state-space poles, frequencies and projected spatial shape correlations."""
from transfer import *
from wave90 import tab
import pandas as pd
def read_msg(path,n,steps):
 s=path.read_text(errors='replace')
 blocks=s.split('State Space Operator Eigenvalues')[1:]
 assert len(blocks)==steps
 sets=[]
 for b in blocks:
    rows=np.array([list(map(float,l.split())) for l in b.splitlines()[2:2+2*n]])
    assert rows.shape==(2*n,4)
    assert np.max(abs(np.hypot(rows[:,1],rows[:,2])/rows[:,3]-1))<1e-5
    d=rows[rows[:,2]>0]
    d=d[np.argsort(d[:,3])]
    assert len(d)==n and min(d[:,1])>0
    sets.append(d[:,1:])
 assert all(np.allclose(z,sets[0],rtol=1.e-6,atol=1.e-8) for z in sets)
 return sets[0]
def audit():
 refdir=P('../advisory_audit_20261227')
 pathset=[(old,30,2),(P('../operating_20261226'),30,3),(P('.'),90,2),(live,90,3)]
 modes=[read_msg(p/'run.msg',n,num) for p,n,num in pathset]
 p,q,u,v=modes
 for a,b in [(p,q),(u,v)]:
    assert np.allclose(a,b,rtol=1.e-5,atol=1.e-8)
 data=pd.read_csv(refdir/'mode30.csv')
 h=Model()
 s=np.load(refdir/'modes_raw.npz')
 assert np.array_equal(s['labels'][:-1],h.nodes) and s['labels'][-1]=='SET_RNA_RP'
 a=s['ring_disp'].reshape(30,-1).astype('f8')
 b=np.concatenate([h.ud[:30],h.b['RNA'][:30,None,:]],axis=1).reshape(30,-1)
 mac=np.sum(a*b,axis=1)**2/np.sum(a*a,axis=1)/np.sum(b*b,axis=1)
 assert min(mac)>.999 and np.allclose(s['freq'],h.b['Hz'][:30])
 df=pd.DataFrame(dict(ordinal=range(1,31),undamped_Hz=data.Hz,MSG_Hz=p[:,2]/(2*np.pi),MSG_zeta_pct=p[:,0]/p[:,2]*100,ERA_Hz=data.ERA_Hz,ERA_zeta_pct=data.zeta_pct,
       observed_shape_MAC_30_90=mac,operator90_Hz_sorted=u[:30,2]/(2*np.pi),operator90_zeta_pct_sorted=u[:30,0]/u[:30,2]*100))
 tab('modal_audit',df)
 v=df.iloc[:4]
 hz=np.max(abs(v.MSG_Hz-v.ERA_Hz));pp=np.max(abs(v.MSG_zeta_pct-v.ERA_zeta_pct))
 # Assignment is by frequency order among the first 4, not identity beyond that.
 assert hz<1.e-5 and pp<.0001
 out=dict(source_MSG_sha256={str(x/'run.msg'):sha(x/'run.msg') for x,_,_ in pathset},
    input_30_vs_90_observed_shape_MAC_min=min(mac),first4_max_ERA_MSG_diff_Hz=hz,first4_max_ERA_MSG_damping_diff_pp=pp,
    limit='Empirical state space poles sorted by magnitude. Only the first four low-frequency pairs are interpreted. MAC is same-model fixed ring-RP projections without mass weights.')
 P('operator_evidence.json').write_text(json.dumps(out,indent=2)+'\n')
 print(v[['ordinal','MSG_zeta_pct','ERA_zeta_pct']].to_string(index=False),hz,pp,min(mac))
def summary():
 a=pd.read_csv('orders72.csv');f=a[a.order==90].set_index('record')
 s=pd.read_csv('peak72.csv');s=s[s.case_id.str.startswith('NEW21_I8')]
 z=pd.read_csv('order_cross.csv');d=pd.read_csv('bands_at_peak.csv')
 checks=d.groupby(['metric','record']).signed_pct.sum()
 assert abs(checks-100).max()<1e-6
 r=[]
 for k,o in a.groupby('order'):
    u=o.set_index('record');gap=abs(u.peak/f.peak-1)*100
    r.append(dict(k=k,Hz=u.fmax_Hz.iloc[0],abs_change_median_pct=gap.median(),abs_change_max_pct=gap.max(),largest_record=gap.idxmax(),
      y_changed_vs90=sum((u.y_m-f.loc[u.index,'y_m']).abs()>.01),miss_coarse_pct_median=u.coarse_loss_pct.median()))
 tab('order_summary',r)
 out={}
 for k,q in s.groupby('metric'):
    b1=d[(d.metric==k)&(d.mode_band=='1-2')]
    out[k]=dict(n=len(q),peaks_by_height=q.y_m.round(3).value_counts().to_dict(),miss_pct_quantile=q.miss_pct.quantile([0,.25,.5,.75,1]).tolist(),
      height_changed=int(((q.y_m-q.coarse_y_m).abs()>.01).sum()),median_first2_signed_pct=b1.signed_pct.median(),all_over_top_median=q.all_over_top.median())
 out['ties_1pct']=list(f[f.near_1pct>1].index)
 out['partial30_vs_independent30_max_abs_pct']=z.relative_error.abs().groupby(z.metric).max().mul(100).to_dict()
 P('grid_evidence.json').write_text(json.dumps(out,indent=2)+'\n')
 print(out)
if __name__=='__main__':audit();summary()
