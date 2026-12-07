"""Generate a seeded NTM field and run the version-locked 158 m OpenFAST model."""
import argparse, csv, hashlib, json, os, re, shutil, subprocess, zipfile, time
from pathlib import Path
import numpy as np

P=argparse.ArgumentParser()
P.add_argument('--speed',type=float,required=True,choices=[9.343881])
P.add_argument('--seed-index',type=int,required=True,choices=[1])
a=P.parse_args()
root=Path.cwd()
pub=root/'public/thesis-studio/wind-figures'
seed=[104729,130363,155921,181081,206369,231701][a.seed_index-1]
out=root/'wind-result'
out.mkdir()
case=out/'case'
case.mkdir()
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def patch(p,key,value):
    s=p.read_text(encoding='utf-8-sig')
    pat=r'(?m)^([ \t]*)(?:"[^"\r\n]*"|[^ \t\r\n]+)([ \t]+'+re.escape(key)+r'(?=[ \t]|$)[^\r\n]*)'
    s,n=re.subn(pat,lambda m:m[1]+str(value)+m[2],s)
    if n!=1: raise RuntimeError(f'{p.name}: {key}: {n} matches')
    p.write_text(s, encoding='utf-8')
def run(exe, arg, log, marker):
    with log.open('wb') as f:
        p=subprocess.run([str(exe),arg],cwd=case,stdout=f,stderr=subprocess.STDOUT,timeout=10500)
    s=log.read_text(errors='replace')
    print(s[-4500:],flush=True)
    if p.returncode or marker.lower() not in s.lower():
        raise RuntimeError(f'{exe.name} did not exit normally: {p.returncode}')
def read_outb(p):
    f=p.open('rb')
    def rd(t,n=1):
        x=np.fromfile(f,dtype=t,count=n)
        if len(x)!=n: raise ValueError('Truncated OUTB')
        return x
    k=int(rd('<i2')[0])
    if k not in (2,4): raise ValueError(f'Unsupported OUTB file ID {k}')
    width=int(rd('<i2')[0]) if k==4 else 10
    n,nt=rd('<i4',2)
    t0,dt=rd('<f8',2)
    scales=rd('<f4',n).astype(float)
    offsets=rd('<f4',n).astype(float)
    f.seek(int(rd('<i4')[0]),1)
    def strings():
        b=f.read((n+1)*width)
        if len(b)!=(n+1)*width: raise ValueError('Truncated OUTB channel header')
        return [b[i*width:(i+1)*width].decode('ascii').strip() for i in range(n+1)]
    cols,units=strings(),strings()
    vals=rd('<i2',nt*n).reshape(nt,n)
    f.close()
    return t0+dt*np.arange(nt),cols,units,vals,scales,offsets

def fix_model_paths(fst):
    """Point the legacy ../Rotor references at Rotor in the extracted archive."""
    def check(owner,key):
        m=re.search(r'(?m)^\s*"([^"\r\n]+)"[ \t]+'+re.escape(key)+r'(?=[ \t]|$)',owner.read_text(encoding='utf-8-sig'))
        if not m: raise ValueError(f'{owner.name}: no path for {key}')
        value=m[1].replace(chr(92),'/')
        target=(owner.parent/value).resolve()
        if not target.is_relative_to(case.resolve()) or not target.is_file():
            raise FileNotFoundError(f'{owner.name}: {key} => {target}')
        return target
    patch(fst,'AeroFile','"Rotor/DTU_10MW_RWT_AeroDyn15.dat"')
    ed=check(fst,'EDFile')
    for i in range(1,4):
        key=f'BldFile({i})'
        patch(ed,key,'"Rotor/DTU_10MW_ElastoDyn_Blades.dat"')
        check(ed,key)
    check(ed,'TwrFile')
    aero=check(fst,'AeroFile')
    for i in range(1,4): check(aero,f'ADBlFile({i})')
    for value in re.findall(r'(?m)^\s*"(Airfoils/[^"]+)"',aero.read_text(encoding='utf-8-sig')):
        target=aero.parent/value
        # The original cylinder input differs only in letter case (Windows runner).
        if not target.is_file() and not any(x.is_file() and x.name.casefold()==target.name.casefold() for x in target.parent.glob('*')):
            raise FileNotFoundError(value)
    check(fst,'InflowFile')
    servo=check(fst,'ServoFile')
    check(servo,'DLL_FileName')
    check(servo,'DLL_InFile')
    return ed

channels12=['RtAero'+q+frame for frame in 'hi' for q in ('Fx','Fy','Fz','Mx','My','Mz')]

