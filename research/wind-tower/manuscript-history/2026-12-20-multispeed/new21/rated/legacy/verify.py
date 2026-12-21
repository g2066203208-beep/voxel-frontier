"""Read the archived W files, original i9 build.py and rated restart decks.
Usage: python -B verify.py W_DIRECTORY I9_BUILD_PY FE21_DIRECTORY
Writes only evidence.json next to this script. No Abaqus job and no network.
"""
from pathlib import Path
import hashlib
import json
import re
import sys
import numpy as np

W, builder, fe = map(Path, sys.argv[1:])
HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Assertions required')

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def checked(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected, path.name
    return raw.decode('utf-8').replace('\r', '')

def norm(s):
    return digest('\n'.join(x.strip() for x in s.splitlines() if x.strip() and
                            not x.startswith('**')).encode())

def extract(s, *indices):
    lines = s.splitlines()
    return {str(i):lines[i-1].strip() for i in indices}

def step(s, name):
    item = '*Step, name='+name+','
    assert s.count(item) == 1
    return item+s.split(item,1)[1].split('*End Step',1)[0]

def cloads(s):
    cards = re.findall(r'(?im)^\*Cload, op=NEW, amplitude=(.+)\n([^*]+)',s)
    assert len(cards) == len(set(key for key,_ in cards)) == 150
    return norm('\n'.join(key.removeprefix('V11_')+'\n'+rows for key,rows in cards))

def wind(s, prefix, count):
    out = {}
    for m in re.finditer(r'(?m)^\*Amplitude, name='+prefix+r'(R(?:46|55)_\w+), time=STEP TIME\n([^*]+)',s):
        key = m[1]
        data = np.fromstring(m[2].strip().replace('\n',','),sep=',').reshape(-1,2)
        assert len(data)==count and np.isfinite(data).all() and key not in out
        assert np.max(abs(data[:,0]-np.arange(count)*.05)) < 1.e-10 and data[0,1]==0
        out[key] = data[:,1]
    assert len(out)==150
    return out

evidence = dict(
    asset_id=900490321,
    release_id=484239687,
    archive_name='A52i9_W_20261218.zip',
    archive_sha256_from_manifest='2ff83c29e31751d596dd702b1b51d2f70a5fdd4ded1c67d1024b5fc22a75c4ce',
    W_input_sha256='c962e4b787bec7d4a3b0bfd87f1ba6bae009f7b8939bde80a1717b473515224b',
    W_dat_sha256='71cf9d3b6e3fd2216668e9e7b22964bf22e19a86430a29d723fbdd2f2f276771',
    W_source_sha256='abc7d3a30a406641af8711a8cdce5269a4235064a0264801ec7cf80d6efb7b38',
    i9_build_commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a',
    i9_build_sha256='2627df839056f30ffd30476c5b966c81be2b8b1c79c52a156e6b7c770116e876',
    R120_input_sha256='d96f434b43ad39925df4ee07034faa0522db0642c921ac7e4163ae4c4d97c3ab',
    R_C11_input_sha256='ea8a559f04a203d9504c549f59af99ed01cd839a1b5951b03ee622aea1a7e91c',
    parent_A120_sha256='1487db866106b62d027538055bc8961c110e8c447276d5a35e5eda4d4684a2c0')
legacy = checked(W/'run.inp',evidence['W_input_sha256'])
dat = checked(W/'run.dat',evidence['W_dat_sha256'])
source = json.loads(checked(W/'source.json',evidence['W_source_sha256']))
oldbuild = checked(builder,evidence['i9_build_sha256'])
rated = checked(fe/'R120/cont.inp',evidence['R120_input_sha256'])
short = checked(fe/'R/cont.inp',evidence['R_C11_input_sha256'])
parent = checked(fe/'A120/run.inp',evidence['parent_A120_sha256'])
assert source['input_sha256']==evidence['W_input_sha256']
assert source['original']=='66eef2b542e745ea593fbe7d6771911d60f62ebde5a34e42a4c4f09675f48bbb'
assert digest((fe/'R/savedF/cont.inp').read_bytes())==evidence['R120_input_sha256']
before, after = rated.split('*Step, name=F11,')
assert short==before+'*Step, name=C11,'+after.split('*Step, name=C11,')[1]
assert '*Restart, read, step=2' in before
old = step(legacy,'DYN_NTM_PILOT')
new = [step(rated,c) for c in ['F11','C11']]
pre = legacy.rsplit('*Step,',1)[0]
assert norm(pre)=='04e8323c79bd6cf07f8f1d8a75bc0d464d6f338e27514f9395032eba7c26ea39'
def without_amplitudes(s):
    return re.sub(r'(?im)^\*Amplitude, name=.*\n[^*]+','',s)
clean = without_amplitudes(parent.split('*Step, name=E07,')[0])
clean = clean.replace('*Elset, elset=PLATE_CHECK, instance=FLANGE_SOLID-1\n4849,4992,6082,6114,6546,6756\n','')
assert norm(clean)==norm(without_amplitudes(pre))
grav = ', GRAV, 9.81, 0., -1., 0.'
assert grav in step(legacy,'Gravity') and grav in step(parent,'Gravity')
assert old.count(grav)==1 and old.count('*Dload, op=NEW')==2
assert 'ALL LOADS ARE DEFINED AS CHANGE IN LOAD TO THE REFERENCE STATE' in dat.split('M O D A L   D Y N A M I C')[-1]
assert all('*Dload' not in item and 'GRAV' not in item and item.count('*Base Motion,')==2 for item in new)
assert all(cloads(item)==cloads(old) for item in new)
assert cloads(old)=='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
ref = wind(legacy,'',12000)
current = wind(rated,'V11_',5581)
assert set(ref)==set(current)
dif = {key:np.max(abs(ref[key][:5581]-v)) for key,v in current.items()}
diff = max(dif[key]/np.max(abs(v)) for key,v in current.items())
assert diff<1.e-10
evidence.update(
    W100_input_sha256_from_source=source['original'],
    pre_dynamic_hash_including_wind=norm(pre),
    common_structure_no_amp_no_added_probe=norm(clean),
    common_cload_mapping=cloads(old),
    common_wind_channels=len(ref), compared_pairs=len(ref)*5581,
    wind_max_normalized_deviation=float(diff),
    legacy_dynamic_gravity=True, rated_dynamic_gravity=False,
    W_input_lines=extract(legacy,511544,511552,511553,511699,511701,511702,512154,512155,512159,512161,512162,512167),
    W_dat_lines=extract(dat,4495,4500,4501,4502,4504,4505),
    i9_build_lines=extract(oldbuild,12,13,14,15,16,17),
    rated_lines=extract(rated,3,936925,936927,936928,937227,937228,937229,937230,937267,937269,937270,937569,937570,937571,937572))
(HERE/'evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(norm(clean),cloads(old),diff)
