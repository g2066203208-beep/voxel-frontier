"""Orthogonal 90-mode transfer functions. No wind and no earthquake record in this job."""
import json,hashlib,re
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('../PAUSE_EQ').exists() and not P('run.inp').exists() and not P('run.odb').exists()
p=P('../stage1_20261226')
b=(p/'run.inp').read_bytes()
assert sha(b)==json.loads((p/'pulse_manifest.json').read_text())['pulse_deck_sha256']=='0b2392aa0f1aa7ca934fdbbb252fe6dfbbdd36b43642ab7e57a17189808810ba'
oper=P('../mode90_20261227/run.inp').read_bytes()
assert sha(oper)==json.loads(P('../mode90_20261227/mode_input.json').read_text())['new_sha256']
old=re.search(rb'(?m)^\*Step, name=MODAL_30,.*\n\*Frequency,.*\n30,.*\n',b)[0]
new=old.replace(b'MODAL_30',b'MODAL_90').replace(b'\n30,',b'\n90,')
assert new in oper
m=b.replace(old,new)
key=b'*Output, field\n*Node Output\nU\n** R57'
k2=key.replace(b'** R57',b''.join(b'*Element Output, elset=MON_%d, directions=YES\nS\n'%j for j in range(3))+b'** R57')
assert m.count(key)==1
m=m.replace(key,k2)
hs=b''.join(b'*Element Output, elset=MON_%d\nS11,S22,S33,S12,S13,S23\n'%j for j in range(3))
he=b'*Modal Output\nGU, GA\n*Output, history, frequency=10\n*Element Output, elset=PLATE_CHECK\nS11,S22,S33,S12,S13,S23\n'
assert m.count(hs)==2 and b'elset=PLATE_CHECK,' in m
x=m.replace(hs,he)
assert x.replace(new,old).replace(k2,key).replace(he,hs)==b
def static(s):return s[s.index(b'*Step, name=PT_BALANCE'):s.index(b'*Step, name=MODAL_90')]
assert static(x)==static(oper)
assert x.count(b'*Modal Dynamic, CONTINUE=NO')==2 and x.count(b'0.005,240.')==2
meta={'source_sha256':sha(b),'new_sha256':sha(x),'reverse_exact':True,'same_initial_steps_as_mode90':sha(static(x)),'dt_s':0.005,'peak_mps2':100,'end_s':240,'directions':['X','Z'],'steps':['PULSE_X','PULSE_Z'],'modal_history':['GU','GA'],'purpose':'Numerical transfer only. Motion sampled at dt, zero after 2dt. No physical event.'}
P('scratch').mkdir(exist_ok=True)
with open('run.inp','xb') as f:f.write(x)
with open('basis_input.json','x') as f:json.dump(meta,f,indent=2)
print(sha(x))