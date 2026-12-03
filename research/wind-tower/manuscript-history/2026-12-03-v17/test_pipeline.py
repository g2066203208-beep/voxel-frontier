import csv,json
from pathlib import Path
from compare import compare
w=Path('work/v17');rows=lambda f:list(csv.DictReader((w/f).open(encoding='utf-8-sig')))
r=rows('matched_windows.csv');q=[x for x in rows('independent.csv') if x['strands']=='8']
receipt={}
for x in q:
 k=x['wind']+'_'+x['eq'];v=compare(next(z for z in r if z['wind']==x['wind'] and z['eq']==x['eq']),dict(x,status='complete_window'));assert all(abs(m['relative_pct'])<.1 for m in v['metrics'].values());receipt[k]=v
actual=json.loads((w/'native_test.json').read_bytes());receipt['incomplete_native']=compare(r[0],actual['formal']);assert receipt['incomplete_native']['status']=='incomplete'
(w/'flow_test.json').write_text(json.dumps(receipt,indent=2))
