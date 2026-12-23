"""Locked, prescribed geometry parked-rotor loads, OpenFAST v3.5.3.
Call python -B parked/run.py <restored 24 m/s OpenFAST parent> <new working directory> [--pilot].
Only read the pinned parent. Tower drag is integrated separately in reduce.py.
"""
import re,sys,json,shutil,os,subprocess,hashlib,csv
from pathlib import Path
out=Path(__file__).resolve().parent
old=Path(sys.argv[1]).resolve()
root=Path(sys.argv[2]).resolve()
assert old!=root and not root.is_relative_to(old)
if os.name=='nt':assert root.drive=='D:'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
exe=old/'bin/alt_openfast_x64.exe'
assert sha(exe)=='0cc8147fdda188365b8eacda8a831e74fafef59440d71185d66c3272af9e176a'
src=old/'native-full-24-NTM/case'
fst='DTU_10MW_RWT.fst'
ed='DTU_10MW_RWT_ElastoDyn.dat'
iw='DTU_10MW_InflowWind.dat'
ad='Rotor/DTU_10MW_RWT_AeroDyn15.dat'
for file,expected in json.loads((src.parent/'input.json').read_bytes())['inputs'].items():
    assert sha(src/file)==expected,file
def edit(s,key,x):
    pat=r'(?m)^(\s*)(\S+)([ \t]+'+re.escape(key)+r'(?=[ \t]|$)[^\r\n]*)'
    s,k=re.subn(pat,lambda m:m.group(1)+str(x)+m.group(3),s)
    assert k==1,(key,k)
    return s
def single(v,ex,psi,az):
    yi='%+03d'%psi if int(psi)==psi else ('%+04.1f'%psi).replace('.','p')
    tag='U%02d_p%02d_y%s_a%03d'%(v,round(ex*100),yi,az) + ('_still' if v==0 else '')
    folder=root/tag
    proof=out/'raw'/tag
    if (proof/'verified.json').exists():
        z=json.loads((proof/'verified.json').read_bytes())
        for f,h in z['outputs'].items():assert sha(proof/f)==h
        for f,h in z['inputs'].items():assert sha(folder/f)==h
        return
    folder.mkdir(parents=True,exist_ok=False)
    inputs={}
    for file in src.rglob('*'):
        if file.is_file() and file.suffix.lower() in ['.fst','.dat'] and 'Control' not in file.parts:
            rel=file.relative_to(src).as_posix();dest=folder/rel
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(file,dest)
            inputs[rel]=sha(file)
    settings={fst:{'TMax':0.25,'TStart':0,'OutFileFmt':1,'OutFmt':'"ES22.12E3"','CompServo':0},
        ed:{'GenDOF':'False','DrTrDOF':'False','RotSpeed':0,'BlPitch(1)':90,'BlPitch(2)':90,'BlPitch(3)':90,
            'Azimuth':az,'NacYaw':psi,**{x:'False' for x in ['FlapDOF1','FlapDOF2','EdgeDOF','TwFADOF1','TwFADOF2','TwSSDOF1','TwSSDOF2']}},
        iw:{'WindType':1,'HWindSpeed':v,'RefHt':161.368806,'PLexp':ex},
        ad:{'WakeMod':0,'AFAeroMod':1,'TwrAero':'False'}}
    if v==0:
        settings[fst].update(CompAero=0,CompInflow=0)
        settings[iw].pop('HWindSpeed')
    for fn,c in settings.items():
        file=folder/fn
        s=file.read_text('utf-8-sig')
        for k,x in c.items():s=edit(s,k,x)
        if fn==ad:
            s=s[:s.index('"RtAeroCp"')]+''.join('"RtAero'+x+a+'"\n' for a in 'ih' for x in ('Fx','Fy','Fz','Mx','My','Mz'))+'END\n---------------------- NODE OUTPUTS --------------------------------------------\n0 BldNd_BladesOut\n0 BldNd_BlOutNd\nOutList\nEND\n'
        if fn==ed:
            s=s[:s.index('"TipDxc1"')]+''.join('"'+z+'"\n' for z in ('RotSpeed','BldPitch1','BldPitch2','BldPitch3','Azimuth','NacYaw','TwrBsFxt','TwrBsFyt','TwrBsMxt','TwrBsMyt'))+'END\n'
        file.write_text(s,'utf8')
    log=folder/'openfast.log'
    with log.open('xb') as fp:
        proc=subprocess.run([str(exe),fst],cwd=folder,stdout=fp,stderr=subprocess.STDOUT,timeout=90)
    txt=log.read_text(errors='replace')
    if proc.returncode or 'OpenFAST terminated normally' not in txt:raise RuntimeError(txt[-1400:])
    raw=folder/'DTU_10MW_RWT.out'
    lines=raw.read_text(errors='replace').splitlines()
    header=next(j for j,vv in enumerate(lines) if vv.split()[:1]==['Time'])
    names=lines[header].split()
    series=[dict(zip(names,map(float,l.split()))) for l in lines[header+2:] if l.strip()]
    assert len(series)==6 and all(len(q)==len(names)and abs(q['Time']-i*.05)<1.e-7 for i,q in enumerate(series))
    for key,val in [('Wind1VelX',v),('RotSpeed',0),('BldPitch1',90),('BldPitch2',90),('BldPitch3',90),('NacYaw',psi),('Azimuth',az)]:
        if not v and key=='Wind1VelX':continue
        assert max(abs(q[key]-val)for q in series)<.001,(key,val,series[-1][key])
    proof.mkdir(parents=True,exist_ok=False)
    for obj in (log,raw):shutil.copyfile(obj,proof/obj.name)
    z=dict(tag=tag,U_mps=v,exp=ex,yaw_deg=psi,azimuth_deg=az,settings=settings,source=inputs,binary_sha256=sha(exe),
           inputs={s:sha(folder/s) for s in inputs},outputs={s.name:sha(s) for s in (log,raw)})
    (proof/'verified.json').write_text(json.dumps(z,indent=2)+'\n','utf8')
    print(tag,'ok',flush=True)
single(25,.11,0,0)
if '--pilot' not in sys.argv:
    for psi in (-15,0,15):
        for az in (0,30,60,90):
            for v in (25,56,70,0): single(v,.11,psi,az)
    for v in (24,25):single(v,0.,0,0)
    for psi in (-7.5,7.5,-22.5,22.5,-30,30):
        for az in (0,30,60,90):
            for v in ((25,56,70,0) if abs(psi)<15 else (56,0)):single(v,.11,psi,az)
