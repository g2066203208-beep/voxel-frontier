"""Independent per-record modal reconstruction. No input changes, no Abaqus job."""
from transfer import *
import pandas as pd
from validate_basis import grid
from levels_analysis import vm,principal
from collections import Counter
def tab(name,data):
 pd.DataFrame(data).to_csv(name+'.csv',index=False,lineterminator='\n',float_format='%.11g')
def tags(h):
 mon=rows(old/'monitors.csv');sel={}
 for i,(name,elem,ip) in enumerate(h.ids):
    r=mon[i];assert int(r['index'])==i and (name,elem,ip)==(r['region'],int(r['element']),int(r['ip']))
    if name=='FLANGE_SOLID' and i not in h.nu:continue
    key={'CSEG_31':'C31','SSEG_01':'S01','FLANGE_SOLID':'inner' if float(r['r_m'])<2.35 else 'outer'}[name]
    sel.setdefault(key,[]).append(i)
 assert sum(map(len,sel.values()))==103
 return mon,sel
def peaks(h,m,tri,mon,sel,previous):
 out=[]
 for zone,inds in sel.items():
    # Signed increment projected in MPa. Initial stress once, before taking scalar stresses.
    stats=[]
    for j in range(0,len(inds),6):
        part=inds[j:j+6]
        delta=h.stress(m[0],part).transpose(0,2,1)
        for r,f in tri:
            T=h.s0[part,None,:]+f*delta
            vals=zip(['C31_S1_MPa','C31_S3_MPa'],principal(T)) if zone=='C31' else [(zone+'_VM_MPa',vm(T))]
            for name,V in vals:
                op=np.argmin if name=='C31_S3_MPa' else np.argmax
                flat=np.unravel_index(op(V),V.shape);k=part[flat[0]];tm=flat[1]
                stats.append(dict(case_id=r['case_id'],record=r['record_id'],metric=name,peak=V[flat],idx=k,t90_s=tm*DT,
                  increment_at_peak=vm(delta[flat])*f,base_VM=vm(h.s0[k]),margin_s=(len(V[0])-1-tm)*DT))
    for (cid,name),d in pd.DataFrame(stats).groupby(['case_id','metric']):
        d=d.reset_index(drop=True);op=np.argmin if name=='C31_S3_MPa' else np.argmax
        p=d.iloc[op(d.peak.to_numpy())];a=previous.loc[(cid,name)];u=mon[p.idx]
        assert len(a)==len(inds) and set(a['index'])==set(inds)
        b=a.iloc[op(a.peak_MPa.to_numpy())]
        out.append(dict(case_id=cid,record=p.record,metric=name,point_count=len(inds),peak30=b.peak_MPa,peak90=p.peak,pct=100*(p.peak/b.peak_MPa-1),
                        index30=b['index'],t30_s=b.t_s,index90=p.idx,t90_s=p.t90_s,elem90=u['element'],ip90=u['ip'],
                        y_m=u['y_m'],r_m=u['r_m'],angle_deg=u['theta_deg'],margin90_s=p.margin_s,base_VM_at90=p.base_VM,dVMtensor_at90=p.increment_at_peak))
 return out
def main():
 ver=loadjs('validation90.json')
 assert ver['max_rel_Linf']<2.e-4 and all(sha(k)==s for k,s in ver['sources'].items())
 h=Model();mon,sel=tags(h)
 oldrna=pd.read_csv(old/'levels_peaks.csv').set_index('case_id')
 ps=pd.concat([pd.read_csv(old/('levels_ip_'+f+'.csv')) for f in 'FDR'])
 ps=ps.loc[ps['index'].isin(sum(sel.values(),[]))].set_index(['case_id','metric']).sort_index()
 profiles=[];results=[];stress=[];directions=[];check=[]
 for first in [w for w in ref if w['scenario'].startswith('I8')]:
    rid=first['record_id'];g=pair(first);n=len(g)
    f=grid(n,50);ti=np.arange(n)
    tri=[]
    for r in ref:
        if r['record_id']!=rid:continue
        x=pair(r);factor=float(r['scale'])/float(first['scale']);assert abs(x-g*factor).max()<2.e-10
        assert r['source_record']==first['source_record']
        tri.append((r,factor))
    assert len(tri)==3
    m=h.response(g);rna=h.rna_signal(g,m)
    signal={}
    for j,u,y in h.rings(g,m):
        for k,s in enumerate(h.nodes[j:j+6]):
            d=dict(record=rid,ring=s,y_m=h.z[j+k])
            for key,w in [('U',u[k]),('Aabs',y[k])]:
                v=np.hypot(*w);p=v.argmax();q=f[v[f].argmax()]
                d.update({key+'_peak':v[p],key+'_s':p*DT,key+'_coarse':v[q],key+'_coarse_s':q*DT,
                key+'_loss_pct':100*(1-v[q]/v[p]) if v[p]>0 else 0,key+'_X':w[0,p],key+'_Z':w[1,p]})
            profiles.append(d)
    pr=pd.DataFrame(profiles[-72:])
    assert pr.ring.nunique()==72
    for key,signals,oldkey in [('U',rna[:2],'U_m'),('Aabs',rna[2:],'A_abs_mps2')]:
        vv=np.hypot(*signals);i=np.argmax(vv)
        for kind in ['_peak','_coarse']:
            goal=pr.iloc[pr[key+kind].argmax()]
            if kind=='_peak':fine=goal
            else:coarse=goal
        top=pr.iloc[71];p=fine[key+'_peak'];low=coarse[key+'_coarse']
        assert p>=low and abs(top.y_m-158)<1.e-4
        for r,factor in tri:
            cid=r['case_id'];a=oldrna.loc[cid,oldkey]
            results.append(dict(case_id=cid,record=rid,metric=key,unit='m' if key=='U' else 'm/s2',ratio_to_I8=factor,
              RNA30=a,RNA90=vv[i]*factor,change_RNA_pct=100*(vv[i]*factor/a-1),RNA90_s=i*DT,
              all72_90=p*factor,ring=fine.ring,y_m=fine.y_m,t_s=fine[key+'_s'],coarse72_90=low*factor,
              coarse_ring=coarse.ring,coarse_y_m=coarse.y_m,coarse_t_s=coarse[key+'_coarse_s'],miss_pct=100*(1-low/p),
              top158_90=top[key+'_peak']*factor,t_top_s=top[key+'_s'],all_over_top=p/top[key+'_peak'],
              end_margin_s=(n-1)*DT-fine[key+'_s']))
    stress+=peaks(h,m,tri,mon,sel,ps)
    print(rid,round(p,5),fine.ring,round(100*(1-low/p),2),flush=True)
 assert len(profiles)==21*72 and len(results)==2*63 and len(stress)==63*5
 tab('peak72',results);tab('stress103',stress);tab('profile_I8',profiles)
 tab('sites103',[dict(**mon[i],zone=z) for z,idx in sel.items() for i in idx])
 print('finished',len(profiles),len(results),len(stress),{k:len(v) for k,v in sel.items()})
if __name__=='__main__':main()
