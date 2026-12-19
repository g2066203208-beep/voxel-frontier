"""Reduce the three independent IR120 ODB exports at fully aligned times."""
import csv,json,os,sys,hashlib
from pathlib import Path
import numpy as np
out=Path('data')
repo=Path(sys.argv[1]) if len(sys.argv)>1 else Path('../../repo')
native=repo/'research/wind-tower/manuscript-history/2026-12-18-native-i9/data'
def load(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f))
def save(p,data):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
def relative(a,b):return np.max(np.linalg.norm(a-b,axis=1))/np.max(np.linalg.norm(b,axis=1))
def peak(a):return float(np.linalg.norm(a,axis=1).max())
def extract(tag):
    a=np.loadtxt(out/(tag+'_matched.csv.gz'),delimiter=',',skiprows=1)
    assert a.shape==(16000,15)
    first=0 if tag=='E' else 30
    assert np.allclose(a[:,0],first+np.arange(16000)*.005,atol=1e-7,rtol=0.)
    p=load(out/(tag+'_profiles.csv'));q=load(out/(tag+'_cuts.csv'))
    assert len(p)==35*80 and len(q)==31*80
    check={'tag':tag}
    if tag!='E':
        archived=np.loadtxt(native/(tag+'.csv.gz'),delimiter=',',skiprows=1)[6000:22000]
        assert np.allclose(archived,a[:,:13],atol=.0002,rtol=1e-6)
        frames=load(native/(tag+'.csv'))[30:110]
    else:
        d=Path('research/wind-tower/manuscript-history/2026-12-17-inner-ring-study/EQ04_native/120_response.csv')
        f=Path('blobs')/d
        frames=load(f if f.is_file() else repo/d)[1:81]
    for f,j in zip(frames,range(80)):
        u=p[35*j+34];s=p[35*j+31];cc=p[35*j+30]
        assert float(u['time_s'])==float(f['time_s' if tag=='E' else 't'])==first+j
        if tag!='E':assert abs(float(f['U13'])-float(u['U13_m']))<1e-6
        assert abs(float(f['steel_MPa' if tag=='E' else 'steel'])-float(s['mises_total_max_MPa']))<.0001
        assert abs(float(f['concrete_P1_MPa' if tag=='E' else 'P1'])-float(cc['S1_total_max_MPa']))<.0001
    rows=[]
    for k in range(35):
        jj=p[k::35];xx=q[k::31] if k<31 else []
        u=max(jj,key=lambda r:float(r['U13_m']));s=max(jj,key=lambda r:float(r['dS22_abs_MPa']))
        xx=max(xx,key=lambda r:float(r['dM_MNm'])) if xx else {}
        total='S1_total_max_MPa' if k<31 else 'mises_total_max_MPa'
        tt=max(jj,key=lambda r:float(r[total]))
        rows.append(dict(tag=tag,segment=u['segment'],top_m=u['top_m'],U13_m=u['U13_m'],U_phase_s=u['phase_s'],dS22_abs_MPa=s['dS22_abs_MPa'],dS22_phase_s=s['phase_s'],dS22_el=s['el'],dS22_ip=s['ip'],diag_total_type=total,diag_total_MPa=tt[total],diag_total_phase_s=tt['phase_s'],cut_m=xx.get('cut_m',''),dM_MNm=xx.get('dM_MNm',''),dM_phase_s=xx.get('phase_s','')))
    near=np.asarray([[float(r[k]) for k in ('dM1_MNm','dM3_MNm')] for r in q[::31]])
    ref=a[::200,11:13]*1e-6;concrete=a[::200,13:15]*1e-6
    check.update(near_m=q[0]['cut_m'],near_MNm=peak(near),base_all_MNm=peak(ref),base_C_MNm=peak(concrete),peak_gap_all_pct=100*(peak(near)/peak(ref)-1),peak_gap_C_pct=100*(peak(near)/peak(concrete)-1),max_vector_gap_all_over_peak_pct=100*relative(-near,ref),max_vector_gap_C_over_peak_pct=100*relative(-near,concrete))
    tt={'tag':tag,'t_first_s':a[0,0],'t_last_s':a[-1,0]}
    for name,col,fac in [('U_m',1,1),('Aabs_ms2',7,1),('RF_MN',9,1e-6),('M_MNm',11,1e-6)]:
        mag=np.linalg.norm(a[:,col:col+2],axis=1);ind=np.argmax(mag)
        tt[name]=mag[ind]*fac;tt[name+'_t_s']=a[ind,0]
    print(tag,tt,check)
    return a,rows,check,tt
if __name__=='__main__':
    cases={tag:extract(tag) for tag in 'WEC'}
    save(out/'native_aligned_peaks.csv',[r[3] for r in cases.values()])
    save(out/'section_balance.csv',[r[2] for r in cases.values()])
    save(out/'profile_peaks.csv',[row for r in cases.values() for row in r[1]])
    w,e,c=(cases[tag][0] for tag in 'WEC')
    assert np.max(abs(c[:,5:7]-e[:,5:7]))<1e-9
    errors={}
    paired=[]
    for name,col in [('U_m',1),('Aabs_ms2',7),('RF_N',9),('M_Nm',11)]:
        x,y,z=(a[:,col:col+2] for a in (w,e,c))
        errors[name]=relative(x+y,z)
        j=np.argmax(np.linalg.norm(z,axis=1))
        paired.append(dict(metric=name,wind_peak=peak(x),quake_peak=peak(y),comb_peak=peak(z),change_from_wind_percent=(peak(z)/peak(x)-1)*100,phase_s=e[j,0],wind_at_comb_peak=np.linalg.norm(x[j]),quake_at_comb_peak=np.linalg.norm(y[j]),cosine=np.dot(x[j],y[j])/np.linalg.norm(x[j])/np.linalg.norm(y[j]),linear_error_max_over_comb_peak=errors[name]))
    save(out/'peak_decomposition.csv',paired)
    print(errors)
    print('Increment and co-direction at peak',paired)
    for tag in 'WEC':
        p=cases[tag][1]
        for j in [0,16,30,31,34]:print(tag,j,p[j]['U13_m'],p[j]['dS22_abs_MPa'],p[j]['dM_MNm'],p[j]['diag_total_MPa'])
        print('Concrete maximum dS22',max(p[:31],key=lambda r:float(r['dS22_abs_MPa'])))
        print('Steel maximum dS22',max(p[31:],key=lambda r:float(r['dS22_abs_MPa'])))
