"""Check archived C, then reconstruct C100 in memory. No network or solver.
Usage: python -B verifyC.py C_DIRECTORY I9_BUILD_PY FE21_DIRECTORY
The sole output is C.json in this script's directory.
"""
from pathlib import Path
import hashlib
import json
import re
import sys
import numpy as np

if not __debug__:
    raise RuntimeError('Assertions required')
C, builder, fe = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
history = json.loads((here.parent/'input/legacy_windows.json').read_bytes())
info = dict(
    release_id=484239687, asset_id=900500697, archive_name='A52i9_C_20261218.zip',
    archive_sha256_from_manifest='48ed2d7be7b242aa83bbd34ffe9542fc92463c60788e39934f05a252a40c65ae',
    C_input_sha256='13e1e66803399617e7ba91c09c5719c16ebc1b889278ffb21126101938075841',
    C_dat_sha256='d160488e993e6e9c8c06fe319def24a900d9a2202fd2b750958a4d0483e450bf',
    C_source_sha256='5f4c9f1168412f0c516510260b9e608ca05d1246f025b8d35f5116f9fbe9d821',
    i9_build_commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a',
    i9_build_sha256='2627df839056f30ffd30476c5b966c81be2b8b1c79c52a156e6b7c770116e876',
    A_input_sha256='d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd')
def sha(b):
    return hashlib.sha256(b).hexdigest()
def checked(path,key):
    raw = path.read_bytes()
    assert sha(raw)==info[key],path.name
    return raw.decode('utf8').replace('\r','')
def norm(s):
    return sha('\n'.join(x.strip() for x in s.splitlines() if x.strip() and
                         not x.startswith('**')).encode())
def lines(s,take):
    data = s.splitlines()
    return {str(i):data[i-1].strip() for i in take}
def step(s,name):
    token = '*Step, name='+name+','
    assert s.count(token)==1
    return token+s.split(token,1)[1].split('*End Step',1)[0]

inp = checked(C/'run.inp','C_input_sha256')
dat = checked(C/'run.dat','C_dat_sha256')
source = json.loads(checked(C/'source.json','C_source_sha256'))
script = checked(builder,'i9_build_sha256')
base = checked(fe/'A/run.inp','A_input_sha256')
assert source['input_sha256']==info['C_input_sha256']==history['C']['inp']
assert source['original']==history['C100']['inp']
assert source['duration']==110 and source['dt']==.005
assert 'ALL LOADS ARE DEFINED AS CHANGE IN LOAD TO THE REFERENCE STATE' in dat.split('M O D A L   D Y N A M I C')[-1]

# Reverse exactly the three substitutions and the step duration in i9/build.py.
body = inp
patterns = [r'(?ims)^\*Part, name='+n+r'\s*\n.*?^\*End Part[^\n]*'
            for n in ('FLANGE_SOLID','PT_36X15P2')]
patterns += [r'(?ims)^\*Material, name=Q355_(?:FLANGE_PLATE_T100|AR_MACHINED_BLANK_T120)\s*\n.*?(?=^\*Material)']
for pat in patterns:
    original, modified = re.findall(pat,base), re.findall(pat,body)
    assert len(original)==len(modified)==1
    body = body.replace(modified[0],original[0])
assert body.count('\n0.005,110.000\n')==1
body = body.replace('\n0.005,110.000\n','\n0.005,600.000\n')
raw = body.replace('\n','\r\n').encode('utf8')
assert sha(raw)==source['original']==history['C100']['inp']
info.update(C100_direct_download=False, C100_line_endings='CRLF', C100_bytes=len(raw),
            C100_reconstructed_sha256=sha(raw), matches_source_and_manifest=True,
            i9_build_lines=lines(script,[12,14,15,16,17]),
            C_dat_lines=lines(dat,[4494,4500,4501,4503,4504]))

for tag,s,period in [('C',inp,110),('C100',body,600)]:
    g = step(s,'Gravity')
    dyn = step(s,'R4_WIND600_EQ04')
    assert f'*Modal Dynamic\n0.005,{period}.000\n' in dyn
    assert g.count(', GRAV, 9.81, 0., -1., 0.')==1
    assert dyn.count('*Dload, op=NEW')==2
    assert dyn.count(', GRAV, 9.81, 0., -1., 0.')==1
    cards = re.findall(r'(?im)^\*Cload, op=NEW, amplitude=(.+)\n([^*]+)',dyn)
    assert len(cards)==len(set(key for key,_ in cards))==150
    mapping = norm('\n'.join(key+'\n'+rows for key,rows in cards))
    assert mapping=='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
    assert dyn.count('*Base Motion,')==2
    for axis,dof in [('X',1),('Z',3)]:
        assert f'*Base Motion, dof={dof}, type=ACCELERATION, amplitude=EQ04_{axis}' in dyn
        tab = s.split('*Amplitude, name=EQ04_'+axis+', time=STEP TIME\n')[1].split('*')[0]
        values = np.fromstring(tab.strip().replace('\n',','),sep=',').reshape(-1,2)
        assert values.shape==(16002,2)
        assert np.allclose(values[:,0],np.r_[0.,30.+np.arange(16000)*.005,600.],atol=1.e-9,rtol=0)
        assert values[0,1]==values[1,1]==values[-2,1]==values[-1,1]==0
        assert np.max(abs(values[:,1]))>0
    info[tag] = dict(step='R4_WIND600_EQ04', duration_s=period, dynamic_gravity=True,
        dynamic_GRAV_data_lines=1, wind_cloads=len(cards), wind_mapping_sha256=mapping,
        EQ04_axes=['X','Z'], EQ04_record_time_s=[30.,109.995], EQ04_samples_per_axis=16000,
        input_lines=lines(s,[511374,515376,519548,519556,519557,519703,519705,519706,
                             520158,520159,520163,520165,520166,520231,520232]))
(here/'C.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n',encoding='utf8')
print(info['C100_reconstructed_sha256'])
