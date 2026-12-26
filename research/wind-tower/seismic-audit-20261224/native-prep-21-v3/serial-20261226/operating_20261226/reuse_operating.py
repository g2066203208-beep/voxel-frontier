"""固定 A100 历史运行风与 D05 的线性同步比较。运行 python -B reuse_operating.py。
读取历史原生纯风，D05 由原生双水平脉冲重建，不运行 Abaqus。
所有结果在脚本所在目录。路径关系沿用原工作树。
"""
import sys, os, csv, hashlib
from pathlib import Path as P
sys.dont_write_bytecode = True
assert __debug__
OUT = P(__file__).resolve().parent
ROOT = OUT.parent
STAGE = ROOT / 'stage1_20261226'
WT = ROOT.parent.parent
FE = WT/'FE21/A'
POST = FE/'post'
EQ = 'NEW21_I7D_D05'
assert OUT.drive.upper() == 'D:'
for v in ('TMP','TEMP','TMPDIR'):
    os.environ[v]=str(OUT)
os.chdir(STAGE)
sys.path.insert(0, str(STAGE))
from levels_wave import Basis, Series, K, rows, loadjs, DT, COMP, digest, pair, np
from levels_analysis import vm

audit,peaks,summary=[],[],[]
def log(name,value,scope='common'):
    audit.append(dict(scope=scope,check=name,value=value))
