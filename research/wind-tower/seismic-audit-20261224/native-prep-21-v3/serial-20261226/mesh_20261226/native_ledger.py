"""Identify production (not datacheck) rare-event steps from STA, MSG and the actual inputs."""
from pathlib import Path as P
import hashlib, csv, json, re
root=P('../../..');i8=root/'I8R';i7=root/'I7R6';series=P('..')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
cases=[]
def add(group,record,model,path,expected=None):
 s=path.with_suffix('.sta');log=path.with_suffix('.msg');deck=path.with_suffix('.inp')
 assert all(p.is_file() for p in [s,log,deck]),path
 sta=s.read_text(errors='replace');msg=log.read_text(errors='replace')
 assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta and re.search(r'(?m)^\s*0\s+ERROR MESSAGES',msg),path
 line=[l.split() for l in sta.splitlines() if re.match(r'^\s*4\s+\d+',l)][-1]
 decksha=sha(deck)
 if expected is not None:assert expected.lower()==decksha,(record,model)
 b=deck.read_text(encoding='ascii',errors='replace')
 match=re.search(r'\*Modal Dynamic[^\n]*\n\s*([0-9.]+),\s*([0-9.]+)',b,re.I)
 assert match,path
 dt,end=map(float,match.groups());assert abs(int(line[1])*dt-end)<1.e-5,path
 cases.append([group,record,model,'NATIVE',end,int(line[1]),'COMPLETED',0,decksha,sha(s),sha(log)])
for r in rows(i7/'verified.csv'):
 k,m=r['record'],r['model']
 a=(root/('A100_OneClick' if m=='A100' else 'IR120_TCU068')/(m+'_I7R')) if k=='TCU068' else i7/(k+'_'+m)/'run'
 add('legacy_I7R',k,m,a,r['deck_sha256'])
assert len(cases)==14
for m in ['A100','IR120']:add('legacy_I8R','EQ05',m,i8/('I8R_EQ05_'+m)/'run')
for j in range(1,8):
 k='R%02d'%j;p=series/('NEW21_I8R_'+k+'_A100')
 add('NEW21_I8R',k,'A100',p/'run',json.loads((p/'job.json').read_text())['deck_sha256'])
assert len(cases)==23 and len(set(r[8] for r in cases))==23
for r in rows(series/'stage1_20261226/levels_peaks.csv'):
 if r['scenario']=='I7R':cases.append(['NEW21_I7R',r['record'],'A100','LINEAR_RECONSTRUCTION',r['end_s'],'','NO_INDEPENDENT_NATIVE_EVIDENCE','','','',''])
assert len(cases)==30
with P('rare_runs.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('batch record model type duration_s increments STA errors inp_sha256 sta_sha256 msg_sha256'.split());w.writerows(cases)
print('Confirmed 23 historical native jobs across three batches, and 7 reconstructed NEW21 I7R cases.')
