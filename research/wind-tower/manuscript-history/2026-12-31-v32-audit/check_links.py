"""Match every numeric citation in online V32 to the research package. No PDFs uploaded."""
import re,csv,collections as co,json,sys
from pathlib import Path as P
def rows(p):return list(csv.reader(p.open(encoding='utf-8-sig')))[1:]
a=P(sys.argv[1] if len(sys.argv)>1 else 'source_v32/source/evidence')
v=json.loads(P(sys.argv[2] if len(sys.argv)>2 else 'v32.json').read_text('utf-8-sig'))
bib=rows(a/'bibliography.csv');cy=rows(a/'citations.csv');ps=rows(a/'passages.csv')
assert len(bib)==125 and [int(x[0]) for x in bib]==list(range(1,126))
def ids(s):
 out=[]
 for token in re.findall(r'\[(\d+(?:\s*[,，\-–—]\s*\d+)*)\]',s):
  for part in re.split('[,，]',token):
   f=re.split('[-–—]',part)
   if len(f)==2:out.extend(range(int(f[0]),int(f[1])+1))
   elif len(f)==1:out.append(int(f[0]))
   else:raise ValueError(token)
 return out
def collapse(s):return re.sub(r'\s+','',s).replace('｜','')
expected=co.Counter((int(i),b,kind) for i,sec,b,kind,txt in cy)
actual=co.Counter();content={};refs={}
for ch in v['chapters'][1:]:
 for b in ch['blocks']:
  if b['kind']=='reference':
   raw=b['text'].strip();n=int(re.match(r'\[(\d+)\]',raw)[1]);refs[n]=re.sub(r'^\[\d+\]\s*','',raw);continue
  txt=' '.join(' '.join(str(x) for x in row) for row in b['rows']) if b['kind']=='table' else b.get('text','')
  assert b['id'] not in content
  content[b['id']]=txt
  for i in ids(txt):actual[(i,b['id'],b['kind'])]+=1
print('extra/missing',actual-expected,expected-actual)
changed=[(i,b) for i,sec,b,kind,txt in cy if collapse(txt)!=collapse(content[b])]
mismatch=[r[0] for r in bib if collapse(r[1])!=collapse(refs[int(r[0])])]
print('context diff',len(changed),changed[:8],'reference difference',mismatch)
cnt=co.Counter(i for i,b,k in actual.elements())
print('distinct',len(cnt),'records',sum(cnt.values()),'locations',len({b for i,b,k in actual}),'type',dict(co.Counter(k for i,b,k in actual.elements())))
print('passages',len(ps),len(set(x[0] for x in ps)))
print('invalid counts',[(r[0],cnt[int(r[0])],r[7]) for r in bib if cnt[int(r[0])]!=int(r[7])][:10])
doi=[r[2].strip().lower() for r in bib if r[2]]
print('duplicate DOI',[(k,n) for k,n in co.Counter(doi).items() if n>1])
with open('citation_links.csv','w',encoding='utf-8',newline='') as f:
 c=csv.writer(f,lineterminator='\n');c.writerow('ref printed_references_in_text registered_count text_figure_table_ids entry_identical passage_record'.split())
 for r in bib:c.writerow([r[0],cnt[int(r[0])],r[7],' '.join(b for i,b,k in actual.elements() if i==int(r[0])),int(r[0] not in mismatch),int(any(p[0]==r[0] for p in ps))])