def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
def write(name,table):
    with (OUT/('reuse_'+name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(table[0]))
        w.writeheader()
        for r in table:
            w.writerow({k:'%.13g'%v if isinstance(v,(float,np.floating)) else v for k,v in r.items()})

def separate(b):
    i=b.index(b'*Amplitude')
    j=b.index(b'*Step, name=PT_BALANCE')
    k=b.index(b'*Step, name=',b.index(b'*Step, name=MODAL_30')+1)
    return b[:i],b[i:j],b[j:k],b[k:]

def checks():
    r,=[r for r in rows(K/'input_manifest63.csv') if r['case_id']==EQ]
    d,=[d for d in rows(K/'screen_receipts.csv') if d['case_id']==EQ and d['model']=='A100']
    assert r['scenario']=='I7D' and r['record_id']=='D05' and r['coordinate']=='X east; Z south; Y vertical not loaded'
    assert d['source_input_sha256']==r['input_sha256']=='dc8572724c0dba8fe649eda0ef0fa66a6485afa4521765006f652c3764d5eed7'
    g=pair(r)
    assert len(g)==21000 and DT==.005 and np.max(abs(g[0]))==0
    log('input_SHA256',r['input_sha256'])
    log('input_max_XZ_norm_mps2',np.linalg.norm(g,axis=1).max())
    fe=loadjs(FE/'model.json')
    b=(FE/'run.inp').read_bytes()
    assert digest(b)==fe['sha256']=='d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd'
    log('FE21_run.inp_SHA256',digest(b))
    assert fe['thickness_mm']==100 and fe['dt_s']==DT
    m,aw,base,steps=separate(b)
    assert digest(m+base)=='f20dcb42a3be510861cdaf20bddf62463a7a1e973747c183c33974f0249ab2fa'
    log('common_A100_model_PT_gravity_modal_SHA256',digest(m+base))
    ref=ROOT/'NEW21_I8R_R05_A100'
    mr,_,br,sr=separate((ref/'run.inp').read_bytes())
    assert (mr,br)==(m,base)
    d05=m+(K/r['input_file']).read_bytes()+base+sr.replace(b'NEW21_I8R_R05',EQ.encode()).replace(b'0.005,149.995',b'0.005,104.995')
    assert digest(d05)==d['deck_sha256']
    log('D05_screen_deck_reconstructed_SHA256',digest(d05))
    c=(FE/'cont.inp').read_bytes()
    assert b'*Restart, read, step=2\n' in c and c[c.index(b'*Step, name=MODAL_30'):]==base[base.index(b'*Step, name=MODAL_30'):]+steps
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (FE/'cont.sta').read_text(errors='ignore')
    log('FE21_cont.inp_SHA256',digest(c))
    f0,r0=loadjs(POST/'initial.json'),loadjs(ref/'verified/initial.json')
    assert len(f0['modes_Hz'])==30 and f0['modes_Hz']==r0['modal_frequencies_Hz']
    assert abs(f0['PT_MN']-r0['initial_PT_force_MN'])<1e-10
    log('identical_reported_frequencies',30)
    log('PT_MN',f0['PT_MN'])
    pm=loadjs('pulse_manifest.json')
    pulse=P('run.inp').read_bytes()
    mp,_,bp,_=separate(pulse)
    assert digest(pulse)==pm['pulse_deck_sha256']==loadjs('native_evidence.json')['sha256']['run.inp']
    add=''.join('*Elset, elset=MON_%s, instance=%s\n%s\n'%(i,k,','.join(map(str,v))) for i,(k,v) in enumerate(pm['sets'].items()))
    assert mp==m.replace(b'*End Assembly',add.encode()+b'*End Assembly') and bp==base
    assert pm['dt']==DT and pm['peak_mps2']==100
    log('pulse_deck_SHA256',digest(pulse))
    for file in ('rna_X.npy','rna_Z.npy','stress_X.npy','stress_Z.npy','monitors.csv','pulse_history.json','levels_wave.py','levels_analysis.py','stress_R05.npz'):
        log(file+'_SHA256',sha(P(file)))
    for file in ('gravity.npz','order.json','initial.json'):
        log('FE21_'+file+'_SHA256',sha(POST/file))
    hist=rows('levels_native.csv')
    for q in ('U_m','A_abs_mps2','plate48_history_MPa'):
        x=[r for r in hist if r['quantity']==q]
        assert len(x)==7
        worst=max(float(r[k]) for r in x for k in ('Linf_normalized','L2_relative'))
        assert worst<1e-3
        log('prior_7_I8R_max_normalized_error_'+q,worst)
    return g,m,base,aw,c,fe

def check_force(tag,speed,src,m,base,aw,c,fe):
    v=tag.replace('W','V')
    assert fe['wind'][v]['speed']==speed and 'NTM' in fe['wind'][v]['source']
    path=WT/'W98/jobs'/src
    w=(path/'run.inp').read_bytes()
    assert digest(w)==loadjs(path/'job.json')['deck_sha256']==loadjs(path/'native.json')['sha']
    log('W98_run.inp_SHA256',digest(w),tag)
    mw,aa,bw,sw=separate(w)
    assert mw==m and bw==base
    st=c.split(('*Step, name='+tag+',').encode())[1].split(b'*End Step')[0]
    assert b'*Modal Dynamic, CONTINUE=NO\n0.005,278.995' in st and b'*Base Motion' not in st
    assert b'U1,U3,A1,A3' in st and ','.join(COMP).encode() in st
    def cload(s):
        return s[s.index(b'*Cload'):s.index(b'*Restart,')]
    assert cload(st).count(b'*Cload')==150 and cload(sw).replace(b'V19_',v.encode()+b'_')==cload(st)
    def amp(b,pr):
        prefix=b'*Amplitude, name='+pr.encode()+b'_'
        return {q.split(b',',1)[0]:q.split(b'\n',1)[1].split(b'*',1)[0] for q in b.split(prefix)[1:]}
    fa=amp(aw,v)
    wa=amp(aa,'V19')
    def parse(x):
        return np.fromstring(x.strip().replace(b'\n',b','),sep=',').reshape(-1,2)
    assert len(fa)==150 and set(fa)==set(wa)
    hi=0.
    for k,x in fa.items():
        y=parse(x)
        z=parse(wa[k])[:5581]
        assert y.shape==(5581,2) and np.array_equal(y[:,0],z[:,0])
        assert np.max(abs(y[:,0]-np.arange(5581)*.05))<1.e-10
        assert np.allclose(y[:,1],z[:,1],atol=1e-11,rtol=2e-11)
        hi=max(hi,np.max(abs(y[:,1]-z[:,1])))
    log('NTM_CLOAD_channels_equal_mapping',len(fa),tag)
    log('NTM_wind_samples_checked_per_channel',5581,tag)
    log('NTM_max_amplitude_abs_delta_N_or_Nm',hi,tag)

def quake(g):
    h=Basis()
    assert h.keys['axes']==['X','Z']
    mon=rows('monitors.csv')
    assert h.keys['ids']==[[r['region'],int(r['element']),int(r['ip'])] for r in mon]
    assert [int(r['index']) for r in mon]==list(range(119))
    ids=h.plate
    assert len(ids)==48 and set(ids)=={i for i,r in enumerate(mon) if r['wind_shared']=='True'}
    assert all(mon[i]['region']=='FLANGE_SOLID' for i in ids)
    geo=[mon[i] for i in ids]
    target=np.array([(int(r['element'])-1)*8+int(r['ip'])-1 for r in geo])
    assert len(set(target))==48
    with np.load(POST/'gravity.npz') as z:
        xyz=z['xyz'][target]
        s0=z['FLANGE_SOLID-1'][target]
    rt=np.column_stack((np.hypot(xyz[:,0],xyz[:,2]),xyz[:,1],np.degrees(np.arctan2(xyz[:,2],xyz[:,0]))%360))
    diff=np.max(abs(rt-np.array([[float(r[k]) for k in ('r_m','y_m','theta_deg')] for r in geo])),axis=0)
    assert np.max(diff)<1e-7 and np.max(abs(s0-h.base[ids]))<1e-9
    log('shared_IP_count',len(target))
    for k,d in zip(('r_m','y_m','theta_deg'),diff):
        log('mapping_max_abs_delta_'+k,d)
    log('gravity_max_abs_delta_MPa',np.max(abs(s0-h.base[ids])))
    q=Series(h,g)
    ix=np.arange(0,q.n,10)
    assert np.array_equal(ix,q.idx[:-1]) and q.idx[-1]==q.n-1
    ds=np.empty((48,len(ix),6))
    for i in range(0,48,4):
        ds[i:i+4]=q.stress(ids[i:i+4])[:,ix,:]
    assert np.max(abs(ds[:,0]))==0
    y=vm(s0[:,None,:]+ds)
    inner=rt[:,0]<2.35
    assert inner.any() and (~inner).any()
    eqchecks={'U_m':np.linalg.norm(q.rna[:2],axis=0),'A_abs_mps2':np.linalg.norm(q.rna[2:],axis=0),
              'inner_VM_MPa':y[inner].max(axis=0),'outer_VM_MPa':y[~inner].max(axis=0)}
    for r in rows('levels_events.csv'):
        if r['case_id']!=EQ or r['metric'] not in eqchecks:
            continue
        key=r['metric']
        x=eqchecks.pop(key)
        dt=.05 if 'VM' in key else DT
        val,t=('peak_50ms','t_50ms_s') if 'VM' in key else ('peak','t_s')
        dev=abs(x.max()-float(r[val]))
        assert dev<1e-6 and abs(x.argmax()*dt-float(r[t]))<1e-7
        log('D05_abs_delta_existing_stage1_peak_'+key,dev)
    assert not eqchecks
    return target,geo,s0,q.rna,ds,inner

def observe(tag,target,s0):
    def data(suffix):
        path=POST/(tag+'_'+suffix+'.npz')
        log(path.name+'_SHA256',sha(path),tag)
        return np.load(path)
    with data('reference') as z:
        t=z['t']
        u=z['rel'].T
    with data('hist') as z:
        ts=z['t']
        i=z['ip_index']
        assert set(i)==set(target) and len(i)==48
        take=np.array([np.flatnonzero(i==v).item() for v in target])
        assert np.array_equal(z['s0'][take],s0)
        ds=z['ds'][take]
    assert all(x['names']==COMP for x in loadjs(POST/'order.json').values())
    with data('points') as z:
        assert np.array_equal(z['probes'],i)
        err=np.max(abs(ds[:,::20].transpose(1,0,2)-z['ds'][:,take]))
        assert err<1e-9
        log('max_abs_history_vs_280_field_frames_MPa',err,tag)
    assert u.shape==(4,55800) and ds.shape==(48,5581,6)
    assert np.isfinite(u).all() and np.isfinite(ds).all() and not np.any(u[:,0]) and not np.any(ds[:,0])
    # FE21 history timestamps are stored as single-precision seconds. Recover integer sample IDs.
    ti=np.rint(t/DT).astype(int)
    si=np.rint(ts/DT).astype(int)
    assert np.array_equal(ti,np.arange(55800)) and np.array_equal(si,np.r_[np.arange(0,55800,10),55799])
    err=max(np.max(abs(t-ti*DT)),np.max(abs(ts-si*DT)))
    assert err<2.e-5
    log('max_time_rounding_s',err,tag)
    sel=np.flatnonzero((ti>=6000)&(ti<27000))
    sj=np.flatnonzero((si>=6000)&(si<27000))
    assert np.array_equal(ti[sel]-6000,np.arange(21000))
    assert np.array_equal(si[sj]-6000,np.arange(0,21000,10))
    return u[:,sel],ds[:,sj]

def compare(tag,speed,metric,unit,vals,geo=None):
    step=.05 if geo is not None else DT
    n=vals[0].shape[-1]
    assert n==(2100 if geo is not None else 21000)
    ms=round(step*1000)
    fields=[]
    for mode,y in zip(('W','E','WE'),vals,strict=True):
        assert np.isfinite(y).all()
        i,j=np.unravel_index(y.argmax(),y.shape)
        row=geo[i] if geo is not None else {}
        pos=(row['element']+'/IP'+row['ip']) if row else 'RNA_160m'
        v=y[i,j]
        item=dict(wind=tag,speed_mps=speed,metric=metric,unit=unit,case=mode,
            peak=v,t_global_s=(30000+j*ms)/1000,t_since_EQ_s=j*ms/1000,site=pos,
            element=row.get('element',''),ip=row.get('ip',''),r_m=row.get('r_m',''),
            y_m=row.get('y_m','160'),theta_deg=row.get('theta_deg',''),
            dt_s=step,n_times=n,n_sites=len(y),start_s=30.,last_s=(30000+(n-1)*ms)/1000,
            boundary_peak=int(j==0 or j==n-1),end_over_peak=y[:,-1].max()/v,
            W_at_site_time=vals[0][i,j],E_at_site_time=vals[1][i,j],WE_at_site_time=vals[2][i,j])
        peaks.append(item)
        fields.append(item)
    a,b,c=fields
    summary.append(dict(wind=tag,speed_mps=speed,metric=metric,unit=unit,
        W=a['peak'],E=b['peak'],WE=c['peak'],WE_vs_W_pct=100*(c['peak']/a['peak']-1),
        WE_vs_E_pct=100*(c['peak']/b['peak']-1),WE_vs_larger_pct=100*(c['peak']/max(a['peak'],b['peak'])-1),
        WE_t_global_s=c['t_global_s'],WE_site=c['site'],W_same_site_time=c['W_at_site_time'],
        E_same_site_time=c['E_at_site_time']))

def run():
    g,m,base,aw,c,fe=checks()
    target,geo,s0,ue,se,inner=quake(g)
    for tag,speed,src in [('W09',9.343881,'U9P343881_NTM_HIST_A100'),('W19',19.20214,'U19P20214_NTM_HIST_A100')]:
        check_force(tag,speed,src,m,base,aw,c,fe)
        uw,sw=observe(tag,target,s0)
        for name,unit,ix in [('U_m','m',slice(0,2)),('A_abs_mps2','m/s^2',slice(2,4))]:
            vals=[np.hypot(x[ix][0],x[ix][1])[None,:] for x in (uw,ue,uw+ue)]
            compare(tag,speed,name,unit,vals)
        tot=[vm(s0[:,None,:]+s) for s in (sw,se,sw+se)]
        for name,mask in [('plate48_VM_MPa',np.ones(48,bool)),('inner_VM_MPa',inner),('outer_VM_MPa',~inner)]:
            compare(tag,speed,name,'MPa',[v[mask] for v in tot],[geo[i] for i in np.flatnonzero(mask)])
    assert len(peaks)==30 and len(summary)==10
    write('peaks',peaks)
    write('summary',summary)
    write('checks',audit)
    notes=[
        ('用途','固定 A100 原构造。比较历史正常运行湍流风 W09、W19 各自与 NEW21_I7D_D05 在同一时间窗内的线性响应。研究筛查状态为 HOLD_RESEARCH_CANDIDATE。'),
        ('来源','W09 和 W19 分别取 FE21/A/post 的 9.343881 与 19.20214 m/s NTM 纯风原生结果。以重力状态为起点，各风步独立。两档各核对 W98 同风速输入的 150 个荷载通道、每通道 5581 个时刻及荷载方向。'),
        ('纯震','从 package 的 D05 双水平原输入重建，保持原幅值和方向，+X 向东、+Z 向南。按 stage1_20261226/levels_wave.py 的双方向脉冲响应卷积。既有七条 I8R 记录的原生对照误差和本次 D05 的前期结果复算差见 reuse_checks.csv。'),
        ('同步','风从 0 s 开始。30 s 起震。RNA 在 30.000 至 134.995 s 每 0.005 s 取样，共 21000 点。法兰在 30.000 至 134.950 s 每 0.05 s 取样，共 2100 点。舍去不能与风历史同步的地震末帧，未插值。'),
        ('记号','W、E、WE 依次代表纯风、纯震和两者同步组合。组合先逐时叠加同点同方向分量，随后取水平模或等效应力。E 在两档行中重复使用同一条 D05。'),
        ('RNA','160 m 参考点的 U_m 为相对基底的水平位移模。A_abs_mps2 为水平绝对加速度模，纯震相对加速度加回一次基底加速度，纯风基底静止。'),
        ('法兰','按单元号、积分点号一一配对，校核半径、高度、方位与基态六个应力分量。预应力与自重基态保留一次，分别叠加风、震或两者的应力增量后计算 von Mises 应力。'),
        ('范围','plate48_VM_MPa 仅涵盖六个单元的 48 个共同积分点。inner 和 outer 分别为半径小于 2.35 m 的 32 点和其余 16 点。所报峰值受取点、时间间隔及观测窗限制。'),
        ('读表','reuse_summary.csv 中 WE_vs_larger_pct 表示组合峰值相对两项较大峰值的变化百分比。末两列列出组合达到峰值时同点同刻的单项响应模。总应力和合量均不可直接按标量峰值相加。'),
        ('时空位置','reuse_peaks.csv 展开每档、每项、每种荷载的峰值。t_global_s 自起风计时，t_since_EQ_s 自起震计时。site 给出 RNA 或单元号与积分点号。theta_deg 从 +X 朝 +Z 增大。boundary_peak 为 1 表示峰值落在窗端，end_over_peak 为末时刻测点包络与窗内峰值之比。'),
        ('结果','两档组合的法兰 48 点峰值都在 4992 单元第 8 积分点。9.343881 m/s 案在 87.05 s 达到 354.001 MPa，19.20214 m/s 案在 100.80 s 达到 345.611 MPa。两案水平绝对加速度峰值分别为 1.179 与 1.462 m/s²。'),
        ('边界','这两档组合均由线性叠加得到。各档仅一条历史风、一条地震记录、一个方向和起震时刻。未作组合原生求解或全场峰值搜索，不覆盖地震结束后的自由响应。不能据此推断风速趋势、屈服发展、非线性承载力或设计合规性。'),
        ('复算','在原目录结构中执行 python -B reuse_operating.py。只读历史输入与结果，生成本说明、reuse_checks.csv、reuse_peaks.csv 和 reuse_summary.csv。')
    ]
    write('notes',[{'项目':k,'说明':v} for k,v in notes])
    print('OK',len(peaks),len(summary),len(audit))

if __name__=='__main__':
    run()

