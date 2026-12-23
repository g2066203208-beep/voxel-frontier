"""Verify W100 byte for byte by reversing the archived W conversion in memory.
Usage: python -B recover100.py W_DIRECTORY FE21_DIRECTORY
Inputs are read-only. No reconstructed model is written. No analysis is run.
"""
from pathlib import Path
import hashlib
import json
import re
import sys

if not __debug__:
    raise RuntimeError('Assertions required')
W, fe = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
info = json.loads((here/'evidence.json').read_bytes())
def sha(b):
    return hashlib.sha256(b).hexdigest()
old = (W/'run.inp').read_bytes()
source = (fe/'A/run.inp').read_bytes()
assert sha(old) == info['W_input_sha256']
assert sha(source) == 'd861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd'
# Reverse the three sections in the original i9 build.py, then the duration.
body = old.decode().replace('\r','')
base = source.decode().replace('\r','')
patterns = [r'(?ims)^\*Part, name='+n+r'\s*\n.*?^\*End Part[^\n]*'
            for n in ('FLANGE_SOLID','PT_36X15P2')]
patterns += [r'(?ims)^\*Material, name=Q355_(?:FLANGE_PLATE_T100|AR_MACHINED_BLANK_T120)\s*\n.*?(?=^\*Material)']
for pattern in patterns:
    original, modified = re.findall(pattern,base), re.findall(pattern,body)
    assert len(original) == len(modified) == 1
    body = body.replace(modified[0],original[0])
time = '\n0.005,110.000\n'
assert body.count(time) == 1
body = body.replace(time,'\n0.005,600.0,1e-7,0.005\n')
raw = body.replace('\n','\r\n').encode('utf8')
actual = sha(raw)
assert actual == info['W100_input_sha256_from_source']
assert actual == json.loads((here.parent/'input/legacy_windows.json').read_bytes())['W100']['inp']
dyn = body.rsplit('*Step,',1)[1]
assert dyn.count(', GRAV, 9.81, 0., -1., 0.') == 1
lines = {str(i):s for i,s in enumerate(body.splitlines(),1) if
         s.startswith(('*Step, name=Gravity,','*Step, name=DYN_NTM_PILOT,','*Modal Dynamic',
                       '0.005,600.0,1e-7,0.005','*Dload, op=NEW',', GRAV,'))}
audit = dict(method='in_memory_reverse_conversion', direct_W100_download=False,
    W_input_sha256=sha(old), A_input_sha256=sha(source),
    W100_reconstructed_sha256=actual, W100_bytes=len(raw), line_endings='CRLF',
    matches_source_and_manifest=True, dynamic_gravity=True, W100_lines=lines)
(here/'W100.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8')
print(actual)
