from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
base=Path(__file__).resolve().parent
all_rows=[]
for i in range(1,4):
 name='aligned_%02d'%i
 with ZipFile(base/(name+'.zip')) as z:
  rows=z.read(name+'.csv').splitlines(keepends=True)
 if len(rows)!=4411 or (all_rows and rows[0]!=all_rows[0]):raise ValueError(name)
 all_rows.extend(rows if i==1 else rows[1:])
data=b''.join(all_rows)
if len(all_rows)!=13231 or sha256(data).hexdigest()!='b2814eda40ccb80b6ce9cf3ee992763eb9f9e1ebde3a46ba650fc43aa893da91':raise ValueError('table')
out=base/'aligned.csv'
if not out.exists():
 with out.open('xb') as f:f.write(data)
if out.read_bytes()!=data:raise ValueError('local copy differs')
print('13,230 verified rows')
