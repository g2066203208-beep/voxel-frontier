"""Run TurbSim and OpenFAST on a new reference speed and source seed; preserve all original files.
Call as python run_new_wind.py existing_data_root new_data_root URef [model].
"""
from pathlib import Path as P
import shutil,struct,subprocess,os,sys,json,hashlib
out=P(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]))
from native import binaries,prep,modify,audit,hashfile
def run(source,newroot,speed,model='NTM'):
    assert speed in ('15','24') and model in ('NTM','1ETM')
    newroot.mkdir(parents=True,exist_ok=True)
    os.chdir(newroot)
    for f in [*('bin/alt_'+x for x in binaries),'sources/blade-aero/original-inputs.zip','sources/blade-aero/source_receipt.json']:
        dest=P(f)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():shutil.copyfile(source/f,dest)
        assert hashfile(dest)==hashfile(source/f)
        if f.startswith('bin/'):assert hashfile(dest)==binaries[dest.name[4:]][-1]
    key=f'native-full-{speed}-{model}'
    w=P(key);w.mkdir(exist_ok=True)
    case=w/'case';src=source/'sources/native'/('native-full-19.20214-'+model)/'case.inp'
    inp=w/'case.inp';bts=w/'case.bts'
    if not inp.exists():
        shutil.copyfile(src,inp)
        modify(inp,'URef',speed)
    assert src.read_text().replace('19.20214        URef',speed+'        URef')==inp.read_text()
    if not bts.exists():
        print('TurbSim',key,flush=True)
        with (w/'TurbSim.log').open('xb') as log:
            subprocess.run([str(P('bin/alt_TurbSim_x64.exe').resolve()),'case.inp'],cwd=w,stdout=log,stderr=subprocess.STDOUT,check=True)
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    with bts.open('rb') as f:
        hdr=f.read(70)
        typ,nz,ny,ntwr,nt=struct.unpack_from('<h4i',hdr)
        assert (typ,nz,ny,ntwr,nt)==(8,51,51,16,14000)
        n=struct.unpack_from('<i',hdr,66)[0]
        assert bts.stat().st_size==70+n+(51*51+16)*14000*6
    wind=dict(key=key,source_sha256=hashfile(src),input_sha256=hashfile(inp),bts_sha256=hashfile(bts),binary_sha256=binaries['TurbSim_x64.exe'][-1],URef_mps=float(speed),seed=20261124,model=model)
    (w/'wind.json').write_text(json.dumps(wind,indent=2))
    if not (w/'openfast.log').is_file():
        print('OpenFAST',key,flush=True)
        prep(key)
        os.link(bts,case/'new_wind.bts')
        with (w/'openfast.log').open('xb') as log:
            subprocess.run([str(P('bin/alt_openfast_x64.exe').resolve()),'DTU_10MW_RWT.fst'],cwd=case,stdout=log,stderr=subprocess.STDOUT,check=True)
    assert 'OpenFAST terminated normally' in (w/'openfast.log').read_text(errors='replace')
    audit(key)
if __name__=='__main__':
    run(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve(),*sys.argv[3:])
