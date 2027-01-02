"""Standalone recheck using the tracked CSV and compact traces only. Python + NumPy.
Run from any directory. Does not submit a solver job. Regenerates summary and crossing.
"""
from pathlib import Path as P
import csv,sys,math,json,hashlib
import numpy as np
import circle
root=P(__file__).resolve().parent
def read(q):
    with (root/q).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def write(q,rs):
    with (root/q).open('w',encoding='utf8',newline='')as f:
        c=csv.DictWriter(f,list(rs[0]),lineterminator='\n');c.writeheader();c.writerows(rs)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def summary():
    summary=[];checks=[]
    for model in ('A90','B90','S90','T90'):
        group=read(model+'_bounds.csv')
        sig=json.loads((root/(model+'_check.json')).read_text('utf8'))
        for f,h in sig['source_sha256'].items():
            t=root/f if (root/f).exists() else root.parent/f
            if t.exists():assert sha(t)==h,(f,h)
        assert len(group)==1134 and sig['zero_degree_max_gap_pp']<1e-7 and sig['max_arc_gap_pp']<=.000040001
        assert len(set((x['key'],x['method'])for x in group))==1134
        for method in ('frequency','mass','section'):
            d=[x for x in group if x['method']==method]
            assert len(d)==378 and len(set(q['event']for q in d))==14 and len(set(q['record']for q in d))==21
            assert all(int(x['kept'])==39 and x['model']==model for x in d)
            for v in d:
                for y,z,x,ok in [('initial_signed_pct','four_peak_pct','peak','pass_peak'),('L2_initial_pct','L2_four_pct','L2','pass_trace')]:
                    l=float(v[x+'_lo_pct']);u=float(v[x+'_hi_pct'])
                    assert abs(float(v[y]))<=float(v[z])+2.e-10<=l+4.e-10<=u+6.e-10
                    assert u-l<=.000040001 and (l<=1.)==(u<=1.)==bool(int(v[ok]))
                assert abs(100.*(1.-float(v['M39_MNm'])/float(v['M90_MNm']))-float(v['witness_signed_pct']))<1.e-8
                assert abs(abs(float(v['witness_signed_pct']))-float(v['peak_lo_pct']))<1.e-8
            a=dict(model=model,method=method,n=len(d))
            for y,z,x in [('initial_signed_pct','four_peak_pct','peak'),('L2_initial_pct','L2_four_pct','L2')]:
                for tag,k in (('original',y),('four',z),('lo',x+'_lo_pct'),('hi',x+'_hi_pct')):
                    vals=[abs(float(v[k]))for v in d]
                    a[x+'_'+tag+'_max_pct']=max(vals)
                    if tag!='hi':a[x+'_'+tag+'_gt1']=sum(t>1. for t in vals)
                a[x+'_max_key']=max(d,key=lambda v:float(v[x+'_lo_pct']))['key']
                a[x+'_missed_by_four']=a[x+'_lo_gt1']-a[x+'_four_gt1']
            a['joint_pass']=sum(int(v['pass_peak'])*int(v['pass_trace']) for v in d)
            summary.append(a)
        checks.append(sig)
    assert len(summary)==12
    write('summary.csv',summary)
    return summary,checks
