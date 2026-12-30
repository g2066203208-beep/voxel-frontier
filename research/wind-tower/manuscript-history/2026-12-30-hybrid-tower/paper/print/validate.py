"""Validate Word structure, contents, page layout, PDF links and the vector substitution.
Run after make_book.py, examine.py and press.py. Requires manuscript sources.
"""
from pathlib import Path as P
import sys,json,zipfile,csv,argparse,re,hashlib,math,collections
from docx import Document
from docx.oxml.ns import qn
import fitz
import numpy as np
root=P(__file__).resolve().parents[2]
src=root/'source'; ev=src/'evidence'
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(file):return list(csv.DictReader((ev/file).open(encoding='utf-8-sig')))
def image(page,dpi=85):
    p=page.get_pixmap(colorspace=fitz.csGRAY,dpi=dpi,alpha=False,annots=False)
    return np.frombuffer(p.samples,dtype='uint8').reshape(p.height,p.width).copy()
def region(pic,bbox,pad=0,dpi=85):
    x,y,r,b=fitz.Rect(bbox)*fitz.Matrix(dpi/72,dpi/72)
    return pic[max(0,int(y)-pad):math.ceil(b)+pad,max(0,int(x)-pad):math.ceil(r)+pad]
def lettercheck(doc):
    faults=collections.Counter();bad=[]
    for p in doc:
        for span in p.get_texttrace():
            for i,g,o,rect in span['chars']:
                if i in (0,0x25a1,0xfffd,0xbf) or g==0 or (span['font'].endswith('OpenSymbol') and span['color'][0]>0):
                    faults[span['font']]+=1
                    if len(bad)<8:bad.append([p.number+1,i,g,rect])
    assert not faults,(dict(faults),bad)
def pglinks(p):
    ret=[]
    for item in p.get_links():
        a=item['kind']
        assert a in (1,2)
        if a==1:
            assert 0<=item['page']<len(p.parent)
            ret.append((a,item['page']))
        else:
            assert item['uri'].startswith(('http://','https://')),item['uri']
            ret.append((a,item['uri']))
    return collections.Counter(ret)
