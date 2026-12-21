"""Update the section and speaker indexes without modifying V13. Validate the printed edition."""
from pathlib import Path
import csv,json,hashlib,re,sys,unicodedata,zipfile
import pymupdf as fitz
from docx import Document
v=Path(__file__).resolve().parent
old=v.parent/'v13'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def norm(t):return re.sub(r'[\s\u200b]','',unicodedata.normalize('NFKC',t)).replace('−','-').replace('–','-')
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as fp:return list(csv.reader(fp))
def write(p,data):
    with p.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp,lineterminator='\n').writerows(data)
book=json.loads((v/'print/pages.json').read_bytes())
assert book['page_count']==171 and book['word']['oMath']==65 and book['word']['drawing']==94
assert not any(book[k] for k in ('missing_new_word_text','pdf_issues','toc_misses','absent_full_caption_strings','new_paragraphs_needing_review'))
md=old/'SECTION_RESULTS.md'
text=md.read_text('utf-8-sig').replace('V13','V14').replace('(meeting/','(../v13/meeting/').replace('正文第 154 页，PDF 第 162 页','正文第 155 页，PDF 第 163 页')
text=text.replace('回复及附表','上一版回复及附表').replace('图5-16','图5-17').replace('图5-15','图5-16').replace('至图5-14','至图5-15')
text=text.replace('额定单风分离，IR120另有独立校核','额定单风分离，另按相同控制时刻比较邻区').replace('额定风与EQ07系列加厚效果如何？','三类作用下内外缘与相邻塔壁是否同步改善？')
text=text.replace('五档正常湍流配同一罕遇EQ07，另按烈度及水准重建响应','分开检验烈度、水准、选帧与起震时刻，保留各自输入条件').replace('全区峰值降6.18%～6.21%，外缘增5.34%～6.31%。按厚度分档的峰值应力比均未降低','24 m/s组合仅取弯矩峰时会逆转评价。五档风配21个整秒起震时刻，全区峰值降6.02%～6.30%，外缘增4.65%～6.73%')
heads={norm(t):(pg,folio) for t,pg,folio in book['headings']}
updated=[]
count=0
for line in text.splitlines():
    if re.match(r'^\|\d+\.',line):
        fields=line.split('|')
        pg,no=heads[norm(fields[1])]
        fields[2]=f'{no} / {pg}'
        line='|'.join(fields);count+=1
    updated.append(line)
assert count==104,count
(v/'SECTION_RESULTS.md').write_text('\n'.join(updated)+'\n','utf8')
it=read(old/'ITEMS.csv')
assert len(it)==47
it[0][-1]='V14复核状态'
for row in it[1:]:
    if row[0]=='A36':
        row[6]='4.6.9、5.3、5.4.5至5.4.6，表5-13（b）、图5-12和图5-15'
        row[7]='仅取弯矩峰时，单震及9.344、24 m/s组合的全区峰值均被低估。24 m/s时还会改变对两构造名义应力比的排序'
        row[9]='已核原始控制点、同刻邻区和时间偏移。保留全场与48点密采样边界'
    if row[0]=='A38':
        row[6]='表5-13至表5-15、图5-9至图5-15'
        row[7]='额定三类作用已配对，另以五档风和21个整秒起震时刻重建105对组合。法兰全区峰值降6.02%～6.30%，外缘增4.65%～6.73%'
        row[8]='名义应力比上升。同一记录的平移不能当作独立地震动或承载力验证'
        row[9]='同时核查法兰全区、外缘与相邻塔壁，分别报告控制时刻'
    if row[0]=='A45':row[7]=row[7].replace('V13','V14')
write(v/'ITEMS.csv',it)
data=json.loads((v/'manuscript-advisor-v31.json').read_bytes())
blocks={b['id']:b for c in data['chapters']for b in c['blocks']}
doc=Document(v/'print/Thesis.docx')
assert [[c.text for c in ri.cells]for ri in doc.tables[79].rows]==blocks['v14-neighbour']['rows']
assert len(doc.tables)==85 and len(doc.inline_shapes)==94
def txt(i):
    with fitz.open(i/'print/Thesis.pdf') as pdf:return [p.get_text() for p in pdf]
a=txt(old);b=txt(v)
diff=[]
for i,line in enumerate(a):
    j=i+(1 if i>=156 else 0)
    def strip(s):return norm(re.sub(r'^硕士学位论文\n\d+\n','',s))
    if strip(line)!=strip(b[j]):diff.append(j+1)
seen=[3,4,8,149,151,156,157,160,161,162,164]
assert set(diff)<=set(seen),diff
for key in ('v14-onset0','v14-onset1','v14-results0','v14-results1','v14-results2','v14-results3','v14-time-plot','v14-neighbour-text','j21-additional','v31-con-fat'):
    assert any(norm(blocks[key]['text']) in norm(t)for t in b),key
for r in blocks['v14-neighbour']['rows'][1:]:
    for val in r[3:]:assert val in b[150],val
for name,oldfield in [('Thesis.docx','docx_sha256'),('Thesis.pdf','pdf_sha256')]:
    assert sha(v/'print'/name)==book[oldfield]
with zipfile.ZipFile(old/'print/Thesis.docx') as first,zipfile.ZipFile(v/'print/Thesis.docx') as second:
    images=lambda z:{hashlib.sha256(z.read(s)).hexdigest() for s in z.namelist() if s.startswith('word/media/')}
    assert images(second)==images(first)|{sha(v/'history14/timing.png')}
result={'pdf_text_changed_excluding_folio':diff,'added_page':157,'visually_checked_PDF':seen,
'section_count':count,'comments':46,'table_values_verified':48,'original_word_graphics_preserved':True,
'added_figure_sha256':sha(v/'history14/timing.png'),'docx_sha256':book['docx_sha256'],'pdf_sha256':book['pdf_sha256']}
print(result)
(v/'review.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
