"""Modal truncation in one fixed 90-mode eigenspace; diagnostic only. No re-solve."""
from transfer import *
from wave90 import tab
from validate_basis import grid
import pandas as pd
ends=[2,10,20,30,45,60,75,90]
basis=[0]+ends
def main():
 h=Model();checks=loadjs('validation90.json')
 assert all(sha(k)==v for k,v in checks['sources'].items())
 full=pd.read_csv('peak72.csv')
 v0=pd.read_csv('../stage1_synthesis_20261226/eq_native7.csv')
 orig=pd.read_csv(old/'levels_peaks.csv').set_index('case_id')
 out=[];syn=[];cross=[]
 for r in [u for u in ref if u['scenario'].startswith('I8')]:
    rid=r['record_id'];cid=r['case_id'];g=pair(r);n=len(g);m=h.response(g)
    prior=full[full.case_id==cid].set_index('metric')
    for what,z in zip(('U','Aabs'),[0,1]):
       q=m[z];field=prior.loc[what];idx=h.nodes.index(field.ring);t=int(round(field.t_s/DT));key='A_abs_mps2' if z else 'U_m'
       loc=h.maps[2*idx:2*idx+2]
       post=(g[t] if z else np.zeros(2))+loc@q[:,t]
       vm=np.linalg.norm(post);direction=post/vm
       assert abs(vm-field.all72_90)<1.e-8
       terms=[(g[t] if z else np.zeros(2))]+[loc[:,a:b]@q[a:b,t] for a,b in zip(basis,ends)]
       assert abs(np.sum(terms,axis=0)-post).max()<1.e-10
       for name,w in zip(['ground']+[str(a+1)+'-'+str(b) for a,b in zip(basis,ends)],terms):
          syn.append(dict(record=rid,metric=what,mode_band=name,time_s=field.t_s,site=field.ring,y_m=field.y_m,peak=vm,X=w[0],Z=w[1],proj=w@direction,signed_pct=100*w@direction/vm))
    q=m[1];co=grid(n,50)
    # Maintain one running sum in signed coordinates. The ground term enters once.
    y=np.broadcast_to(g.T,(72,2,n)).copy()
    prior30=None
    for start,end in zip(basis,ends):
        y+=(h.maps[:,start:end]@q[start:end]).reshape(y.shape)
        y2=y[:,0]**2+y[:,1]**2
        k,t=np.unravel_index(y2.argmax(),y2.shape)
        amax=np.sqrt(y2[k,t])
        yp=y2[:,co]
        kc,tc=np.unravel_index(yp.argmax(),yp.shape);tc=co[tc]
        ac=np.sqrt(y2[kc,tc])
        peak_at_level=pd.Series(np.sqrt(y2.max(axis=1)),index=h.z.round(3)).groupby(level=0).max().sort_values(ascending=False)
        close=peak_at_level[peak_at_level>=.99*amax]
        assert abs(amax-peak_at_level.iloc[0])<1.e-8
        q_rna=h.rna[:,:end]@q[:end]+g.T;rna=np.hypot(*q_rna).max()
        out.append(dict(record=rid,order=end,fmax_Hz=h.b['Hz'][end-1],peak=amax,peak_ref90_pct=(amax/field.all72_90-1)*100,
            ring=h.nodes[k],y_m=round(h.z[k],3),t_s=t*DT,runner_up_y=peak_at_level.index[1],runner_up_gap_pct=100*(1-peak_at_level.iloc[1]/amax),near_1pct=len(close),
            top=np.sqrt(y2[-1].max()),RNA=rna,peak_over_top=amax/np.sqrt(y2[-1].max()),coarse_peak=ac,
            coarse_loss_pct=100*(1-ac/amax),coarse_ring=h.nodes[kc],coarse_y_m=round(h.z[kc],3),coarse_t_s=tc*DT))
        if end==90:assert abs(amax-field.all72_90)<1.e-8 and abs(ac-field.coarse72_90)<1.e-8
        if end==30:
           def chk(kind,x,v):
              err=x/v-1
              cross.append(dict(record=rid,metric=kind,predicted=x,existing=v,relative_error=err))
           chk('RNA_5ms_30kernels',rna,orig.loc[cid,'A_abs_mps2'])
           if rid[0]=='R':
              obs=v0[v0.record==rid].set_index('metric')
              chk('rings_250ms_native',ac,obs.loc['all72_A_abs_mps2','value'])
              chk('top158_250ms_native',np.sqrt(yp[-1].max()),obs.loc['top158_A_abs_mps2','value'])
              chk('RNA_5ms_native',rna,obs.loc['RNA_A_abs_mps2','value'])
    print(rid,round(amax,3),flush=True)
 assert len(out)==168 and len(syn)==378 and len(cross)==42
 tab('orders72',out);tab('bands_at_peak',syn);tab('order_cross',cross)
 q=pd.DataFrame(cross)
 print(q.groupby('metric').relative_error.agg(['min','max']).to_string())
if __name__=='__main__':main()