def main():
    with zipfile.ZipFile(pub/'blade-aero/original-inputs.zip') as z:
        for member in z.namelist():
            target=(case/member).resolve()
            if not target.is_relative_to(case.resolve()): raise ValueError(member)
        z.extractall(case)
    template=pub/'native/native-full-9.343881-NTM/case.inp'
    wind_in=case/'new_wind.inp'
    shutil.copyfile(template,wind_in)
    for k,v in {'URef':a.speed,'RandSeed1':seed,'AnalysisTime':800}.items(): patch(wind_in,k,v)
    exe=root/'bin'/'openfast_x64.exe'
    turb=root/'bin'/'TurbSim_x64.exe'
    dll=root/'bin'/'libdiscon.dll'
    srv=case/'Control'/'DTU_10MW_RWT_ServoDyn.dat'
    shutil.copyfile(dll,case/'Control/libdiscon.dll')
    fst=case/'DTU_10MW_RWT.fst'
    ifw=case/'DTU_10MW_InflowWind.dat'
    for k,v in {'TMax':700,'TStart':100,'DT_Out':0.05,'OutFileFmt':2}.items(): patch(fst,k,v)
    for k,v in {'WindType':3,'FileName_BTS':'"new_wind.bts"'}.items(): patch(ifw,k,v)
    patch(srv,'DLL_FileName','"libdiscon.dll"')
    ed=fix_model_paths(fst)
    aero=case/'Rotor'/'DTU_10MW_RWT_AeroDyn15.dat'
    patch(aero,'TwrAero','False')
    text=aero.read_text(encoding='utf-8-sig')
    outlist, count=re.subn(r'(?m)^END(?= of input file)',lambda m: ''.join('"'+k+'"\n' for k in channels12)+'END', text)
    if count!=1: raise ValueError('Could not identify the AeroDyn legacy OutList')
    aero.write_text(outlist,encoding='utf-8')
    shutil.copyfile(aero,out/'AeroDyn_used.dat')
    timing={}
    started=time.monotonic()
    receipt={'state':'STARTED','wind_type':'NTM','reference_hub_speed_mps':a.speed,'seed_index':a.seed_index,'seed':seed,'retained_seconds':[100,700],'windfield_seconds':800,'openfast_seconds':700,'controller':'ROSCO v2.6.0 replacement; historical DLL byte match not asserted','reference_input_zip_sha256':digest(pub/'blade-aero/original-inputs.zip'),'wind_input_sha256':digest(wind_in),'openfast_sha256':digest(exe),'turbsim_sha256':digest(turb),'controller_sha256':digest(dll)}
    def save():
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    for p in (wind_in,fst,ifw,srv,ed): shutil.copyfile(p,out/p.name)
    save()
    run(turb,wind_in.name,out/'turbsim.log','TurbSim terminated normally')
    timing['TurbSim_s']=time.monotonic()-started
    bts=case/'new_wind.bts'
    receipt.update(state='WIND_FIELD_OK',timing=timing,bts_sha256=digest(bts),bts_bytes=bts.stat().st_size)
    save()
    started=time.monotonic()
    run(exe,fst.name,out/'openfast.log','OpenFAST terminated normally')
    timing['OpenFAST_s']=time.monotonic()-started
    receipt.update(state='OPENFAST_FINISHED',timing=timing)
    save()
    raw=case/'DTU_10MW_RWT.outb'
    t,names,units,p,scale,offset=read_outb(raw)
    if len(t)!=12001 or abs(t[0]-100)>1e-6 or abs(t[-1]-700)>1e-6 or not np.allclose(np.diff(t),.05):
        raise ValueError(f'Unexpected output window: {len(t)}, {t[0]}, {t[-1]}')

    inds=[names.index(c)-1 for c in channels12]
    if [units[i+1] for i in inds]!=(['(N)']*3+['(N-m)']*3)*2: raise ValueError('AeroDyn units mismatch')
    vals=(p[:,inds]-offset[inds])/scale[inds]
    assert np.isfinite(vals).all()
    for j,extra in [(0,2.),(3,30.)]:
        eps=np.linalg.norm(.5/np.abs(scale[inds[j:j+3]]))+np.linalg.norm(.5/np.abs(scale[inds[6+j:9+j]]))
        assert np.max(np.abs(np.linalg.norm(vals[:,j:j+3],axis=1)-np.linalg.norm(vals[:,6+j:9+j],axis=1)))<=eps+extra
    shutil.copyfile(raw,out/raw.name)
    # Move the complete source to the artifact directory; converter reads the same bytes.
    target=out/'new_wind.bts'
    bts.replace(target)
    np.savetxt(out/'openfast_aero_wrench.csv',np.column_stack([t,vals]),delimiter=',',fmt='%.12g',header='time_s,'+','.join(channels12),comments='')
    started=time.monotonic()
    from convert_to_r57 import convert
    convert(target,t,vals[:,6:],root/'fe_sources',out)
    timing['Abaqus_input_conversion_s']=time.monotonic()-started
    receipt.update(state='R57_WIND_INPUT_STATIC_PASS',historical_identifier='U09p343881_NTM_S01',new_wind_realization=True,
                   TwrAero=False,timing=timing,outb_sha256=digest(raw),samples=len(t),abaqus_solver_run=False)
    save()
    print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':main()
