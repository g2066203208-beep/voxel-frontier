"""Compare like phases, retaining signs until after summation."""
import csv,json,sys
from pathlib import Path as P
import numpy as np
sys.path.insert(0,str(P(__file__).resolve().parent))
from section import OUT,table
def read(label):
    rows={}
    with (OUT/(label+'_frames.csv')).open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            rows.setdefault(r.pop('case'),[]).append({k:float(s) for k,s in r.items()})
    return {c:{k:np.asarray([r[k] for r in rs]) for k in rs[0]} for c,rs in rows.items()}
def pair(group):
    base=read(group);rev=read(group+'120')
    assert list(base)==list(rev)
    series=[];controls=[];phases=[]
    for case,x in base.items():
        y=rev[case]
        assert np.array_equal(x['t_s'],y['t_s']) and np.array_equal(x['phase_s'],y['phase_s'])
        def percent(a,b):return round(float(100*(b/a-1)),7) if abs(a)>1e-7 else None
        for name,a,b in [('reference_peak',x,y),('IR120_peak',y,x)]:
            i=np.argmax(a['plate_MPa'])
            out=dict(case=case,select=name,phase_s=x['phase_s'][i],time_s=x['t_s'][i])
            for k in ['sCT_M_MNm','sS_M_MNm','sCT_Q_MN','sS_Q_MN','plate_MPa']:
                out[k+'_100']=x[k][i];out[k+'_120']=y[k][i]
                out[k+'_pct']=percent(x[k][i],y[k][i])
            controls.append(out)
        for tag,r in [('100',x),('120',y)]:
            # Cross-section difference denotes a comparison, not a free-body residual.
            C=np.stack([r['sC_Mx_MNm'],r['sC_Mz_MNm']],axis=1)
            T=np.stack([r['sT_Mx_MNm'],r['sT_Mz_MNm']],axis=1)
            CT=np.stack([r['sCT_Mx_MNm'],r['sCT_Mz_MNm']],axis=1)
            S=np.stack([r['sS_Mx_MNm'],r['sS_Mz_MNm']],axis=1)
            length=lambda a:np.hypot(a[:,0],a[:,1])
            assert max(length(C+T-CT))<1e-6
            j=int(np.argmax(r['plate_MPa']))
            i=int(np.argmax(length(CT)))
            h=int(np.argmax(length(S)))
            p=float((T[j]@CT[j])/length(CT)[j]) # signed vector projection only
            series.append(dict(case=case,thickness_mm=tag,plate_max_MPa=r['plate_MPa'][j],plate_t_s=r['t_s'][j],
                CT_M_at_plate_MNm=r['sCT_M_MNm'][j],S_M_at_plate_MNm=r['sS_M_MNm'][j],
                C_M_at_plate_MNm=r['sC_M_MNm'][j],T_M_at_plate_MNm=r['sT_M_MNm'][j],
                T_projection_on_CT_MNm=round(p,8),
                CT_M_max_MNm=r['sCT_M_MNm'][i],CT_M_t_s=r['t_s'][i],
                S_M_max_MNm=r['sS_M_MNm'][h],S_M_t_s=r['t_s'][h],
                CT_Q_max_MN=max(r['sCT_Q_MN']),S_Q_max_MN=max(r['sS_Q_MN']),
                max_M_vector_diff_MNm=round(max(length(CT-S)),7)))
    # Use actual control phases of both plate stress and section bending.
    for label,allcases in [(group,base),(group+'120',rev)]:
        eq=allcases.get('E07')
        if eq is None:eq=read('A120' if label.endswith('120') else 'A')['E07']
        chosen=set()
        for c,r in allcases.items():
            if c.startswith('C'):
                for k in ['plate_MPa','sCT_M_MNm']:chosen.add(int(np.argmax(r[k])))
        for j in sorted(chosen):
            for c,r in allcases.items():
                if not c.startswith('C'):continue
                wind=allcases['W'+c[1:]]
                assert r['phase_s'][j]==wind['phase_s'][j]==eq['phase_s'][j]
                vec=lambda case,k: np.array([case[k+'_M'+p+'_MNm'][j] for p in 'xz'])
                w=vec(wind,'dCT');e=vec(eq,'dCT');s=vec(r,'sCT');g=vec(wind,'sCT')-w
                err=np.linalg.norm(s-(g+w+e))
                assert err<.0001
                phases.append(dict(model=label,case=c,t_s=r['t_s'][j],phase_s=r['phase_s'][j],
                    initial_Mx=g[0],initial_Mz=g[1],wind_dMx=w[0],wind_dMz=w[1],quake_dMx=e[0],quake_dMz=e[1],
                    wind_dM=np.linalg.norm(w),quake_dM=np.linalg.norm(e),cos_w_e=w@e/(np.linalg.norm(w)*np.linalg.norm(e)),
                    combined_Mx=s[0],combined_Mz=s[1],combined_M=np.linalg.norm(s),check_error=err,
                    combined_Q_MN=r['sCT_Q_MN'][j],plate_MPa=r['plate_MPa'][j]))
    table(OUT/(group+'_vector.csv'),phases)
    table(OUT/(group+'_transfer.csv'),series);table(OUT/(group+'_same_time.csv'),controls)
if __name__=='__main__':
    for group in sys.argv[1:]:
        assert group in ('A','B')
        pair(group)
