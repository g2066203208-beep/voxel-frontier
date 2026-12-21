"""Crosscheck thesis PDF headings, page labels and text against Word and create proof sheets."""
import json,sys,hashlib,zipfile,re,unicodedata,io
from pathlib import Path
from lxml import etree as ET
from PIL import Image, ImageDraw
import pymupdf as fitz
h=lambda b: hashlib.sha256(b).hexdigest()
def normalize(s):return re.sub(r'[\s\u200b]','',unicodedata.normalize('NFKC',s)).replace('−','-').replace('–','-')
def inspect(src,doc,pdf,proof,out):
    data=json.loads(src.read_bytes())
    blocks=[b for c in data['chapters'] for b in c['blocks']]
    heads=[b for b in blocks if b['kind'] in ('h1','h2','h3') and b['text']!='致谢']
    captions=[b for b in blocks if b['kind']=='caption' or b.get('figure_asset')]
    proof.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(doc) as z:
        assert z.testzip() is None
        x=ET.fromstring(z.read('word/document.xml'))
        counts={k:len(x.findall('.//{*}'+k)) for k in ('oMath','drawing','tbl','fldSimple','bookmarkStart')}
        assert counts['drawing']==sum(bool(b.get('figure_asset')) for b in blocks)
        assert counts['tbl']==2+sum(b['kind']=='table' for b in blocks)
        assert counts['oMath']==sum(bool(b.get('equation_latex')) for b in blocks)
        assert counts['bookmarkStart']==len(heads)
        word_missing=[]
        body=normalize(''.join(r.text or '' for r in x.findall('.//{*}t')))
        for b in blocks:
            if b.get('id','').startswith(('pairwind-','joint10-','j21-')) and 'text'in b and normalize(b['text']) not in body:word_missing.append(b['id'])
    f=fitz.open(pdf)
    bookmarks=f.get_toc()
    assert len(bookmarks)==len(heads),(len(bookmarks),len(heads))
    cache={};labels=[];issues=[];pages=[];texts=[]
    start=next(pg for _,s,pg in bookmarks if s.startswith('第一章'))
    roman=['I','II','III','IV','V','VI','VII','VIII','IX','X']
    for lvl,bm,b in zip([b['kind'] for b in heads],bookmarks,heads):
        page=bm[2]
        if normalize(bm[1])!=normalize(b['text']):issues.append(['bookmark',bm[1],b['text']])
        label=roman[page-3] if page<start else str(page-start+1)
        if b['text']!='目录':cache[b['id']]=label
        labels.append([b['text'],page,label])
    for num,p in enumerate(f,1):
        s=p.get_text();t=normalize(s);texts.append(t)
        boxes=[b[:4] for b in p.get_text('blocks') if b[6]==0 and b[4].strip()]
        pics=[im['bbox'] for im in p.get_image_info()]
        if num>=3:
            expected=roman[num-3] if num<start else str(num-start+1)
            if expected not in s.splitlines()[:3] and expected not in s.splitlines()[-3:]:issues.append(['folio',num])
        if len(t)<22 and not pics:issues.append(['sparse',num,len(t)])
        if '\ufffd' in t:issues.append(['unicode',num])
        if any(v in t.lower() for v in ('error!','未定义书签','未找到引用源','未找到参考源','未找到索引项')):issues.append(['field',num])
        if any(x0<0 or y0<0 or x1>p.rect.width+.5 or y1>p.rect.height+.5 for x0,y0,x1,y1 in boxes+pics):issues.append(['outside',num])
        pages.append(dict(page=num,characters=len(t),pictures=len(pics),page_size=[round(p.rect.width,2),round(p.rect.height,2)]))
        pix=p.get_pixmap(matrix=fitz.Matrix(.34,.34),alpha=False)
        if (num-1)%20==0:
            tile=Image.new('RGB',(5*210,4*314),'#eceef1')
        col=(num-1)%5;row=((num-1)%20)//5
        tile.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),(col*210+4,row*314+18))
        ImageDraw.Draw(tile).text((col*210+7,row*314+2),str(num),fill='#151821')
        if num%20==0 or num==len(f):tile.save(proof/('sheet_%03d.png'%num))
    toc=''.join(texts[4:start-1])
    unmatched=[]
    for title,num,value in labels:
        if title=='目录':continue
        if not re.search(re.escape(normalize(title))+r'[.·…]*'+value+r'(?!\d{2})',toc) and not (normalize(title) in toc and re.search(re.escape(normalize(title))+r'[.·…]*'+value,toc)):
            unmatched.append(title)
    caption_issues=[]
    for b in captions:
        code=normalize(b['text'])
        if not any(code in t for t in texts):caption_issues.append([b['id'],b['text'][:34]])
    joined=''.join(texts)
    extra_missing=[]
    for b in blocks:
        if b['id'].startswith(('pairwind-','joint10-','j21-')) and b['kind']=='text':
            if not any(normalize(b['text'])[:22] in t for t in texts):extra_missing.append(b['id'])
    record=dict(version=data['online_revision']['version'],source_sha256=h(src.read_bytes()),docx_sha256=h(doc.read_bytes()),
        pdf_sha256=h(pdf.read_bytes()),word=counts,bookmarks=len(heads),toc_entries=len(cache),page_count=len(f),first_chapter=start,
        missing_new_word_text=word_missing,pdf_issues=issues,toc_misses=unmatched,absent_full_caption_strings=caption_issues,
        new_paragraphs_needing_review=extra_missing,headings=labels,pages=pages)
    (out/'pages.json').write_bytes(json.dumps(record,ensure_ascii=False,indent=2).encode())
    (out/'cache.json').write_bytes(json.dumps(cache,ensure_ascii=False,indent=2).encode())
    print({k:v for k,v in record.items() if k not in ['headings','pages','absent_full_caption_strings']})
    print('caption checks needing review',len(caption_issues),caption_issues[:4])
if __name__=='__main__':inspect(*map(Path,sys.argv[1:]))
