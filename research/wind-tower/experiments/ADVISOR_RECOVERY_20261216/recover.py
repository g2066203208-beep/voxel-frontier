"""Recover existing native binary outputs. No calls to any solver."""
import csv, hashlib, io, json, math, re, struct, sys
from pathlib import Path
import numpy as np

CASES = {
 'uniform_11p4': (49536315096,16880415287,11.4,'uniform'),
 'uniform_22': (49536315096,16879004651,22,'uniform'),
 'uniform_24': (49536315096,16878492604,24,'uniform'),
 'NTM_22': (49536653691,16880676252,22,'NTM'),
 'ETM_22': (49536653691,16883310285,22,'1ETM'),
}
root=Path('recovered')
out=Path('recovery-results')
out.mkdir(exist_ok=False)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def read_outb(path):
    raw=path.read_bytes(); f=io.BytesIO(raw)
    def read(fmt):
        fmt='<'+fmt
        return struct.unpack(fmt,f.read(struct.calcsize(fmt)))
    file_id,=read('h')
    assert file_id in (2,4),file_id
    width=read('h')[0] if file_id==4 else 10
    n,nt=read('ii')
    assert 1<=width<=256 and 1<=n<=4096 and nt==12001,(width,n,nt)
    t0,dt=read('dd')
    scales=np.array(read('f'*n),dtype=float)
    offsets=np.array(read('f'*n),dtype=float)
    desc_n,=read('i')
    assert 0<=desc_n<=1000000
    description=f.read(desc_n).decode('utf8',errors='replace')
    def strings():
        return [f.read(width).decode('ascii').strip('\x00 ') for _ in range(n+1)]
    names,units=strings(),strings()
    assert len(set(x.casefold() for x in names))==n+1
    pos=f.tell()
    assert len(raw)-pos==2*n*nt
    assert abs(t0-100)<1e-5 and abs(dt-.05)<1e-8,(t0,dt)
    assert np.isfinite(scales).all() and np.all(scales!=0) and np.isfinite(offsets).all()
    packed=np.frombuffer(raw,dtype='<i2',offset=pos).reshape(nt,n)
    values=(packed.astype(float)-offsets)/scales
    assert np.isfinite(values).all()
    for ti in (0,nt//2,nt-1):
        for ci in (0,n//2,n-1):
            x=struct.unpack_from('<h',raw,pos+2*(ti*n+ci))[0]
            assert math.isclose((x-offsets[ci])/scales[ci],values[ti,ci],rel_tol=1e-13)
    return t0+dt*np.arange(nt),names,units,values,description
groups=('Fx','Fy','Mm','Fn','Ft','Fl','Fd','VRel','Alpha')
rotor=['RtAero'+k+'h' for k in ('Fx','Fy','Fz','Mx','My','Mz')]
oper=['RotSpeed','GenPwr','BldPitch1','BldPitch2','BldPitch3','Azimuth','Wind1VelX','Wind1VelY','Wind1VelZ','YawPos']
base=['TwrBs'+k for k in ('Fxt','Fyt','Fzt','Mxt','Myt','Mzt')]
req=oper+rotor+base
all_summary=[]
failures=[]
for case,(run,artifact,speed,kind) in CASES.items():
    d=out/case; d.mkdir()
    try:
        fs=list((root/case).rglob('*.outb'))
        assert len(fs)==1,fs
        f=fs[0]
        t,names,units,v,description=read_outb(f)
        with (d/'channels.csv').open('w',newline='') as h:
            w=csv.writer(h);w.writerow(['index','native_name','native_unit']);w.writerows(zip(range(len(names)),names,units))
        print(case,'RAW_HEADER',len(names),names[:30],names[-30:],flush=True)
        lookup={s.casefold():i for i,s in enumerate(names)}
        get=lambda k:v[:,lookup[k.casefold()]-1]
        node_pat=re.compile(r'^A?B([123])N(\d{1,3})('+'|'.join(groups)+r')$',re.I)
        mapping={}
        for i,k in enumerate(names):
            m=node_pat.fullmatch(k)
            if m:
                key=(int(m[1]),int(m[2]),m[3].casefold())
                assert key not in mapping,key
                mapping[key]=i
        logs=list((root/case).rglob('solver.log'))
        assert len(logs)==1 and 'OpenFAST terminated normally' in logs[0].read_text(errors='replace')
        cf=list((root/case).rglob('config.json'))
        assert len(cf)==1
        cfg=json.loads(cf[0].read_text())
        result={'case':case,'source_run':run,'artifact_id':artifact,'speed_m_s':speed,'kind':kind,'solver_normal':True,
            'outb_sha256':sha(f),'samples':len(t),'first_s':float(t[0]),'last_s':float(t[-1]),'dt_s':float(t[1]-t[0]),
            'native_channels':len(names)-1,'blade_node_channels':len(mapping),'description':description,'source_config':cfg,
            'scope':'historical reduced OpenFAST model, tower aero disabled; no FE load mapping acceptance',
            'status':'HEADER_AND_TIME_PASS'}
        if kind!='uniform':
            bts=list((root/case).rglob('*.bts'))
            assert len(bts)==1,bts
            with bts[0].open('rb') as bf:
                head=bf.read(26)
            bid,nz,ny,ntwr,nts,dz=struct.unpack('<hiiiif',head[:22])
            result['bts']={'sha256':sha(bts[0]),'bytes':bts[0].stat().st_size,'id':bid,'nz':nz,'ny':ny,'ntower':ntwr,'nt':nts,'dz_m':dz}
            tl=list((root/case).rglob('turbsim.log'))
            assert len(tl)==1 and 'TurbSim terminated normally' in tl[0].read_text(errors='replace')
        missing=[k for k in req if k.casefold() not in lookup]
        result['missing_required']=missing
        ids=[lookup[k.casefold()] for k in req if k.casefold() in lookup]
        np.savetxt(d/'operating_history.csv.gz',np.column_stack([t]+[v[:,i-1] for i in ids]),delimiter=',',header=','.join(['time_s']+[names[i]+' '+units[i] for i in ids]),comments='')
        for i in ids:
            x=v[:,i-1]
            all_summary.append([case,speed,kind,names[i],units[i],len(x),float(x.mean()),float(x.std(ddof=1)),float(x.min()),float(x.max())])
        result['operating_status']='PASS' if not missing else 'HOLD_MISSING_CHANNELS'
        nodes=sorted({key[1] for key in mapping})
        expected={(b,j,g.casefold()) for b in (1,2,3) for j in range(1,41) for g in groups}
        result['node_ids']=nodes
        result['missing_blade_channels']=[list(k) for k in sorted(expected-set(mapping))]
        result['unexpected_blade_channels']=[list(k) for k in sorted(set(mapping)-expected)]
        if set(mapping)==expected:
            arrays={g:np.stack([np.stack([v[:,mapping[b,j,g.casefold()]-1] for j in nodes],1) for b in (1,2,3)],1) for g in groups}
            np.savez_compressed(d/'blade_node_aero.npz',time_s=t,node=nodes,blade=[1,2,3],**arrays)
            with (d/'blade_statistics.csv').open('w',newline='') as h:
                w=csv.writer(h);w.writerow(['blade','node','quantity','native_unit','mean','std','min','max'])
                for b,j,g in sorted(mapping):
                    i=mapping[b,j,g];x=v[:,i-1]
                    w.writerow([b,j,names[i],units[i],x.mean(),x.std(ddof=1),x.min(),x.max()])
            result['blade_status']='PASS_1080_NATIVE'
        else:
            result['blade_status']='HOLD_NODE_COVERAGE'
        result['status']='NATIVE_OUTPUT_PASS' if result['operating_status']=='PASS' and result['blade_status']=='PASS_1080_NATIVE' else 'PARTIAL_NATIVE_OUTPUT'
        (d/'receipt.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
        print(case,result['status'],len(mapping),flush=True)
        if result['status']!='NATIVE_OUTPUT_PASS': failures.append(case)
    except Exception as e:
        import traceback
        (d/'error.txt').write_text(traceback.format_exc())
        print(case,repr(e),flush=True)
        failures.append(case)
with (out/'summary.csv').open('w',newline='') as h:
    w=csv.writer(h);w.writerow(['case','speed_m_s','wind_type','channel','unit','samples','mean','std','min','max']);w.writerows(all_summary)
(out/'validation.json').write_text(json.dumps({'cases':list(CASES),'failed_or_partial':failures,'solver_invoked':False,'FE_mapping':'HOLD'},indent=2))
print('RECOVERY_FAILURES',failures,flush=True)
sys.exit(bool(failures))
