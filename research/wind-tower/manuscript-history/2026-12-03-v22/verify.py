from pathlib import Path
import json,re,fitz
from bs4 import BeautifulSoup
w=Path('work/v22');p=Path('outputs/学位论文修订V22')
d=json.loads((p/'manuscript-v8-bem.json').read_bytes())
pdf=fitz.open(next(p.glob('*.pdf')))
contents=[(p/f).read_text('utf8') for f in ['manuscript-v8-bem.json','owner-published-draft.json']]+[' '.join(pg.get_text() for pg in pdf),BeautifulSoup((p/'论文全文.html').read_text('utf8'),'html.parser').get_text()]
for s in contents:assert not re.search('simpack|simbeam|Rotorblade Generator|R3-P|自编分区宏步|原生柔性叶片',s,re.I)
refs=[int(m[1]) for c in d['chapters'] for b in c['blocks'] if (m:=re.match(r'^\[(\d+)\]',b.get('text','')))]
assert refs==list(range(1,142))
h=[b['text'].split(' ')[0] for b in d['chapters'][3]['blocks'] if b['kind']=='h2']
assert h==['3.'+str(i) for i in range(1,8)],h
r=json.loads((p/'排印核查.json').read_bytes());assert not r['blank_pages'] and r['math']==118 and not r['overflow'] and not r['images']
print(r,'refs',len(refs))
