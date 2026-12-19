"""Check page targets, reference numbering (including tables), anonymity and the briefing PDF. Run with PyMuPDF."""
import fitz,re,json,hashlib,zipfile,csv
from pathlib import Path
root=Path(__file__).resolve().parent.parent
ms=json.loads((root/'manuscript-advisor-v31.json').read_bytes())
pdf=fitz.open(root/'deliver/Thesis.pdf')
def compact(s):return re.sub(r'\s+','',s)
text=[compact(page.get_text()) for page in pdf]
assert len(text)==153
assert not any(pdf.metadata[k] for k in ('subject','keywords','author')) and pdf.embfile_count()==0
assert all(not p.first_annot for p in pdf)
page_targets={31:'0.1361Hz',39:'1.0000、0.9936',79:'475年',82:'98.85%',115:'表4-12',93:'71.99%',119:'表4-15',96:'0.14945',120:'图4-16',137:'表5-13',139:'99帧',141:'损伤',143:'45.26%',145:'主要研究结论'}
guide=(root/'meeting/DEFENSE.md').read_text('utf-8-sig')
assert set(map(int,re.findall('Thesis.pdf#page=(\\d+)',guide)))==set(page_targets)
assert len(re.findall('^## [0-9]+\\.',guide,re.M))==10
for page,s in page_targets.items():
    assert s in text[page-1],(page,s)
for path in re.findall(r'\]\(([^)]+)\)',guide):
    if not path.startswith('https:'):assert (root/'meeting'/path).is_file(),path
with zipfile.ZipFile(root/'deliver/Thesis.docx') as doc:
    prop=doc.read('docProps/core.xml').decode()
    assert not re.search('<(?:dc:creator|cp:lastModifiedBy|dc:subject)>[^<]+',prop)
    assert not any(name.startswith('word/comments')for name in doc.namelist())
refs=[];order=[]
for ch in ms['chapters'][1:]:
    for block in ch['blocks']:
        s=block.get('text','')
        ref=re.match(r'^\[(\d+)\]',s)
        if ref:
            refs.append(int(ref[1]));continue
        for row in block.get('rows',[]): s+=' '+' '.join(map(str,row))
        for group in re.findall(r'\[(\d+(?:(?:[-~–—，,])\s*\d+)*)\]',s):
            for token in re.split('[,，]',group):
                val=list(map(int,re.split('[-~–—]',token)))
                for n in range(val[0],val[-1]+1):
                    if n not in order:order.append(n)
assert refs==list(range(1,80)) and order==refs,(refs,order)
def digest(p):return hashlib.sha256(p.get_pixmap(alpha=False).samples).hexdigest()
def pages(p):return [digest(pg)for pg in fitz.open(root/p)]
packet=pages('meeting/Briefing.pdf')
assert len(packet)==11 and packet==pages('meeting/Meeting.pdf')+pages('deliver/Advisor.pdf')
result=dict(pdf_sha256=hashlib.sha256((root/'deliver/Thesis.pdf').read_bytes()).hexdigest(),anonymous_fields_empty=True,question_count=10,first_citation_order_including_tables=order,guide_page_checks=page_targets,meeting_and_reply_rendering_matches=11)
(root/'print/defense_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Guide page targets, citations including tables, metadata and briefing verified.')

