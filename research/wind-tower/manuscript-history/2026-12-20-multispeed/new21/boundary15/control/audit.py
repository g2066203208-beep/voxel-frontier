"""Read-only inputs. Usage: python -B audit.py PairRoot WindRoot
PairRoot supplies 9.343881 and 19.20214. WindRoot supplies 15 and 24.
Each root contains native-full-<speed>-NTM with the original case directory.
No external packages, solver or network. Only generated summaries are written.
"""
from pathlib import Path
import csv,sys,re,math,hashlib,json,struct
out=Path(__file__).resolve().parent
pair,wind=map(Path,sys.argv[1:3])
def sha(file):
    with file.open('rb') as fp:
        h=hashlib.sha256()
        for buf in iter(lambda:fp.read(1<<20),b''):h.update(buf)
        return h.hexdigest()
def save(filename,rows):
    with (out/filename).open('w',encoding='utf8',newline='')as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def read_control(file,keys):
    lines=file.read_text('utf-8-sig').splitlines()
    result={}
    for key in keys:
        match,=[(i+1,row.split()[0].strip('"').replace('\\','/')) for i,row in enumerate(lines)
                if re.match(r'^\s*\S+\s+(?:!\s*)?'+re.escape(key)+r'\s',row)]
        line,val=match
        result[key]=val
        pars.append(dict(URef_mps=u,file=file.name,line=line,parameter=key,value=val))
    return result
def get_outb(f,rows):
    raw=f.read_bytes()
    fid,width,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw)
    assert (fid,width,n,nt,t0,dt)==(4,12,1387,12001,100.,.05)
    scales=struct.unpack_from('<%df'%n,raw,28)
    offsets=struct.unpack_from('<%df'%n,raw,28+4*n)
    addr=28+n*8;addr+=4+struct.unpack_from('<i',raw,addr)[0]
    fmt=struct.Struct('<'+('%ds'%width)*(n+1))
    names=[v.decode().strip()for v in fmt.unpack_from(raw,addr)]
    units=[v.decode().strip()for v in fmt.unpack_from(raw,addr+fmt.size)]
    addr+=fmt.size*2
    assert len(raw)==addr+nt*n*2 and len(rows)==nt
    result={}
    for ch,unit in dict(Wind1VelX='(m/s)',RotSpeed='(rpm)',BldPitch1='(deg)',GenPwr='(kW)',RtAeroFxi='(N)').items():
        j=names.index(ch)-1
        assert names.count(ch)==1 and units[j+1]==unit and scales[j]!=0
        data=[(struct.unpack_from('<h',raw,addr+2*(n*i+j))[0]-offsets[j])/scales[j] for i in range(nt)]
        err=max(abs(x-float(r[ch]))for x,r in zip(data,rows))
        assert err<1e-8 and all(math.isfinite(v) for v in data),(ch,err)
        result[ch]=data
        check.append(dict(URef_mps=u,channel=ch,unit=unit,samples=nt,half_quantum=0.5/abs(scales[j]),max_abs_diff_csv=err))
    assert all(abs(float(r['time_s'])-(100+i/20))<1e-9 for i,r in enumerate(rows))
    return result
def summary(tag,a,b):
    x={k:r[a:b] for k,r in values.items()}
    v=x['Wind1VelX'];n=len(v)
    times=[100+(a+i)/20 for i in range(n)]
    core=dict(URef_mps=u,window=tag)
    row=dict(core,first_openfast_s=times[0],last_openfast_s=times[-1],samples=n)
    for k,arr in x.items():
        row[k+'_min']=min(arr);row[k+'_mean']=math.fsum(arr)/n;row[k+'_max']=max(arr)
    step=next(q['half_quantum']for q in check if q['URef_mps']==u and q['channel']=='Wind1VelX')
    runs=[];start=None
    for i,val in enumerate(v+[-1]):
        if val>25:
            if start is None:start=i
        elif start is not None:
            runs.append((start,i))
            start=None
    count=sum(j-i for i,j in runs)
    assert count==sum(t>25 for t in v)
    i,j=max(runs,key=lambda p:p[1]-p[0],default=(0,0))
    row.update(samples_gt25=count,uncertain_within_half_quantum=sum(abs(z-25)<=step for z in v),
               gt25_sample_time_s=count/20,episodes=len(runs),longest_samples=j-i,longest_sample_time_s=(j-i)/20,
               first_longest_openfast_s=times[i] if j else '',last_longest_openfast_s=times[j-1] if j else '',
               longest_first_to_last_s=(j-i-1)/20 if j else '')
    stats.append(row)
    for i,j in runs:
        events.append(dict(core,first_openfast_s=times[i],last_openfast_s=times[j-1],samples=j-i,sample_time_s=(j-i)/20,maximum_mps=max(v[i:j])))
    pre=[0.]
    for z in v:pre.append(pre[-1]+z)
    for sec in (1,3,10,30,60,120,180,600):
        k=sec*20
        if k>n:continue
        av=[(pre[i+k]-pre[i])/k for i in range(n-k+1)]
        i=av.index(max(av));peak=math.fsum(v[i:i+k])/k
        assert abs(peak-max(av))<1e-8
        slides.append(dict(core,width_s=sec,samples_per_window=k,windows=len(av),
                           max_running_mean_mps=peak,first_openfast_s=times[i],last_openfast_s=times[i+k-1],
                           count_gt25=sum(t>25 for t in av)))
