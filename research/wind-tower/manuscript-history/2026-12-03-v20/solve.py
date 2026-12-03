from pathlib import Path
import json,time,subprocess,re
w=Path('work/v20');root=Path('D:/temp/TendonPair_EQ04')
while len(json.loads((w/'verification.json').read_text()))<3:time.sleep(2)
assert all(x['datacheck'] for x in json.loads((w/'verification.json').read_text()))
for n in [9,10]:
 d=root/f'S{n}';name=f'P{n}_EQ04'
 assert not (d/(name+'.sta')).exists()
 start=time.monotonic()
 with (d/(name+'.console')).open('w') as log:
  p=subprocess.Popen(['cmd','/c','abaqus','job='+name,'input=S%d_EQ04.inp'%n,'cpus=4','interactive'],cwd=d,stdout=log,stderr=subprocess.STDOUT)
  while p.poll() is None and time.monotonic()-start<525:time.sleep(2)
  limited=p.poll() is None
  if limited:subprocess.run(['cmd','/c','abaqus','terminate','job='+name],cwd=d,capture_output=True,timeout=45)
  p.wait(timeout=60)
 rows=[]
 for l in (d/(name+'.sta')).read_text(errors='replace').splitlines():
  v=l.split()
  if len(v)>=9 and v[0].isdigit() and v[1].isdigit():rows.append(v)
 r=dict(job=name,seconds=time.monotonic()-start,time_limit=limited,last_accepted=next(row for row in reversed(rows) if row[2].isdigit()),cutbacks=sum('U' in row[2] for row in rows),completed='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/(name+'.sta')).read_text())
 (w/(name+'.json')).write_text(json.dumps(r,indent=2));print(r,flush=True)
