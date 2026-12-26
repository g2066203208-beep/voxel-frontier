"""A100: one-at-a-time local change to initial tendon stress. Keep every load and history request."""
from pathlib import Path as P
from hashlib import sha256
import json
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
base=P('../stage1_synthesis_20261226/run.inp').read_bytes()
def sha(b):return sha256(b).hexdigest()
assert sha(base)=='c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50'
at=base.index(b'*Step, name=WE_114_D05,')
a=base.index(b'*Output, field, op=NEW',at);b=base.index(b'*Output, history, op=NEW',a)
fields=b"""*Output, field, op=NEW, frequency=50
*Node Output, nset=R46_36_U
U,A
*Node Output, nset=SET_RNA_RP
U,V,A
*Node Output, nset=CSEG_01-1.FACE_BOTTOM
RF
*Node Output, nset=PT_36X15P2-1.SET_PT_BOTTOM_GEOM
RF
*Element Output, elset=CSEG_31-1.SET_ALL, directions=YES
S,E
*Element Output, elset=SSEG_01-1.SET_ALL, directions=YES
S,E
*Element Output, elset=PT_36X15P2-1.SET_PT_ALL_ELEMS, directions=YES
S,E
*Element Output, elset=PLATE_CHECK, directions=YES
S
"""
mark=b'PT_36X15P2-1.SET_PT_ALL_ELEMS, 1.28e+09, 0., 0.,'
assert base.count(mark)==1 and base.index(mark)<at
data={'base_sha256':sha(base),'shared_dynamic_definition_sha256':sha(base[at:a]),'shared_history_tail_sha256':sha(base[b:]),'reduced_field_block':fields.decode(),'jobs':{}}
for name,scalar in [('P99',b'1.2672e+09'),('P101',b'1.2928e+09')]:
 repl=mark.replace(b'1.28e+09',scalar)
 inp=base[:a].replace(mark,repl)+fields+base[b:]
 assert inp.replace(repl,mark).replace(fields,base[a:b])==base
 assert inp[inp.index(b'*Step, name=WE_114_D05,'):inp.index(fields)]==base[at:a]
 folder=P(name);folder.mkdir(exist_ok=True); (folder/'scratch').mkdir(exist_ok=True)
 path=folder/'run.inp'
 assert not folder.is_symlink() and not path.is_symlink()
 if not path.exists():
  with path.open('xb') as f:f.write(inp)
 assert path.read_bytes()==inp
 data['jobs'][name]=dict(sha256=sha(inp),Pa=float(scalar))
print(data['jobs'])
with open('pt_input.json','x') as f:json.dump(data,f,indent=2)