stats=[];events=[];slides=[];files=[];pars=[];check=[]
for u,root in [('9.343881',pair),('15',wind),('19.20214',pair),('24',wind)]:
    d=root/('native-full-'+u+'-NTM');c=d/'case'
    meta=json.loads((d/'fast.json').read_bytes())
    turb=read_control(d/'case.inp','URef HubHt RefHt RandSeed1 IEC_WindType IECturbc'.split())
    fst=c/'DTU_10MW_RWT.fst'
    f=read_control(fst,'CompServo CompInflow TMax TStart DT_Out ServoFile InflowFile'.split())
    sv=c/f['ServoFile'];iw=c/f['InflowFile']
    s=read_control(sv,'PCMode VSContrl GenTiStp TimGenOn TimGenOf TPitManS(1) TPitManS(2) TPitManS(3) HSSBrMode DLL_FileName DLL_InFile'.split())
    ctrl=sv.parent/s['DLL_InFile'];dll=sv.parent/s['DLL_FileName']
    ctl=read_control(ctrl,'VS_ControlMode PC_ControlMode SD_Mode SD_MaxPit SD_CornerFreq'.split())
    point=read_control(iw,'WindType WindVxiList WindVyiList WindVziList FileName_BTS'.split())
    assert float(turb['URef'])==float(u) and turb['IEC_WindType']=='NTM' and turb['IECturbc']=='A' and turb['RandSeed1']=='20261124'
    assert f['CompServo']==f['CompInflow']=='1' and point['WindType']=='3' and point['WindVziList']==turb['HubHt']==turb['RefHt']=='161.368806'
    assert s['PCMode']==s['VSContrl']=='5' and s['GenTiStp']=='True' and float(s['TimGenOf'])>float(f['TMax'])
    assert all(float(s['TPitManS(%s)'%i])>float(f['TMax']) for i in (1,2,3))
    assert s['HSSBrMode']==ctl['SD_Mode']=='0' and ctl['PC_ControlMode']=='1'
    log=d/'openfast.log';outb=c/'DTU_10MW_RWT.outb';rotor=d/'rotor.csv';bts=c/point['FileName_BTS']
    logtext=log.read_text('utf8',errors='ignore')
    assert 'Running ROSCO-v2.6.0'in logtext and 'OpenFAST terminated normally.'in logtext
    compare={rotor:'csv_sha256',log:'log_sha256',outb:'outb_sha256',bts:'bts_sha256'}
    for file in [d/'case.inp',fst,sv,iw,ctrl,dll,d/'fast.json',rotor,log,outb,bts]:
        digest=sha(file)
        if file in compare:assert digest==meta[compare[file]]
        files.append(dict(URef_mps=u,source=file.relative_to(root).as_posix(),sha256=digest,fast_json_key=compare.get(file,'')))
    with rotor.open(encoding='utf-8-sig',newline='')as f:
        values=get_outb(outb,list(csv.DictReader(f)))
    summary('load',0,12000)
    summary('response',600,5580)
for fname,rows in [('windows',stats),('runs',events),('moving',slides),('sources',files),('parameters',pars),('verification',check)]:
    save(fname+'.csv',rows)
print('Sources, metrics, intervals, windows, parameters, checks:',len(files),len(stats),len(events),len(slides),len(pars),len(check))
