"""Check an exported slide set against the builder's source tables and talking points."""
from pathlib import Path
import hashlib,zipfile,json,re,sys,unicodedata
import pymupdf as fitz
from lxml import etree as E
v=Path(__file__).resolve().parent
plan=json.loads((Path(sys.argv[1])/'text.json').read_bytes())
def norm(s):return re.sub(r'\s','',unicodedata.normalize('NFKC',s)).replace('−','-').replace('–','-')
def text(t):return ''.join(z.text or '' for z in t.findall('.//{*}t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pdf=fitz.open(v/'Seminar.pdf')
assert len(pdf)==len(plan['cues'])==18
cells=0
with zipfile.ZipFile(v/'Seminar.pptx') as z:
 assert z.testzip()is None
 ss=['# 组会逐页讲稿\n\n[汇报幻灯片](Seminar.pptx) · [PDF](Seminar.pdf) · [书面汇报](Report.pdf) · [问答依据](Scope.md)\n']
 for j,cue in enumerate(plan['cues'],1):
    pg=pdf[j-1];t=norm(pg.get_text())
    slide=E.fromstring(z.read('ppt/slides/slide%d.xml'%j))
    notes=E.fromstring(z.read('ppt/notesSlides/notesSlide%d.xml'%j))
    assert norm(cue['title'])in t and '\ufffd' not in t,(j,cue['title'])
    assert all(norm(a) in norm(text(notes))for a in [cue['cue']]+cue['sources']),j
    assert len(notes.findall('.//{*}buChar'))>=len(cue['sources'])+1
    for cellset in plan['checks']:
        if j!=cellset['at']:continue
        vals=[[text(k) for k in row.findall('{*}tc')]for row in slide.findall('.//{*}tr')]
        assert vals==cellset['rows'],(j,vals)
        for r in vals:
            for val in r:
                assert norm(val)in t,(j,val)
                cells+=1
    ss.append('## 第 %d 页　%s\n\n%s\n'%(j,cue['title'],cue['cue']))
    ss.append('依据　'+ ' '.join(cue['sources'])+'\n')
    assert all(bb[0]>=-1 and bb[1]>=-1 and bb[2]<=pg.rect.width+1 and bb[3]<=pg.rect.height+1 for bb in pg.get_text('blocks'))
 images={hashlib.sha256(z.read(f)).hexdigest() for f in z.namelist()if f.startswith('ppt/media/')}
 for src in ['R100_C11.png','R120_C11.png']:assert sha(v.parent/'viewerR'/src) in images
(v/'Script.md').write_text('\n'.join(ss),encoding='utf8')
details=dict(slides=len(pdf),tables=len(plan['checks']),cells=cells,notes=len(plan['cues']),original_flange_images=2,print_engine='LibreOffice Impress',files={x:sha(v/x)for x in ['Seminar.pptx','Seminar.pdf','Script.md']})
print(details)
(v/'slide_check.json').write_text(json.dumps(details,indent=2)+'\n',encoding='utf8')