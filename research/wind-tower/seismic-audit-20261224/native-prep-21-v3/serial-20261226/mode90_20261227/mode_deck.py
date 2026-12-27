"""Prepare an A100 mode-count test. Reversible diffs: eigenpair request and dynamic output."""
from pathlib import Path as P
import hashlib,json,re
def sha(b):return hashlib.sha256(b).hexdigest()
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
assert not P('run.inp').exists() and not P('run.odb').exists()
d=P('../operating_20261226')
b=(d/'run.inp').read_bytes()
assert sha(b)=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
old=re.search(rb'(?m)^\*Step, name=MODAL_30,.*\n\*Frequency,.*\n30,.*\n',b)[0]
new=old.replace(b'MODAL_30',b'MODAL_90').replace(b'\n30,',b'\n90,')
pat=rb'(?ms)^\*Output, field, op=NEW, frequency=50\n.*?(?=^\*End Step)'
a=re.findall(pat,b)
assert len(a)==3 and len(set(a))==1 and b.count(old)==1
o=a[0]
e=o.replace(b'*Node Output\nU\n',b'').replace(b'SET_RNA_RP\nV,A\n',b'SET_RNA_RP\nU,V,A\n')
e=e.replace(b'\nA\n',b'\nU,A\n')
assert e.count(b'\nU,A\n')==72
e=e.replace(b'SET_CSEG_ALL_ACTIVE',b'CSEG_31-1.SET_ALL').replace(b'SET_SSEG_ALL_ACTIVE',b'SSEG_01-1.SET_ALL').replace(b'FLANGE_SOLID-1.SET_ALL',b'PLATE_CHECK')
more=b''.join(b'*Node Output, nset='+s+b'\nU1,U3,A1,A3\n' for s in (b'R46_33_L',b'R46_33_U',b'R46_36_U'))
e=e.replace(b'*Output, history, frequency=10',more+b'*Output, history, frequency=10')
assert e.count(b'U1,U3,A1,A3')==4
x=b.replace(o,e).replace(old,new)
assert x.replace(new,old).replace(e,o)==b and x.count(e)==3 and x.count(b'*Modal Dynamic, CONTINUE=NO')==3
p={'source_sha256':sha(b),'new_sha256':sha(x),'old_modes':old.decode(),'new_modes':new.decode(),'steps':['E_D05','W_114','WE_114_D05'],'base_field_block':sha(o),'new_field_block':sha(e),'reverse_exact':True,'observation':'72 rings U,A; S01 C31 and tendon S,E; RF; flange 6 elements S; 48 points 0.05 s; 3x24 ring nodes and RNA RP 0.005 s U1, U3, A1, A3'}
P('scratch').mkdir(exist_ok=True)
with open('run.inp','xb') as f:f.write(x)
with open('mode_input.json','x') as f:json.dump(p,f,indent=2)
print(p['new_sha256'])