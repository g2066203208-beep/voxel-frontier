from pathlib import Path
import re,numpy as np,zipfile,json
s=Path('work/v16/extract_full.py').read_text(encoding='utf8');exec(s[s.index('def ground_acceleration'):s.index('summary={}')])
for z in Path('work/v16/formal').glob('*.zip'):
 with zipfile.ZipFile(z) as f:t=f.read(z.stem+'.inp').decode().replace('\r','')
 body=t[t.rindex('*Dynamic'):];time=np.arange(0,float(body.splitlines()[1].split(',')[1])+.0001,.005)
 ag=ground_acceleration(t,body,time);assert np.all(ag[time<29.995]==0) and np.all(abs(ag).max(axis=0)>.01)
 print(z.stem,abs(ag).max(axis=0))