def tracecheck():
    data=[]
    for rule in ('ref90','frequency','mass','section'):
        z=np.load(root/('trace_'+rule+'.npz'),allow_pickle=False)
        assert str(z['key'])=='W50_30_7R06' and str(z['rule'])==rule
        assert float(z['t0_s'])==30 and float(z['dt_s'])==.005
        data.append(z['mat'])
    w,a,b=np.stack(data,axis=1)
    lo,hi,arg,x0,principal,*_=circle.evaluate(w,a,b,tol=.000001)
    alltab=read('A90_bounds.csv')
    for i,rule in enumerate(('frequency','mass','section')):
        r=next(v for v in alltab if v['key']=='W50_30_7R06' and v['method']==rule)
        for j,tag in enumerate(('peak','L2')):
            assert lo[j,i] <= float(r[tag+'_hi_pct'])+1e-9 and hi[j,i] >= float(r[tag+'_lo_pct'])-1e-9
    # Direct vector norms at every recorded time, independent of the polynomial pruning.
    angles=[v for v in read('angles.csv')if v['key']=='W50_30_7R06']
    assert len(angles)==1442
    md=0.
    for v in angles:
        r,e,tt,pk=circle.at(w,a,b,np.deg2rad(float(v['deg'])))
        assert abs(pk[0]-float(v['ref90']))<1.e-8
        for i,rule in enumerate(('frequency','mass','section')):
            md=max(md,abs(float(v[rule+'_signed_pct'])-r[i]),abs(float(v[rule+'_L2_pct'])-e[i]))
    assert md<1.e-8
    # Local controlling-time crossover on the reduced trace. Recheck against every time.
    def allmom(x):
        t=math.radians(x)
        v=w+a*math.cos(t)+b*math.sin(t)
        return np.hypot(v[:,0],v[:,1])
    left,right=304.50,304.75
    ja,jb=[int(np.argmax(allmom(x)[1]))for x in (left,right)]
    assert ja!=jb
    for _ in range(45):
        mid=(left+right)*.5;m=allmom(mid)[1]
        if m[ja]>m[jb]:left=mid
        else:right=mid
    m=allmom(mid)
    assert abs(m[1,ja]-m[1,jb])<1.e-10 and m[1].max()-m[1,ja]<1.e-9
    peak_delta=100.*abs(1.-m[1].max()/m[0].max())
    assert lo[0,0]-1.e-6<peak_delta<hi[0,0]+1.e-7
    rows=[]
    for deg in [304.50,mid,304.75]:
        m=allmom(deg)
        v=dict(deg=deg,M90_MNm=m[0].max(),t90_s=30+.005*m[0].argmax(),
         tA_s=30+.005*ja,tB_s=30+.005*jb,M39_A=m[1,ja],M39_B=m[1,jb],
         M39_max=m[1].max(),t39_sample_s=30+.005*m[1].argmax(),near_tie=int(abs(m[1,ja]-m[1,jb])<1e-9),
         signed_pct=(1-m[1].max()/m[0].max())*100)
        rows.append(v)
    write('crossing.csv',rows)
    return dict(example='W50_30_7R06',full_arc_peak_lower_pct=lo[0,0],full_arc_peak_upper_pct=hi[0,0],angles=len(angles),
        dense_grid_full_traces_max_gap_pp=md,crossing_deg=mid,peak_delta_pct=peak_delta,time_1_s=30+.005*ja,time_2_s=30+.005*jb)
if __name__=='__main__':
    results,checks=summary()
    data=read('rotated.csv');chains=read('projection.csv')
    assert len(data)==96 and len(chains)==72
    maxrot=max(float(v['max_component_gap_MNm'])for v in data)
    assert maxrot<1.e-7
    assert len(set((v['model'],v['key'],v['deg'])for v in data))==24
    for t in chains:
        r=lambda s:float(t[s])
        assert abs(r('wind_lost')+r('quake_lost')-r('direction_gap')-r('time_gap')-r('signed_diff'))<1.e-8
        assert abs(r('wind90_proj')+r('quake90_proj')-r('M90_MNm'))<1.e-8
    data=dict(rows=sum(z['rows']for z in checks),original_gap_pp=max(z['zero_degree_max_gap_pp']for z in checks),
        max_interval_pp=max(z['max_arc_gap_pp']for z in checks),rotated_inputs_checked=24,max_component_gap_MNm=maxrot,
        compact_example=tracecheck())
    tracked=sorted(p for p in root.iterdir()if p.suffix in ('.csv','.npz','.py','.json')and p.name!='recheck.json')
    data['sha256']={v.name:sha(v)for v in tracked}
    print(json.dumps({k:v for k,v in data.items()if k!='sha256'},indent=2))
    (root/'recheck.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
