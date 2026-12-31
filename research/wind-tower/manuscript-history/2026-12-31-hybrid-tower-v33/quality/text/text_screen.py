"""Local comparison. Reads scholarly PDFs, never exports their text. Python 3.12 + pypdfium2 + pdfminer.six."""
import re,json,hashlib,csv,unicodedata,sys,collections as co,argparse
from pathlib import Path as P
import pypdfium2 as pdf
import logging
from pdfminer.high_level import extract_pages,extract_text
from pdfminer.layout import LTTextContainer
logging.getLogger('pdfminer').setLevel(logging.CRITICAL)
def pdfpages(p):
 try:doc=pdf.PdfDocument(str(p))
 except pdf.PdfiumError:
  for pg in extract_pages(str(p)):
   yield norm(' '.join(b.get_text() for b in pg if isinstance(b,LTTextContainer))),'miner'
  return
 try:
  for pg in range(len(doc)):
   try:
    page=doc[pg];tx=page.get_textpage();q=norm(tx.get_text_bounded());tx.close();page.close()
    yield q,'pdfium'
   except Exception:
    try:yield norm(extract_text(str(p),page_numbers=[pg])),'miner'
    except Exception:yield '','failed'
 finally:doc.close()
K=16
def digest(b):return hashlib.sha256(b).hexdigest()
def norm(s):
 s=unicodedata.normalize('NFKC',s).lower()
 s=re.sub(r'\[\s*\d+(?:\s*[,–—~﹣-]\s*\d+)*\s*\]','',s)
 return re.sub('[^a-z0-9\u3400-\u9fff]','',s)
def body(p):
 doc=json.loads(P(p).read_text(encoding='utf-8-sig'));r=[]
 for i,c in enumerate(doc['chapters'][1:7],1):
  sec=str(i)
  for b in c['blocks']:
   txt=b.get('text','')
   if txt.strip()=='参考文献':break
   if b['kind'] in ('h2','h3'): sec=txt.split(' ')[0][:10]
   if b['kind']=='text' and not b.get('has_math') and not b.get('equation_label') and norm(txt):r.append((i,sec,b['id'],norm(txt)))
 return r
def write(n,rows,fields):
 with open(n,'w',newline='',encoding='utf-8') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(fields.split());w.writerows(rows)
def mask(hits):
 a=co.defaultdict(set)
 for k,i,length in hits:a[k].update(range(i,i+length))
 return a
