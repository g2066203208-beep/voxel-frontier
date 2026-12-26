"""Construct one matched A100 transient triplet from checksummed local research decks."""
from pathlib import Path as P
import hashlib, csv, json, math
def sha(b): return hashlib.sha256(b).hexdigest()
assert __debug__ and P.cwd().drive.upper()=='D:' and not P('run.inp').exists()
p=P('../package')
e=(P('../NEW21_I8R_R05_A100')/'run.inp').read_bytes()
w=P('../../../W98/jobs/U11P4_NTM_HIST_A100/run.inp').read_bytes()
a=(p/'inputs/NEW21_I7D_D05.inc').read_bytes()
assert sha(w)=='c1f40fee02f8a5193bd72d5476888b30eaa5ceebb843a7ddbd36584fc8b8ee7d'
assert sha(e)=='7b8a8fc83fdaa936cc4eedb439afd2be47d4bcd53ba8641612ebb91b25ab1e9e'
assert sha(a)=='dc8572724c0dba8fe649eda0ef0fa66a6485afa4521765006f652c3764d5eed7'
def split(b):
 i=b.index(b'*Amplitude'); j=b.index(b'*Step, name=PT_BALANCE'); k=b.rindex(b'*Step, name=')
 l=b.index(b'*Restart,',k)
 return b[:i], b[i:j], b[j:k], b[k:l], b[l:]
m,aw,g,sw,out=split(w)
m1,ae,g1,se,out1=split(e)
assert m==m1 and g==g1 and sha(m+g)=='f20dcb42a3be510861cdaf20bddf62463a7a1e973747c183c33974f0249ab2fa'
assert out1==out.replace(b'field, op=NEW, frequency=10\n',b'field, op=NEW, frequency=50\n')
assert sw.count(b'*Cload, op=NEW')==aw.count(b'*Amplitude')==150
assert se.count(b'*Base Motion')==2
rows=[r for r in csv.DictReader((p/'modal_spectra630.csv').open()) if r['scenario']=='I7D']
T=max(float(r['period_s']) for r in rows)
d={r['record_id']:float(r['RotD50_global']) for r in rows if float(r['period_s'])==T}
target=float(next(r['target_Tminus1'] for r in rows if float(r['period_s'])==T))
print(T,d,target)
assert len(d)==7 and min(d,key=lambda k:abs(d[k]-target))=='D05'
delay=6000
shift=bytearray()
for axis,block in zip(('X','Z'),a.decode().split('*Amplitude')[1:],strict=True):
 lines=block.splitlines()
 assert lines[0]==', name=PE_'+axis+', time=STEP TIME' and len(lines)==21001 and float(lines[1].split(',')[1])==0
 shift.extend(('*Amplitude'+lines[0].replace('PE_','CE_')+'\n0.000,0.\n').encode())
 for n,row in enumerate(lines[1:]):
  t,v=row.split(',');assert t=='%.3f'%(n/200) and math.isfinite(float(v))
  shift.extend(('%.3f,%s\n'%((n+delay)/200,v)).encode())
ee=se.replace(b'E_NEW21_I8R_R05',b'E_D05').replace(b'0.005,149.995',b'0.005,104.995')
ww=sw.replace(b'W_U11P4_NTM_HIST',b'W_114').replace(b'0.005,599.950',b'0.005,134.995')
cc=ww.replace(b'W_114',b'WE_114_D05')+ee[ee.index(b'*Base Motion'):].replace(b'PE_',b'CE_')
assert b'0.005,104.995\n' in ee and b'0.005,134.995\n' in ww and cc.count(b'CE_')==2
deck=m+aw+a+shift+g+ee+out1+ww+out1+cc+out1
assert deck.count(b'*Modal Dynamic, CONTINUE=NO')==3 and deck.count(b'*Amplitude')==154
with P('run.inp').open('xb') as fp: fp.write(deck)
meta=dict(model_sha256=sha(m+g),wind_sha256=sha(w),original_eq_template_sha256=sha(e),ground_sha256=sha(a),delayed_sha256=sha(shift),output_sha256=sha(out1),run_sha256=sha(deck),T1_s=T,RotD50_I7D=d,target_Tminus1=target,steps=['E_D05','W_114','WE_114_D05'],end_s=[104.995,134.995,134.995],dt_s=.005,field_dt_s=.25,plate_history_dt_s=.05,shift_s=30,screen='HOLD_RESEARCH_CANDIDATE')
P('input_review.json').write_text(json.dumps(meta,indent=2)+'\n')
print(sha(deck))
