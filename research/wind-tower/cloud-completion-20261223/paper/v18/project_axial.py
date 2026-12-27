"""Area-weighted projection of the axial solid stress on an affine field.
Use native section geometry and archived integration-point tensors. All lengths are m.
"""
from pathlib import Path as P
import numpy as np,pandas as pd,hashlib,json
assert __debug__
op=P('../operating_20261226')
geo=P('../NEW21_I8R_R05_A100/geometry')
fp=[op/'whole_frames.npz',geo/'geometry.npz',geo/'geometry.json',op/'native_frames.csv']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(fp[0])=='dbe0863497d19e8d2c703baf09321c555a7da4a4bc948ed094372af1dc20fc3b'
q=json.loads(fp[2].read_text(encoding='utf-8'));assert q['model']=='A100' and len(q['cuts'])==143
g=dict(np.load(fp[1]));x=dict(np.load(fp[0]))
steps=[('E','E_D05',120),('W','W_114',0),('WE','WE_114_D05',0)]
ref={}
for tag,folder,sub in steps:
    f=op/folder/'section_resultants.csv'
    fp.append(f);ref[tag]=pd.read_csv(f).set_index(['frame','cut'],verify_integrity=True)
traces=[];summary=[];spin=[];resmax=0.;imbal=0.;checks=0
def weights(c):
    k=c['key']+'_';p=c['part']+'_'
    w=g[k+'area'];r=g[k+'r']
    assert np.all(w>0) and np.max(abs(r[:,1]))<1e-9 and abs(w.sum()-c['solid_area_m2'])<1.e-8
    b=np.column_stack((np.ones(len(w)),r[:,0],r[:,2]))
    l=x[p+'elements'];ip=x['PT_36X15P2_elements']
    ix=np.searchsorted(l,g[k+'element_ids']);pj=np.searchsorted(ip,g[k+'pt_ids'])
    assert np.array_equal(l[ix],g[k+'element_ids']) and np.array_equal(ip[pj],g[k+'pt_ids'])
    return (w,r,b,ix,pj,g[k+'pt_dir_area'][:,1],g[k+'pt_r'],l[ix])
def pull(S,w,r):
    sn=S*w
    return np.array([np.sum(sn),np.sum(-r[:,2]*sn),np.sum(r[:,0]*sn)])
def fit(A,B,y):
    global resmax
    H=A[:,None]*B
    par=np.linalg.solve(B.T@H,H.T@y)
    fit=B@par
    resid=y-fit
    orth=np.abs(H.T@resid)
    resmax=max(resmax,float(max(orth)))
    assert max(orth)<1.e-8
    av=A@y/A.sum()
    rms=lambda z:float(np.sqrt(A@(z*z)/A.sum()))
    s=rms(y-av);sf=rms(fit-av);sr=rms(resid)
    assert abs((sf*sf+sr*sr)-s*s)<1.e-7
    return {'avg_MPa':av,'bx_MPa_m':par[1],'bz_MPa_m':par[2],'spread_MPa':s,'linear_RMS_MPa':sf,'residual_RMS_MPa':sr,
        'resid_pct':100*(sr/s)**2 if s>1e-8 else None,'positive_angle_deg':np.degrees(np.arctan2(par[2],par[1]))%360 if sf>1.e-6 else None,
        'peak_axial_MPa':max(y),'min_axial_MPa':min(y)},fit
def arr(p,label,ix):
    return x[p+'_'+label+'_S_Pa'][ix].astype(float).mean(axis=1)[:,1 if p!='PT_36X15P2'else 0]/1.e6
def mag(z):return np.hypot(z[1],z[2])
data=[]
for c in q['cuts']:
    k=c['key'];p=c['part'];h=c['height_m']
    w,r,b,ix,pj,pw,pr,labels=weights(c)
    part='PT_36X15P2'
    ini=arr(p,'G',ix);ip=arr(part,'G',pj)
    ga=pull(ini,w,r);gp=pull(ip,pw,pr)
    for tag,step,off in steps:
        for i in (237,240,242,374):
            xf=i-off;label=tag+'_'+str(i)
            dy=arr(p,label,ix);pt=arr(part,label,pj)
            v=pull(dy,w,r);u=pull(pt,pw,pr);m=u+v
            t=ref[tag].loc[(xf,k)]
            assert abs(t.t_s+i*0.-xf*.25)<1.e-6 and t.part==p
            sub=['Fy_N','Mx_Nm','Mz_Nm']
            for mode,num in [('delta',m),('sum',m+ga+gp),('solid',v+ga),('PT',u+gp)]:
                expected=t[[mode+'_'+n for n in sub]].to_numpy(dtype=float)/1e6
                imbal=max(imbal,float(max(abs(expected-num))))
                assert max(abs(expected-num))<2.e-6,(tag,i,k,mode,expected,num)
                checks+=3
            dmg=mag(m)
            frac=100*m[1:]@u[1:]/(dmg*dmg) if dmg>1.e-5 else None
            for state,y in [('G',ini),('increment',dy),('total',dy+ini)]:
                if state=='G' and (tag!='E' or i!=237):continue
                info,fitval=fit(w,b,y)
                row=dict(cut=k,part=p,height_m=h,area_m2=w.sum(),n=len(w),state=state,load=tag if state!='G' else 'G',global_s=i*.25 if state!='G' else None,**info)
                if state=='increment':
                    row.update(dN_MN=m[0],dMx_MNm=m[1],dMz_MNm=m[2],dM_MNm=dmg,dM_solid_MNm=mag(v),dM_PT_MNm=mag(u),projected_PT_share_pct=frac)
                data.append(row)
                if k in ('CUT123','CUT125','CUT127') and i in (237,374) and tag=='WE' and state=='increment':
                    theta=np.degrees(np.arctan2(r[:,2],r[:,0]))%360
                    rn=np.hypot(r[:,0],r[:,2])
                    for j in range(len(ix)):
                        traces.append(dict(cut=k,t=i*.25,element=labels[j],area=w[j],angle=theta[j],radius=rn[j],G=ini[j],ds=dy[j],fit=fitval[j],deviation=dy[j]-fitval[j]))
df=pd.DataFrame(data)
assert len(df)==143*(3*4*2+1) and checks==143*3*4*12
ds=df[df.state=='increment']
sub=ds.loc[ds.cut.isin(['CUT122','CUT123','CUT124','CUT125','CUT126','CUT127','CUT128'])]
for k,v in [('joint_cuts',sub),('axial_profile',ds[(ds.load=='WE') & ds.global_s.isin([59.25,93.5])]),('joint_states',df[df.cut.isin(['CUT123','CUT125','CUT127'])]),('joint_points',pd.DataFrame(traces))]:
    v.to_csv(k+'.csv',index=False,lineterminator='\n',float_format='%.11g')
qc=dict(source_sha256={str(f).replace('../',''):sha(f)for f in fp},reference_cut_count=143,component_checks=checks,states=len(df),max_ref_diff_MN_or_MNm=imbal,max_orthogonality_MN_or_MNm=resmax)
P('projection_qa.json').write_text(json.dumps(qc,indent=2)+'\n')
print(checks,resmax,imbal)
print(sub[(sub.load=='WE') & sub.global_s.isin([59.25,93.50])][['cut','global_s','dM_MNm','projected_PT_share_pct','positive_angle_deg','spread_MPa','linear_RMS_MPa','residual_RMS_MPa','resid_pct']].round(3).to_string(index=False))
