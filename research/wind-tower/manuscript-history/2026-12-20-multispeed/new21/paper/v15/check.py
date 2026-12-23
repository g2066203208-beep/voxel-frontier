"""Update the section and speaker indexes without modifying V14. Validate the printed edition."""
from pathlib import Path
import csv,json,hashlib,re,sys,unicodedata,zipfile
import pymupdf as fitz
from docx import Document
v=Path(__file__).resolve().parent
old=v.parent/'v14'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def norm(t):return re.sub(r'[\s\u200b]','',unicodedata.normalize('NFKC',t)).replace('−','-').replace('–','-')
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as fp:return list(csv.reader(fp))
def write(p,data):
    with p.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp,lineterminator='\n').writerows(data)
book=json.loads((v/'print/pages.json').read_bytes())
assert book['page_count']==172 and book['word']['oMath']==65 and book['word']['drawing']==95
assert not any(book[k] for k in ('missing_new_word_text','pdf_issues','toc_misses','absent_full_caption_strings','new_paragraphs_needing_review'))
md=old/'SECTION_RESULTS.md'

text=md.read_text('utf-8-sig').replace('V14','V15').replace('上一版回复及附表](../v13/meeting/Advisor-Reply.pdf)','正式回复](../../briefing13/Report.pdf)')
for pg in (99,134,163):
    text=text.replace(f'正文第 {pg-8} 页，PDF 第 {pg} 页',f'正文第 {pg-7} 页，PDF 第 {pg+1} 页')
text=text.replace('图3-41','图3-42').replace('图3-36至图3-40、表3-26至表3-32','图3-36至图3-41、表3-26至表3-32（b）')
text=text.replace('运行风样本未覆盖全部停机情形','24 m/s持续发电，控制器未启用停机程序').replace('以22 m/s样本独立核对外载合力矩，另查明K系列来源','校核22 m/s荷载传递及K系列，比较锁定风轮的偏航与方位').replace('22 m/s不进入五档风比较，K系列用于敏感性分析','70 m/s、方位角30°，偏航由0°变至+15°，112 m处外风合弯矩由30.429增至130.507 MN·m')
text=text.replace('以离散谱点检验52个候选组','以81个谱点检验52组，另用五点检验原七条记录').replace('仅为目标的70.74%和39.30%','仅为目标的70.74%和39.30%。原七条逐条任意正倍率调幅，五点最优最大偏差仍达38.62%～42.27%')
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
it[0][-1]='V15复核状态'
for row in it[1:]:

    if row[0]in ['A20','A21','A22']:row[6]+='、3.6.6图3-42及其后五点复核'
    if row[0]=='A20':row[8]+='。原七条分别调幅，8度设防时R4首阶均谱上限仅达目标57.26%'
    if row[0]=='A21':row[8]+='。改按R4首阶匹配时该短周期值降至34.99%'
    if row[0]=='A23':
        row[6]='3.6.2、3.6.4表3-32（a、b）、图3-41、'+row[6]
        row[7]+='。独立计算25、56、70 m/s锁定顺桨外荷载。70 m/s方位角30°，偏航0°与+15°的合弯矩为30.429和130.507 MN·m'
        row[8]='24 m/s未启用保护停机。停驻静态外力未用于计算连接内力与应力。风速取值为研究选择'
        row[9]='按运行、脱网、锁定分别报告。若判断停驻时法兰需求，另按相同初态传入整塔，复核上下截面及内外缘'
    if row[0]=='A36':row[8]+='。新增停驻算例仅反映交界以上风荷载'
    if row[0]=='A45':row[7]=row[7].replace('V14','V15')
write(v/'ITEMS.csv',it)
data=json.loads((v/'manuscript-advisor-v31.json').read_bytes())
blocks={b['id']:b for c in data['chapters']for b in c['blocks']}
doc=Document(v/'print/Thesis.docx')
assert [[c.text for c in ri.cells]for ri in doc.tables[46].rows]==blocks['v15-windtable']['rows']
assert len(doc.tables)==86 and len(doc.inline_shapes)==95
def txt(i):
    with fitz.open(i/'print/Thesis.pdf') as pdf:return [p.get_text() for p in pdf]
a=txt(old);b=txt(v)
diff=[]
for i,line in enumerate(a):
    j=i+(1 if i>=93 else 0)
    def strip(s):return norm(re.sub(r'^硕士学位论文\n\d+\n','',s))
    if strip(line)!=strip(b[j]):diff.append(j+1)

seen=[6,7,8,82,83,93,94,95,96,97,98,99]
assert set(diff)<=set(seen),diff
for key,item in blocks.items():
    if key.startswith('v15-') and item['kind']!='table':
        assert any(norm(item['text']) in norm(t) for t in b),key
for r in blocks['v15-windtable']['rows'][1:]:
    for val in r:assert val in b[92],val
for i,needle in [(83,'231个采样点'),(94,'73.7%'),(98,'34.99%'),(99,'锁定顺桨后')]:assert needle in norm(b[i-1]),needle
for name,oldfield in [('Thesis.docx','docx_sha256'),('Thesis.pdf','pdf_sha256')]:
    assert sha(v/'print'/name)==book[oldfield]
with zipfile.ZipFile(old/'print/Thesis.docx') as first,zipfile.ZipFile(v/'print/Thesis.docx') as second:
    images=lambda z:{hashlib.sha256(z.read(s)).hexdigest() for s in z.namelist() if s.startswith('word/media/')}
    assert images(second)==images(first)|{sha(v.parents[1]/'boundary15/parked/parked.png')}
result={'pdf_text_changed_excluding_folio':diff,'added_page':94,'visually_checked_PDF':seen,
'section_count':count,'comments':46,'table_values_verified':36,'original_word_graphics_preserved':True,
'added_figure_sha256':sha(v.parents[1]/'boundary15/parked/parked.png'),'docx_sha256':book['docx_sha256'],'pdf_sha256':book['pdf_sha256']}
print(result)
(v/'review.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