def verify(word,standard,final,layout,aux=None):
    m=json.load((src/'manuscript.json').open(encoding='utf8'))
    B=[b for ch in m['chapters'][1:] for b in ch['blocks']]
    with zipfile.ZipFile(word)as z:
        assert z.testzip()==None
        assert not any(re.search(r'vbaProject|embeddings/|comments\d*\.xml|webExtensions/',n)for n in z.namelist())
        assert len([k for k in z.namelist() if k.startswith('word/media/')])==55
    doc=Document(word);x=doc._element
    assert doc.core_properties.title==m['title']
    assert not doc.core_properties.author and not doc.core_properties.last_modified_by
    assert len(doc.inline_shapes)==55 and len(doc.tables)==72 and len(x.xpath('//m:oMath'))==104
    assert len(x.xpath('//w:tblHeader'))==len(x.xpath('//w:tblBorders'))==72
    assert not x.xpath('//w:ins|//w:del|//w:commentRangeStart')
    for o,r in zip(doc.tables,(b['rows'] for b in B if b['kind']=='table')):
        assert (len(o.rows),len(o.columns))==(len(r),len(r[0]))
        for row,s in zip(o.rows,r):
            for cell,t in zip(row.cells,s):
                text=''.join(a.text or '' for a in cell._tc.xpath('.//w:t'))
                assert text.split()==t.split() or re.sub(r'\s','',text)==re.sub(r'\s','',t),(text,t)
    names=[el.get(qn('w:name'))for el in x.xpath('//w:bookmarkStart')]
    assert len(names)==len(set(names))==478
    for el in x.xpath('//w:hyperlink[@w:anchor]'):assert el.get(qn('w:anchor'))in names
    ex=[doc.part.rels[i.get(qn('r:id'))].target_ref for i in x.xpath('//w:hyperlink[@r:id]')]
    assert all(u.startswith(('https://','http://'))for u in ex)
    refs=[b for b in B if b['kind']=='reference']
    assert len(refs)==125 and all(b['text'].startswith('['+str(i)+'] ')for i,b in enumerate(refs,1))
    imgs=rows('figures.csv')
    assert len(imgs)==54 and len(rows('tables.csv'))==72 and len(rows('equations.csv'))==104
    embedded=[]
    for s,b in zip(list(doc.inline_shapes)[1:],imgs):
        rid=s._inline.graphic.graphicData.pic.blipFill.blip.embed
        assert h(src/b['image'])==hashlib.sha256(doc.part.related_parts[rid].blob).hexdigest()==b['sha256']
        if b['vector']:assert h(src/b['vector'])==b['vector_sha256']
        assert float(b['docx_ppi'])>=300,b['number']
    a=fitz.open(standard);d=fitz.open(final)
    # Check punctuation separately from font substitution. Certain layout engines can
    # omit a line-end mark while exporting an otherwise valid PDF without .notdef.
    marks=lambda txt:collections.Counter(t for t in txt if t in '。？！、，；：）【《》】“”')
    word_marks=marks(''.join(node.text or '' for node in x.xpath('//w:t')))
    for check_doc in (a,d):
        pdf_marks=marks(''.join(p.get_text() for p in check_doc))
        assert word_marks==pdf_marks,('Punctuation mismatch',word_marks-pdf_marks,pdf_marks-word_marks)
    print('Word, intermediate PDF and vector PDF punctuation counts agree.',dict(word_marks),flush=True)
    assert len(a)==len(d) and len(a.get_toc())==123 and d.get_toc()==a.get_toc()
    assert a[0].rect.width>594 and all(abs(p.rect.width-595.28)<.1 and abs(p.rect.height-841.89)<.1 for p in d)
    if aux:
        auxdoc=fitz.open(aux)
        assert auxdoc.get_toc()==d.get_toc() and len(auxdoc)==len(d)
        strip=lambda pg:re.sub(r'\s+','',pg.get_text())
        assert all(strip(i)==strip(j)for i,j in zip(a,auxdoc))
        print('Second Word rendering agrees on text excluding whitespace, contents and pagination.')
    cacheerrs=[]
    ts=x.xpath('//w:instrText')
    assert len(ts)==123
    for j,(field,(level,name,pg))in enumerate(zip(ts,d.get_toc()),1):
        assert field.text.split()==['PAGEREF','sec'+str(j),r'\h']
        cached=int(field.getparent().getnext().xpath('.//w:t')[0].text)
        if pg-7!=cached:cacheerrs.append((j,name,cached,pg-7))
    assert not cacheerrs,cacheerrs[:5]
    assert d.metadata.get('title')==m['title']
    assert not d.metadata.get('author') and not d.is_encrypted and not d.embfile_count()
    print('Word objects and contents passed',len(names),'bookmarks',len(ts),'fields',len(ex),'external links',flush=True)
    lettercheck(a);lettercheck(d)
    print('No missing glyphs',flush=True)
    plan=json.loads(P(layout).read_text('utf8'))
    bypage=collections.defaultdict(list)
    for obj in plan:bypage[obj['page']].append(obj)
    assert {(r['type'],r['number'],r['page']) for r in plan}=={('plot',r['number'],int(r['pdfPage']))for r in imgs if r['vector']}|{('math',r['number'],int(r['pdfPage']))for r in rows('equations.csv')}
    assert len(plan)==130
    changed=[];sc=[];dirs=[];links=collections.Counter();low=[];inside=[];url=set()
    for p,q in zip(a,d):
        n=q.number+1
        ar=image(p);br=image(q)
        z=pglinks(p);assert z==pglinks(q),n
        for (j,target),count in z.items():
            links[j]+=count
            if j==2:url.add(target)
        assert ar.shape==br.shape and np.count_nonzero(br<220)>300
        block=[]
        for item in bypage[n]:
            old=fitz.Rect(item['original']);new=fitz.Rect(item['rect']);label=item['number']
            assert new.x0>79 and new.x1<517 and new.y0>86 and new.y1<760,(label,new)
            assert not any(new.intersects(b)for b in block),(label,'intersect')
            block.append(new)
            regionold=region(ar,old);regionnew=region(br,new)
            oldv=np.sum(255.-regionold);newv=np.sum(255.-regionnew)
            ratio=newv/oldv
            assert oldv>0 and newv>0,(label,'blank')
            if item['type']=='plot':
                sc.append(float(ratio))
                assert .62<ratio<1.43,(item['type'],label,ratio)
            else:
                dirs.append(float(ratio))
                assert .21<ratio<2.8,(item['type'],label,ratio)
                assert '('+label+')' in re.sub(r'\s+','',q.get_text(clip=fitz.Rect(443,new.y0-14,510,new.y1+14)))
                # Text outside the old equation scope must not be hidden by the new one.
                assert new.x1<472,(label,'number collision')
                ink=region(br,new,0)
                assert (ink<145).sum()>8
            mask=old|new
            region(ar,mask,5).fill(255);region(br,mask,5).fill(255)
        diff=np.abs(ar.astype('i2')-br)
        if (diff>3).any():changed.append([n,int((diff>3).sum()),int(diff.max())])
        if n>7:
            page=q.get_text(clip=fitz.Rect(0,755,q.rect.width,q.rect.height)).strip()
            assert page==str(n-7),(n,page)
    print('Changes outside vector scopes',len(changed),changed[:8],flush=True)
    assert not changed
    assert len(url)>=95 and len(set(ex)-url)==0,set(ex)-url
    print('Links',dict(links),'unique external destinations',len(url),flush=True)
    report={'pages':len(d),'numberedPages':len(d)-7,'tocFields':len(ts),'wordBookmarks':len(names),
            'wordInternalLinks':len(x.xpath('//w:hyperlink[@w:anchor]')),'wordExternalLinks':len(ex),
            'pdfInternalLinkRects':links[1],'pdfExternalLinkRects':links[2],'externalDestinations':len(url),
            'wordMinFigurePpi':min(float(z['docx_ppi']) for z in imgs),
            'figures':len(imgs),'pdfVectorFigures':len(sc),'vectorEquations':len(dirs),'tables':len(doc.tables),'references':len(refs),
            'docxSHA256':h(word),'pdfSHA256':h(final),'manuscriptSHA256':h(src/'manuscript.json'),
            'cacheErrors':0,'outsideChangedPages':0,'missingGlyphs':0,'checkedPunctuation':dict(word_marks),
            'minMaxPlotInkRatio':[round(min(sc),5),round(max(sc),5)],'minMaxMathInkRatio':[round(min(dirs),5),round(max(dirs),5)]}
    print(json.dumps(report,ensure_ascii=False))
    return report
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for nm in ['word','standard','pdf','layout']:ap.add_argument(nm,type=P)
    ap.add_argument('--aux',type=P);ap.add_argument('--report',type=P)
    args=ap.parse_args()
    result=verify(args.word,args.standard,args.pdf,args.layout,args.aux)
    if args.report:args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
