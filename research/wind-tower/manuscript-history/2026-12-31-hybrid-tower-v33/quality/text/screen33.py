"""Screen short-page OCR, Chinese and English abstracts and adjacent pages.
No source texts are exported. Run after prepare_ocr.py and native_ocr.ps1.
"""
from pathlib import Path as P
import csv,collections,json,re,hashlib
from text_screen import pdfpages,body,digest,norm,write
def table(name):
    with open(name,encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
ocr={(x['file_sha256'],int(x['page'])):x for x in table('ocr_index.csv')}
import gzip,sys,os
loc=json.loads(P(sys.argv[1]).read_text(encoding='utf-8'))
b=body(sys.argv[2])
v=json.loads(P(sys.argv[2]).read_text(encoding='utf-8-sig'))
for a in v['chapters'][0]['blocks']:
    if a['kind']=='text':
        b.append((0,'abstract',a['id'],norm(a['text'])))
assert len(b)>575
print('Count and fingerprint',len(b),digest(json.dumps(b,ensure_ascii=False).encode()),flush=True)
ix=collections.defaultdict(list)
for k,(_,_,_,s) in enumerate(b):
    for i in range(len(s)-12):
        ix[s[i:i+13]].append((k,i))
def compare(seq,fid,pno,method,boundary=-1):
    for j in range(len(seq)-12):
        for k,i in ix.get(seq[j:j+13],()):
            q=b[k][3]
            if i and j and seq[j-1]==q[i-1]:continue
            n=13
            while j+n<len(seq) and i+n<len(q) and q[i+n]==seq[j+n]:n+=1
            if boundary>=0 and not (j<boundary<j+n):continue
            fragment=q[i:i+n]
            # Extend to 13 for Chinese strings; retain a uniform 16 threshold for all other fragments.
            cn=len(re.findall(r'[\u3400-\u9fff]',fragment))
            if n<16 and cn<13:continue
            out.append([*b[k][:3],i,n,cn,method,fid,pno,j,digest(fragment.encode())[:16]])
out=[];receipt=[];seen=set();docs=[];times=0
for idx,r in enumerate(table('corpus.csv')):
    if r['duplicate_of']:continue
    fid=r['file_sha256'];p=P(loc[fid])
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==fid
    # Optional temporary local extraction for proof checks. Never archive or include private source text.
    cache=P('ocr_private')/(fid+'.json.gz')
    if cache.is_file():
        with gzip.open(cache,'rt',encoding='utf8')as h:pages=json.load(h)
    else:
        pages=[t for t,_ in pdfpages(p)]
        if '--cache' in sys.argv:
            with gzip.open(cache,'wt',encoding='utf8')as h:json.dump(pages,h,ensure_ascii=False)
    assert len(pages)==int(r['pages'])
    before=digest(''.join(pages).encode())
    if before!=r['normalized_sha256']:
        print('Same source PDF, different extraction',idx,fid[:12],int(r['length']),sum(map(len,pages)),r['via_pdfminer'],flush=True)
    prev='';h=hashlib.sha256();start=len(out);count=0
    for num,orig in enumerate(pages,1):
        seq=orig;via='text';times+=1
        if (fid,num) in ocr:
            item=ocr[fid,num]
            result=P('ocr_private')/(item['local_id']+'.txt')
            x=norm(result.read_text(encoding='utf-8-sig'))
            chosen=len(x)>len(orig)
            receipt.append([fid,num,item['language'],len(orig),len(x),int(chosen),digest(x.encode())])
            if chosen:seq=x;via='ocr'
        if prev and seq:
            prefix=prev[-150:]
            compare(prefix+seq[:150],fid,num-1,'page_boundary',len(prefix))
        compare(seq,fid,num,via)
        h.update(seq.encode());prev=seq;count+=len(seq)
    assert count>0 and h.hexdigest() not in seen
    seen.add(h.hexdigest())
    docs.append((fid,len(pages),count,len(out)-start,h.hexdigest(),before,int(before==r['normalized_sha256'])))
    if idx%35==0:print('documents:',len(docs),'matches:',len(out),flush=True)
assert len(receipt)==149 and len(docs)==226 and times==8845
write('ocr_receipt.csv',receipt,'file_sha256 page language original ocr selected normalized_ocr_sha256')
write('supplement_text_hits.csv',sorted(out,key=lambda a:-a[4]),'chapter section V33_id offset length cn method file_sha256 start_page page_offset matched_hash')
write('supplement_corpus.csv',docs,'file_sha256 pages normalized_length hits normalized_sha256 prior_to_ocr_text_sha256 same_as_initial_extraction')
print('pages',times,'documents',len(docs),'retained OCR',sum(o[5] for o in receipt),'OCR>=16',sum(o[4]>=16 for o in receipt))
print('active_length',sum(d[2] for d in docs))
print('all matches',len(out),'by source',collections.Counter(s[6] for s in out),'locations',collections.Counter(s[2] for s in out))
