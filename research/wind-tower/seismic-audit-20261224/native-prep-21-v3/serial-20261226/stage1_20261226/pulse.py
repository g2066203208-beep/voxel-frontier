"""Construct two independent discrete unit responses; no new earthquake records."""
import json,hashlib,re
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
refs=[]
for d in sorted(P('..').glob('NEW21_I8R_R0?_A100')):
 b=(d/'run.inp').read_bytes()
 assert sha(b)==json.loads((d/'pilot_results.json').read_text())['inp_sha256']
 t=b.decode('ascii').replace('\r\n','\n')
 h=t[:t.index('*Amplitude, name=PE_X')]
 base=t[t.index('*Step, name=PT_BALANCE'):t.index('*Step, name=E_NEW21')]
 refs.append((sha(h.encode()),sha(base.encode())))
assert len(refs)==7 and len(set(refs))==1,refs
assert '30, , , , ,' in base and h.count('*End Assembly')==1
sets={'CSEG_31-1':[294,342,276,168,306,336,162],'SSEG_01-1':[18,34,10,70,22,2],'FLANGE_SOLID-1':[4849,4992,6082,6114,6546,6756,4884,6541]}
s=''
for i,(inst,ids) in enumerate(sets.items()):
 assert re.search(r'^\*Instance, name='+inst+',',h,re.I|re.M),inst
 s+=f'*Elset, elset=MON_{i}, instance={inst}\n'+','.join(map(str,ids))+'\n'
h=h.replace('*End Assembly',s+'*End Assembly')
for nm,v in [('PE_X',100),('PE_Z',0)]:
 h+=f'*Amplitude, name={nm}, time=STEP TIME\n0.,0.,0.005,{v}.,0.010,0.,240.,0.\n'
h+=base
for axis,a,b in [('X','PE_X','PE_Z'),('Z','PE_Z','PE_X')]:
 h+=f'''*Step, name=PULSE_{axis}, perturbation
Independent triangular basis. Zero start; unit sample 100 m/s2 at 0.005 s.
*Modal Dynamic, CONTINUE=NO
0.005,240.
*Base Motion, dof=1, type=ACCELERATION, amplitude={a}
*Base Motion, dof=3, type=ACCELERATION, amplitude={b}
*Restart, write, frequency=0
*Output, field, op=NEW, frequency=48000
*Node Output, nset=SET_RNA_RP
U,A
*Output, history, op=NEW, frequency=1
*Node Output, nset=SET_RNA_RP
U1,U3,A1,A3
'''
 for i in range(3):h+=f'*Element Output, elset=MON_{i}\nS11,S22,S33,S12,S13,S23\n'
 h+='*End Step\n'
if P('run.inp').exists(): assert P('run.inp').read_bytes()==h.encode()
else:P('run.inp').write_bytes(h.encode())
meta=dict(authority='research diagnostic only; linear pulse basis, not a hazard scenario',prefix_sha256=refs[0][0],balance_gravity_modes_sha256=refs[0][1],identical_cases=7,pulse_deck_sha256=sha(h.encode()),sets=sets,dt=0.005,peak_mps2=100,zero_after_s=.010,independent_steps=['PULSE_X','PULSE_Z'])
P('pulse_manifest.json').write_text(json.dumps(meta,indent=2))
print(sha(h.encode()))