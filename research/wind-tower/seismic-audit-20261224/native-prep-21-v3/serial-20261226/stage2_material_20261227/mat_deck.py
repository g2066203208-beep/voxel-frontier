"""Reproduce prior N100 at the operating A100 geometry; change dynamic storage only."""
from pathlib import Path as P
from hashlib import sha256
import re,json
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists()
assert not P('run.inp').exists() and not P('run.odb').exists()
def sha(x):return sha256(x).hexdigest()
base=P('../operating_20261226/run.inp').read_bytes()
assert sha(base)=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
mat=b'Q355_FLANGE_PLATE_T100';new=b'Q420N_TEST_100'
assert base.count(mat)==2 and base.count(b' 3.15e+08,0.')==1
model=base.replace(mat,new).replace(b' 3.15e+08,0.',b' 3.60e+08,0.')
assert model.count(b'*Modal Dynamic, CONTINUE=NO')==3
oldset=b'4849,4992,6082,6114,6546,6756\n';es=oldset.rstrip()+b',6150,6576\n'
assert model.count(oldset)==1
prior=re.sub(rb'(?im)^\*Amplitude,.*\n[^*]*',b'',model.split(b'*Step, name=MODAL_30')[0]).replace(b'*Elset, elset=PLATE_CHECK, instance=FLANGE_SOLID-1\n'+oldset,b'')
assert sha(prior)=='25b69aa64aba40c5776bae9052ee2880a5f683c34e9b5250792adc914e5afcbd'
fields=b"""*Output, field, op=NEW, frequency=250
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
*Element Output, elset=FLANGE_SOLID-1.SET_ALL, directions=YES
S
"""
pat=rb'(?ms)^\*Output, field, op=NEW, frequency=50\n.*?(?=^\*Output, history, op=NEW)'
prev=re.findall(pat,model)
assert len(prev)==3 and len(set(prev))==1
deck=re.sub(pat,fields,model).replace(oldset,es)
back=deck.replace(es,oldset).replace(fields,prev[0])
assert back==model and back.replace(new,mat).replace(b' 3.60e+08,0.',b' 3.15e+08,0.')==base
record=dict(base_sha256=sha(base),input_sha256=sha(deck),prior_initial_normalized_sha256=sha(prior),before='Q355_FLANGE_PLATE_T100',after=new.decode(),nominal_plate_mm=100,fy_MPa=[315,360],only_other_changes='three dynamic field blocks and monitoring labels 6150,6576',common_steps=['E_D05','W_114','WE_114_D05'],extra_labels=[6150,6576],input_reversible=True)
P('scratch').mkdir(exist_ok=True)
with open('run.inp','xb') as f:f.write(deck)
with open('mat_input.json','x') as f:json.dump(record,f,indent=2)
print(sha(deck))
