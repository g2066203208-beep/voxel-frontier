"""Output-only adaptation of a previously checked but unsolved wind input."""
from pathlib import Path as P
import hashlib,json,re,sys
assert __debug__ and P.cwd().name=='phase1_final_20261227'
W=P('D:/WT52/W98');key=sys.argv[1]
assert key in ['U25_1ETM_S06_A100','U25_NTM_S06_A100']
case=key[:-5]
import csv
row,=[r for r in csv.DictReader(P('cases48.csv').open(encoding='utf-8-sig')) if r['case_id']==key]
assert row['status']=='DC_ONLY'
assert not (W/'screen'/key/'production.log').exists()
old=W/'jobs'/key
new=W/'phase1_match'/key
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def save(f,data):
 if f.exists():assert f.read_bytes()==data,str(f)
 else:
  with f.open('xb') as h:h.write(data)
assert not any((old/x).exists() for x in ('run.odb','run.lck','run.sta','run.msg','verified','production.log'))
j=js(old/'job.json')
src=(old/'run.inp').read_bytes()
assert sha(src)==j['deck_sha256']==js(old/'native.json')['sha']==row['original_dc_sha256']
assert sha((W/'17735565958'/'inputs'/(case+'.npz')).read_bytes())==j['source_input_sha256']
assert js(old/'native.json')['errors']==0 and j['source_input_sha256'] in (W/'17735565958'/'wind_screen.csv').read_text()
assert b'0.005,599.950\n' in src and src.count(b'*Cload, op=NEW, amplitude=')==150
ss=src.index(b'*Step, name=MODAL_30')
tt=src.index(('*Step, name=W_'+case+', perturbation').encode())
v='*Output, field, op=NEW, frequency=10\n'
w='*Output, field, op=NEW, frequency=100\n'
i=src.index(v.encode(),tt)
j1=src.index(b'*Output, history',i)
f=src[i:j1].decode('ascii')
element=f[f.index('*Element Output, elset=SET_CSEG_ALL_ACTIVE'):]
assert element.count('*Element Output')==4
supports=f[f.index('*Node Output, nset=CSEG_01-1.FACE_BOTTOM'):f.index('*Element Output, elset=SET_CSEG_ALL_ACTIVE')]
assert supports.count('RF\n')==2
mf=src[ss:tt].decode('ascii')
assert mf.count('*Node Output\nU\n')==1
add1=supports+element
mf1=mf.replace('*Node Output\nU\n','*Node Output\nU\n'+add1)
hist=src[j1:].decode('ascii')
assert hist.count('*Node Output, nset=SET_RNA_RP\nU1,U3,A1,A3\n')==1
add2='*Modal Output\nGU, GA\n'
rest=hist.replace('U1,U3,A1,A3\n','U1,U3,A1,A3\n'+add2)
add3=supports.replace('RF\n','RF1,RF2,RF3\n')
assert rest.count('*Output, history, frequency=10\n')==1
rest=rest.replace('*Output, history, frequency=10\n','*Output, history, frequency=10\n'+add3)
out=src[:ss]+mf1.encode()+src[tt:i]+f.replace(v,w).encode()+rest.encode()
assert out.replace(add1.encode(),b'',1).replace(add2.encode(),b'',1).replace(add3.encode(),b'',1).replace(w.encode(),v.encode(),1)==src
assert src[:ss]==out[:ss] and out.count(b'*Step, name=')==4
keyw=src[tt:i]; assert out.count(keyw)==1
for q in [new,new/'scratch',new/'geometry']:q.mkdir(exist_ok=True,parents=True)
assert not any((new/f).exists() for f in ('run.sta','run.odb','run.lck','run_dc.lck'))
save(new/'run.inp',out)
geom={}
for p in (old/'geometry').glob('*'):
 if p.is_file():
  z=p.read_bytes();save(new/'geometry'/p.name,z);geom[p.name]=sha(z)
j.update(matched_to_sha=j['deck_sha256'],deck_sha256=sha(out),deck_bytes=len(out),field_interval_s=.5,expected_max_frames=1201,profile='screen_halfsecond_modal_extended',native_datacheck=False,native_solve=False,scope_issue=52,analysis_pair='NTM and 1ETM wind, seed index 06')
save(new/'job.json',json.dumps(j,indent=2).encode())
notes=dict(status='INPUT_ONLY',pre_modal_sha256=sha(src[:ss]),source=sha(src),deck=sha(out),dynamic_load_block_sha256=sha(keyw),geometry=geom,modal_field_addition=add1,dynamic_history_addition=add2,support_history_addition=add3,source_input_sha256=j['source_input_sha256'],replaced=[v,w],other_changes=0)
save(new/'input_difference.json',json.dumps(notes,indent=2).encode())
print(sha(out),len(out),len(keyw))
