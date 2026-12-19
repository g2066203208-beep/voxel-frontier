"""Chapter 4/5 sensitivity checks. python audit08.py <checkout> [<extracted OUTB parent containing CASES>]"""
import csv,sys,struct,hashlib,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
hist=Path(sys.argv[1])/'research/wind-tower/manuscript-history'
root=hist/'2026-12-19-advisor-scope'
def load(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def col(data,k):return np.array([float(a[k]) for a in data])
def save(name,rows):
    with (here/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
mats={}
for tag in 'WEC':
    rows=load(root/f'global/data/{tag}_cuts.csv')
    assert np.array_equal(col(rows,'phase_s'),np.repeat(np.arange(80),31))
    assert np.array_equal(col(rows,'time_s'),col(rows,'phase_s')+(0 if tag=='E' else 30))
    h=col(rows,'cut_m')[:31]
    assert np.array_equal(np.tile(h,80),col(rows,'cut_m'))
    assert np.allclose(col(rows,'dM_MNm'),np.hypot(col(rows,'dM1_MNm'),col(rows,'dM3_MNm')))
    mats[tag]=col(rows,'dM_MNm').reshape(80,31)
w,e,c=[mats[k] for k in 'WEC']
x,y=(c-w)[:,[0,-1]].T
rank=np.argsort(np.argsort(-w[:,-1],kind='stable'))+1
def gain(keep):return (c[keep].max(0)/w[keep].max(0)-1)*100
gain0=gain(slice(None))
loo=np.stack([gain(np.arange(80)!=i) for i in range(80)])
save('moments80.csv',[dict(clock_s=i+30,phase_s=i,upper_W_rank=rank[i],**{f'{k}_{z}_MNm':a[i,j] for k,a in mats.items() for z,j in [('lower',0),('upper',-1)]},diff_lo_MNm=x[i],diff_hi_MNm=y[i],omit_lo_pct=loo[i,0],omit_hi_pct=loo[i,-1]) for i in range(80)])
save('omit31.csv',[dict(cut_m=h[j],W_s=30+w[:,j].argmax(),C_s=30+c[:,j].argmax(),gain_pct=gain0[j],omit57_pct=loo[27,j],omit60_pct=loo[30,j],min_pct=loo[:,j].min(),max_pct=loo[:,j].max(),n_positive=int((loo[:,j]>0).sum())) for j in range(31)])
stats=[]
for k in (80,8,4):
    for tol in (0.,0.01):
        mask=rank<=k
        count=lambda a,b:int((mask&(a*x>tol)&(b*y>tol)).sum())
        stats.append(dict(W_upper_top_k=k,tol_MNm=tol,both_inc=count(1,1),both_dec=count(-1,-1),low_dec_high_inc=count(-1,1),low_inc_high_dec=count(1,-1),tied=int((mask&((abs(x)<=tol)|(abs(y)<=tol))).sum()),upper_inc=int((mask&(y>tol)).sum())))
save('pairs.csv',stats)
fl=load(root/'v07/analysis/flange_frame_check.csv')
out=[]
for tag in 'WEC':
    frames=[a for a in fl if a['tag']==tag]
    f0=col(frames,'base_MPa');f1=col(frames,'IR120_MPa')
    assert np.allclose(f0/315,col(frames,'ratio100')) and np.allclose(f1/295,col(frames,'ratio120'))
    sets={'flange':(f0,f1)}
    if tag!='E':
        a,b=[load(hist/f'2026-12-18-native-i9/data/{tag}{s}.csv') for s in ['100','']]
        for rows,exp in [(a,f0),(b,f1)]:
            assert np.array_equal(col(rows,'t'),col(frames,'t_s')) and np.allclose(col(rows,'flange'),exp)
        for zone in ('anchor','outer'):
            sets[zone]=(col(a,zone),col(b,zone))
    for zone,(aa,bb) in sets.items():
        for n in (len(aa),10):
            sel=np.argsort(-f0,kind='stable')[:n]
            A,B=aa[sel],bb[sel]
            row=dict(tag=tag,zone=zone,top_n_base_flange=n,stress_drop_frames=int(sum(B<A)),base_peak_MPa=A.max(),IR_peak_MPa=B.max(),drop_pct=100*(1-B.max()/A.max()),ratio_rise_frames='',ratio_peak_drop_pct='',critical_delta_pct='')
            if zone!='outer':
                p=A.max()/315;q=B.max()/295
                row.update(ratio_rise_frames=int(sum(B/295>A/315)),ratio_peak_drop_pct=100*(1-q/p),critical_delta_pct=100*(p-q)/(p+q))
            out.append(row)
save('flange.csv',out)

def decode(b):
    fid,L,n,k,t0,dt=struct.unpack_from('<hhiidd',b)
    assert fid==4 and k in (101,12001) and abs(t0-100)<1e-9 and abs(dt-.05)<1e-10
    slopes,offsets=np.frombuffer(b,dtype='<f4',count=2*n,offset=28).reshape(2,n).astype(float)
    start=28+8*n
    desc=struct.unpack_from('<i',b,start)[0]
    start+=4+desc
    def fields(offset):
        return [x.decode().strip() for x in np.frombuffer(b,dtype='S%d'%L,count=n+1,offset=offset)]
    names=fields(start);units=fields(start+(n+1)*L)
    assert names[0]=='Time'
    packed=np.frombuffer(b,dtype='<i2',offset=start+(n+1)*L*2).reshape(k,n)
    assert np.all(np.isfinite(slopes)) and (slopes!=0).all()
    def read(channel):
        j=names.index(channel)-1
        return (packed[:,j].astype(float)-offsets[j])/slopes[j]
    return t0+np.arange(k)*dt,n,read,dict(zip(names,units))

src=json.loads((here/'gage_sources.json').read_text())
dets=[];cases=[]
for case,meta1 in src.items():
    if not case.endswith('105'):continue
    raw=(here/(case+'.outb')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta1['outb_sha256']
    t,n,ch,u=decode(raw)
    assert len(t)==101 and abs(t[-1]-105)<1e-8
    cases.append(ch)
    for i,node in enumerate(map(int,meta1['fields'][-1].split()[0].split(',')),1):
        name='TwHt%d'%i
        xk,yk,zk=[name+s for s in ('ALxt','ALyt','TPzi')]
        assert u[xk]==u[yk]=='(m/s^2)' and u[zk]=='(m)'
        z=ch(zk);zn=(node-.5)*158/1120
        assert abs(z-zn).max()<.001
        acc=np.hypot(ch(xk),ch(yk))
        dets.append(dict(case=case,gage=i,node=node,z_nom_m=zn,z_min_m=z.min(),z_max_m=z.max(),amax_ms2=acc.max(),t_amax_s=t[acc.argmax()],rms_ms2=np.sqrt(np.mean(acc**2))))
for chan in ('ALxt','ALyt','TPzi'):
    assert np.array_equal(cases[0]('TwHt1'+chan),cases[1]('TwHt6'+chan))
for k in ('TwrBsMxt','TwrBsMyt','YawBrTDxp','Wind1VelX','RotSpeed'):
    assert np.array_equal(cases[0](k),cases[1](k))
save('window5s.csv',dets)
if len(sys.argv)<3:sys.exit(0)

meta=json.loads((root/'wind_readback/historical36.json').read_text(encoding='utf8'))['results']
assert len(meta)==36
g=[]
for f in meta:
    b=(Path(sys.argv[2])/f['member']).read_bytes()
    assert hashlib.sha256(b).hexdigest()==f['outb_sha256'].lower()
    t,n,ch,u=decode(b)
    assert n==295 and len(t)==12001
    m=np.hypot(ch('TwrBsMxt'),ch('TwrBsMyt'))*.001
    assert abs(m.max()-float(f['Mmax_MNm']))<1e-6
    for i,node in enumerate([1,3,5,7,9,13,15,17,20],1):
        name='TwHt%d'%i
        xk,yk,zk=[name+s for s in ('ALxt','ALyt','TPzi')]
        assert u[xk]==u[yk]=='(m/s^2)' and u[zk]=='(m)'
        z=ch(zk)
        zn=(node-.5)*158/1120
        assert abs(z-zn).max()<0.001
        acc=np.hypot(ch(xk),ch(yk))
        g.append(dict(case=f['case'],gage=i,node=node,z_nom_m=zn,z_min_m=z.min(),z_max_m=z.max(),amax_ms2=acc.max(),t_amax_s=t[acc.argmax()],rms_ms2=np.sqrt(np.mean(acc**2)),t_mmax_s=t[m.argmax()],a_at_mmax_ms2=acc[m.argmax()]))
save('wind36_base.csv',g)

