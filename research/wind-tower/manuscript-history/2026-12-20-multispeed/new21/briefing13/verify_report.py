"""Verify this report against the named V13 tables and figure sources. Run after final PDF export."""
from pathlib import Path
import csv, json, re, hashlib, zipfile, unicodedata
from docx import Document
import pymupdf as fitz
root=Path(__file__).resolve().parent
n=root.parent
def rows(f):
    with (n/f).open(encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):return ''.join(unicodedata.normalize('NFKC',s).split())
w=Document(root/'Report.docx')
md=(root/'Report.md').read_text(encoding='utf8')
pdf=fitz.open(root/'Report.pdf');assert len(pdf)==10
texts=[];pages=[]
for j,p in enumerate(pdf,1):
    s=norm(p.get_text())
    assert '\ufffd' not in s and len(s)>480
    links=[a.get('uri','')for a in p.get_links()]
    assert len(links)==3 and all('8108b5ca3c60cce5f3a04d37b2f368d5b9d2e5bf/'in v for v in links)
    for b in p.get_text('blocks'):
        assert min(b[0],b[1])>=0 and b[2]<=p.rect.width+0.25 and b[3]<=p.rect.height+0.25,(j,b[:4])
    texts.append(s);pages.append({'page':j,'characters':len(s),'images':len(p.get_image_info()),'links':len(links)})
assert pages[5]['images']==1 and pages[7]['images']==2
im=pdf[7].get_image_info()
assert abs(im[0]['bbox'][1]-im[1]['bbox'][1])<3
with zipfile.ZipFile(root/'Report.docx')as z:
    assert z.testzip() is None
    hashes={hashlib.sha256(z.read(q)).hexdigest()for q in z.namelist()if q.startswith('word/media/')}
    assert hashes=={sha(n/q)for q in ['viewerR/R100_C11.png','viewerR/R120_C11.png','paper/fig/profile35.png']}
assert len(w.inline_shapes)==3
tables=[tb for tb in w.tables if len(tb.rows)>1];assert len(tables)==12
for p in w.paragraphs:
    if p.text.strip():assert norm(p.text) in ''.join(texts),p.text[:50]
for tb in tables:
    for row in tb.rows:
        for cell in row.cells:assert norm(cell.text) in ''.join(texts),cell.text
mapping={}
for item in re.findall('^### ([0-9]{2}　.+)$',md,re.M):
    pages_found=[j for j,text in enumerate(texts,1)if norm(item) in text]
    assert len(pages_found)==1
    mapping[item[:2]]=pages_found[0]
assert list(mapping)==[f'{i:02}'for i in range(1,24)]
checks=[]
def match(i,r,j,value):
    actual=tables[i-1].cell(r,j).text
    assert actual==value,(i,r,j,value,actual)
    checks.append({'table':i,'row':r,'column':j,'value':value})
pair={(x['mm'],x['case']):x for x in rows('rated/results/five_speed.csv')}
for r,code in enumerate(['09','11','15','19','24'],1):
    v=pair['100','C'+code]
    for j,(q,dec) in enumerate([('speed_mps',3),('U_m',4),('Aa_m_s2',4),('CT_M_max_MNm',3),('plate_MPa',3)]):
        match(4,r,j,f'{float(v[q]):.{dec}f}')
pk={(q['mm'],q['case']):q for q in rows('rated/results/peaks.csv')}
for r,case in enumerate(['W11','E07','C11'],1):
    a,b=[pk[mm,case]for mm in ['100','120']]
    for j,row in enumerate([a,b],1):match(9,r,j,f"{float(row['plate_MPa']):.3f}")
    for j,k in enumerate(['plate_MPa','outer_MPa'],3):match(9,r,j,f"{abs(100*(float(b[k])/float(a[k])-1)):.2f}%")
    match(9,r,5,' → '.join(f"{float(q['plate_ratio']):.4f}"for q in [a,b]))
edge=float(a['plate_MPa'])*float(b['nominal_MPa'])/float(a['nominal_MPa'])
excess=float(b['plate_MPa'])-edge
assert f'{edge:.2f}MPa'in texts[7] and f'{excess:.2f}MPa'in texts[7]
win={(q['segment'],q['window']):q for q in rows('height13/data/window.csv')}
for r,seg in enumerate(['CSEG_01-1','CSEG_31-1'],1):
    x,y=win[seg,'all'],win[seg,'central']
    for j,(q,k)in enumerate([(x,'W'),(x,'D'),(y,'W'),(y,'D')],1):match(7,r,j,f'{float(q[k]):.3f}')
    match(7,r,5,f"{float(y['pct']):.2f}%")
ring=[q for q in rows('paper/fig/ring_profile.csv')if q['mm']=='100' and q['case']=='C11']
for r,ht in enumerate([112,160],1):
    q=next(v for v in ring if float(v['height_m'])==ht)
    match(8,r,1,f"{float(q['Aa_m_s2']):.4f} m/s²");match(8,r,2,f"{float(q['Aa_t_s']):.3f} s")
for r,T in enumerate([5,10],1):match(5,r,3,f'{(1-(1-1/T)**20)*100:.2f}%')
report={'evidence_commit':'8108b5ca3c60cce5f3a04d37b2f368d5b9d2e5bf','report_files_sha256':{k:sha(root/k)for k in ['Report.md','Report.docx','Report.pdf','make_report.py','verify_report.py']},'topic_page':mapping,'pages':pages,'tables':len(tables),'images_matched_original_bytes':len(hashes),'table_cell_checks':len(checks),'checked_cells':checks,'derived_equal_ratio_MPa':edge,'difference_MPa':excess,'qualification':'Equivalent nominal stress ratio only. Not an allowable stress or a design approval.'}
(root/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Verified',len(pages),'pages',len(mapping),'topics',len(checks),'numeric cells. Equivalent ratio',edge,excess)
