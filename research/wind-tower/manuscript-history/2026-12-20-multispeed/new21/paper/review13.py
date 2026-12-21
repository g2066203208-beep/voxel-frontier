"""Check published file pairs, references and selected computed values. Operates on local artifacts."""
from pathlib import Path as P
from lxml import etree as X
import hashlib,json,sys,zipfile,csv,re,unicodedata,pymupdf as fitz
from PIL import Image,ImageDraw
base=P(__file__).resolve().parent
root=base.parent
target=base/'v13'
tmp=P(sys.argv[1])
tmp.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def norm(s):return re.sub(r'[\s\u200b]','',unicodedata.normalize('NFKC',s)).replace('−','-').replace('–','-')
proof=read(target/'print/pages.json')
assert all(not proof[k]for k in ['pdf_issues','toc_misses','missing_new_word_text','absent_full_caption_strings','new_paragraphs_needing_review'])
assert sha(target/'print/Thesis.docx')==proof['docx_sha256'] and sha(target/'print/Thesis.pdf')==proof['pdf_sha256']
assert sha(target/'manuscript-advisor-v31.json')==proof['source_sha256']
checks={};pages={};text={}
for doc,pdf,count,cols,scale in [('print/Thesis.docx','print/Thesis.pdf',proof['page_count'],6,.233),('meeting/Advisor.pptx','meeting/Advisor.pdf',21,3,.34),('meeting/Advisor-Reply.docx','meeting/Advisor-Reply.pdf',7,2,.56)]:
    for f in [doc,pdf]:checks[f]=dict(sha256=sha(target/f),bytes=(target/f).stat().st_size)
    with zipfile.ZipFile(target/doc)as z:
        assert z.testzip() is None
        if 'pptx' in doc:
            assert len([k for k in z.namelist()if re.fullmatch(r'ppt/slides/slide\d+\.xml',k)])==21
            assert len(X.fromstring(z.read('ppt/presentation.xml')).find('.//{*}sldIdLst'))==21
        else:
            content=X.fromstring(z.read('word/document.xml'))
            assert len(content.findall('.//{*}del'))==0
            if doc.startswith('print'):
                refs=content.findall('.//{*}fldSimple')
                labels=[x[2]for x in proof['headings']if x[0]not in ('目录','摘要','Abstract')]
                saved=[''.join(x.itertext())for x in refs]
                assert labels==saved,[(i,a,b)for i,(a,b) in enumerate(zip(labels,saved))if a!=b][:8]
    with fitz.open(target/pdf) as f:
        assert len(f)==count and not f.needs_pass
        info=[];texts=[];block=cols*(6 if cols==6 else 7 if cols==3 else 2)
        for j,p in enumerate(f):
            t=p.get_text();texts.append(norm(t))
            assert t.strip() and '\ufffd' not in t
            bad=[r[:4]for r in p.get_text('blocks') if r[6]==0 and (min(r[:2])<-.6 or r[2]>p.rect.width+1 or r[3]>p.rect.height+1)]
            assert not bad,(pdf,j+1,bad)
            info.append(dict(page=j+1,chars=len(t.strip()),images=len(p.get_image_info())))
            pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
            tile=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
            if j%block==0:
                w=pix.width+4;h=pix.height+15
                board=Image.new('RGB',(cols*w,((min(block,count-j)+cols-1)//cols)*h),'#e4e9ee')
            x=j%cols*w;y=(j%block)//cols*h
            board.paste(tile,(x+2,y+14))
            ImageDraw.Draw(board).text((x+4,y+1),str(j+1),fill='#132942')
            if (j+1)%block==0 or j==count-1:board.save(tmp/(P(pdf).stem+str(j+1)+'.png'))
        pages[pdf]=info;text[pdf]=texts
R={(r['mm'],r['case']):r for r in csv.DictReader((root/'rated/results/five_speed.csv').open(encoding='utf-8-sig'))}
assert len(R)==20
test=[]
for code in ('09','11','15','19','24'):
    q=R['100','C'+code];t=R['120','C'+code]
    for val,memo,d in [(q['U_m'],'U',4),(q['Aa_m_s2'],'Aa',4),(q['plate_MPa'],'base',3),(t['plate_MPa'],'IR120',3)]:
        expected={x:format(float(val),'.%df'%(d if 'Thesis' in x else 3)) for x in text}
        match={x:[i+1 for i,tt in enumerate(text[x]) if expected[x]in tt]for x in text}
        assert all(match.values()),(memo,expected,match)
        test.append(dict(case=code,value=memo,expected=expected,pages=match))
for name,digits in [('range',['6.22%','10.78%']),('ratio',['1.1453','1.1473']),('rated rim',['5.89%']),('phase',['31.63%'])]:
    for value in digits:
        match={x:[i+1 for i,tt in enumerate(text[x])if value in tt]for x in text}
        assert match['print/Thesis.pdf'] and all(match.values()),(value,match)
        test.append(dict(case='supplement',value=name,expected=value,pages=match))
report=dict(version=proof['version'],files=checks,word_page_reference_cache=len(refs),cross_checks=test,rendered_pages=pages)
(target/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(len(test),'numerical checks, including 20 cross-document checks.',sum(map(len,pages.values())),'pages checked.')