def work(a):
 B=body(a.current);O=body(a.previous)
 index=co.defaultdict(list)
 grams=co.defaultdict(list);sizes={}
 def cn5(s):
  z=re.sub(r'[^\u3400-\u9fff]','',s)
  return set(z[j:j+5] for j in range(len(z)-4))
 for k,(_,_,_,s) in enumerate(B):
  gs=cn5(s);sizes[k]=len(gs)
  if len(gs)>=24:
   for g in gs:grams[g].append(k)
  for i in range(len(s)-K+1): index[s[i:i+K]].append((k,i))
 def search(q):
  for j in range(len(q)-K+1):
   for k,i in index.get(q[j:j+K],()):
    s=B[k][-1]
    if i and j and s[i-1]==q[j-1]:continue
    n=K
    while i+n<len(s) and j+n<len(q) and s[i+n]==q[j+n]:n+=1
    yield k,i,n,j
 def hitrow(k,i,n,src,loc,j):return [B[k][0],B[k][1],B[k][2],i,n,src,loc,j,digest(B[k][-1][i:i+n].encode())[:16]]
 def save(n,h):write(n+'.csv',sorted(h,key=lambda r:(-r[4],r[0],r[2])),'chapter section V32_id start length source locator start_source matched_sha256_prefix')
 prior=[];internal=[];hh=[];ii=[]
 for x,y,z,s in O:
  for k,i,n,j in search(s):
   hh.append((k,i,n));prior.append(hitrow(k,i,n,'V31',z,j))
 for l,(_,_,z,s) in enumerate(B):
  for k,i,n,j in search(s):
   if k<l:
    internal.append(hitrow(k,i,n,'V32',z,j));ii.extend([(k,i,n),(l,j,n)])
 save('prior_local',prior);save('internal',internal)
 oldtexts=set(r[-1] for r in O);mold=mask(hh);mint=mask(ii)
 known={}
 if a.passages:
  for r in csv.DictReader(P(a.passages).read_text('utf-8-sig').splitlines()):
   if len(r['核读文件SHA256'].strip())==64: known[r['核读文件SHA256'].strip().lower()]=r['论文顺序号']
 known['5f151bccd6e39a09a77af89173373c64395d9046b6df6f8c8ca1cf4559460daa']='113'
 paths=[]
 for p in a.roots:paths.extend(sorted(P(p).rglob('*.pdf')))
 for p in a.extra:
  paths.extend([q for q in sorted(P(p).glob('*.pdf')) if re.search('塔架|风力|风机|混合塔|风电|风.震|塔筒|风震',q.name) and not re.search('大纲|开题|汇报|草稿',q.name)])
 print('body',len(B),len(O),'comparing',len(paths),'files',flush=True)
 near=[];records=[];errs=[];common=[];seen=set();texts={};eh=[];eh24=[];eh32=[];local={}
 for idx,p in enumerate(paths):
  with p.open('rb') as fh:sha=hashlib.file_digest(fh,'sha256').hexdigest()
  if sha in seen:continue
  seen.add(sha); ref=known.get(sha,'')
  local[sha]=str(p)
  pagecounts=[]; hits=[]; ng=[]; h=hashlib.sha256(); nfail=0
  try:
   nalt=0
   for pg,(q,reader) in enumerate(pdfpages(p)):
    nalt+=int(reader=='miner');nfail+=int(reader=='failed')
    pagecounts.append(len(q));h.update(q.encode())
    cnt=co.Counter(k for g in cn5(q) for k in grams.get(g,()))
    for k,n in cnt.items():
     if n>=10 and n/sizes[k]>=.15:ng.append([B[k][0],B[k][1],B[k][2],sha,pg+1,n,sizes[k],round(n/sizes[k],5)])
    for k,i,n,j in search(q):hits.append((k,i,n,pg+1,j))
  except Exception as e:errs.append([sha, type(e).__name__]);continue
  code=h.hexdigest(); dup=texts.get(code,'') if sum(pagecounts)>=K else ''
  if not dup and sum(pagecounts)>=K:
   texts[code]=sha;near.extend(ng)
   for k,i,n,pno,j in hits:
    eh.append((k,i,n))
    if n>=24:eh24.append((k,i,n))
    if n>=32:eh32.append((k,i,n))
    common.append(hitrow(k,i,n,sha,pno,j))
  records.append([sha,ref,len(pagecounts),sum(x==0 for x in pagecounts),sum(x<K for x in pagecounts),nfail,sum(pagecounts),code,dup,len(hits),max([0]+[h[2] for h in hits]),nalt])
  if idx%12==0:print(idx,len(common),sum(x[2] for x in records),flush=True)
 write('corpus.csv',records,'file_sha256 ref pages empty below16 page_errors length normalized_sha256 duplicate_of hits max_match via_pdfminer')
 write('pdf_errors.csv',errs,'file_sha256 error')
 P('private_index.json').write_text(json.dumps(local,ensure_ascii=False),encoding='utf-8')
 save('external',common)
 write('near.csv',sorted(near,key=lambda x:(-x[-1],-x[-3])),'chapter section V32_id file_sha256 page shared distinct_in_paragraph containment')
 me=mask(eh);me24=mask(eh24);me32=mask(eh32)
 summary=[]
 for c in [1,2,3,4,5,6,0]:
  ix=[k for k,b in enumerate(B) if b[0]==c or c==0]
  summary.append([c,len(ix),sum(len(B[k][-1]) for k in ix),sum(B[k][-1] in oldtexts for k in ix)]+[sum(len(m[k]) for k in ix) for m in (mold,mint,me,me24,me32)])
 write('comparison.csv',summary,'chapter paragraphs chars exact_previous_paragraphs previous16 internal16 external16 external24 external32')
 counts={'target_sha256':digest(P(a.current).read_bytes()),'prior_sha256':digest(P(a.previous).read_bytes()),'prior_paragraphs':len(O),'n_files':len(paths),'unique_files':len(seen),'valid_texts':len(texts),'file_errors':len(errs),'known_ids':sorted(int(r[1]) for r in records if r[1]),'passages_hits':len(common),'distinct_internal_pairs':len(set((v[2],v[6]) for v in internal))}
 print(counts,summary[-1],flush=True)
 P('comparison_run.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--current',default='v32.json');p.add_argument('--previous',default='v31.json')
 p.add_argument('--passages');p.add_argument('--roots',nargs='+',required=True);p.add_argument('--extra',nargs='*',default=[])
 work(p.parse_args())
