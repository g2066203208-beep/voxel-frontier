"""Restore only missing wind steps from an interrupted, locked ODB. Never mutate the original."""
from pathlib import Path as P
import re,json,hashlib,sys
def sha(b):return hashlib.sha256(b).hexdigest()
def deck():
 assert __debug__ and P.cwd().drive.upper()=='D:'
 d=P('A90')
 a=(d/'run.inp').read_bytes();q=json.loads(P('A90_input.json').read_text())
 assert sha(a)==q['new_sha256']=='5db8581a2a0023e4ad157286f557069c14bd41214ee9a4db1331dac97e0f5125'
 assert json.loads(P('A90_run_dc.json').read_text())['passed']
 sta=(d/'run.sta').read_text()
 assert 'COMPLETED SUCCESSFULLY' not in sta
 last={}
 for line in sta.splitlines():
  x=line.split()
  if len(x)>3 and x[0].isdigit() and x[1].isdigit():last[x[0]]=int(x[1])
 assert [last[str(i)]for i in range(4,7)]==[48000,48000,29766]and '7'not in last
 log=P('probe_A90.log').read_text(encoding='utf-8-sig')
 assert 'ER02 21' in log and 'W11 0' in log and 'W25D07 0' in log
 z=a.index(b'*Step, name=PX,');v=a.index(b'*Step, name=W11,')
 cut=a[z:v];new=a[:z]+a[v:]
 assert new[:z]+cut+new[z:]==a and new.count(b'*Step, name=')==7
 assert new.count(b'*Modal Dynamic, CONTINUE=NO')==4 and new.count(b'*Cload, op=NEW')==600
 assert new.count(b'*Base Motion')==2
 q['increments']={k:i for k,i in q['increments'].items() if k.startswith('W')}
 q.update(recovery_parent=q['new_sha256'],omitted_interval_sha256=sha(cut),identical_prefix=sha(a[:z]),identical_wind_steps=sha(a[v:]),original_increments=last,new_sha256=sha(new),bytes=len(new))
 folder=P('AW90');folder.mkdir(exist_ok=True);(folder/'scratch').mkdir(exist_ok=True)
 assert not (folder/'run.odb').exists()
 for path,b in [(folder/'run.inp',new),(P('AW90_input.json'),(json.dumps(q,indent=2)+'\n').encode('ascii'))]:
  if path.exists():assert path.read_bytes()==b
  else:
   with path.open('xb')as o:o.write(b)
 print(q['new_sha256'],q['increments'])
if __name__=='__main__':deck()
