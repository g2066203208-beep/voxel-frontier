"""Audit the V16 Word and PDF review and refresh the evidence indexes."""
from pathlib import Path
import csv,hashlib,json,unicodedata,re,zipfile
from docx import Document
import pymupdf as fitz
v=Path(__file__).resolve().parent
old=v.parent/'v15'
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def rd(x):
    with x.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))
def norm(t):return re.sub(r'[\s\u200b]','',unicodedata.normalize('NFKC',t)).replace('−','-').replace('–','-')
src='manuscript-advisor-v31.json'
book=json.loads((v/'print/pages.json').read_bytes())
assert book['page_count']==173 and book['word']['oMath']==65 and book['word']['drawing']==96 and book['word']['tbl']==86
assert not any(book[k] for k in ('missing_new_word_text','pdf_issues','toc_misses','absent_full_caption_strings','new_paragraphs_needing_review'))
for p,key in [(v/src,'source'),(v/'print/Thesis.pdf','pdf'),(v/'print/Thesis.docx','docx')]:
    assert sha(p)==book[key+'_sha256']
def txt(r):
    with fitz.open(r/'print/Thesis.pdf') as pdf:
        return [norm(re.sub(r'^硕士学位论文\n\d+\n','',page.get_text())) for page in pdf]
a,b=txt(old),txt(v)
diff=[i+1+(i>=152) for i,t in enumerate(a) if t!=b[i+(i>=152)]]
print('changed',diff)
assert set(diff)<={5,6,7,8,150,151,152,164,165,166}
def blocks(r):return {k['id']:k for c in json.loads((r/src).read_bytes())['chapters'] for k in c['blocks']}
B=blocks(v);A=blocks(old)
assert set(A)<=set(B)
doc=Document(v/'print/Thesis.docx')
T=B['v14-neighbour']['rows']
assert [[c.text for c in rw.cells] for rw in doc.tables[80].rows]==T
for row in T[1:]:assert norm(''.join(row)) in b[151],row
for key,item in B.items():
    if item!=A.get(key) and item['kind']!='table':
        for t in item['text'].splitlines():
            assert norm(t) in ''.join(b),key
assert '原构造额定单风缺少相邻构件应力场' not in ''.join(b)
with zipfile.ZipFile(old/'print/Thesis.docx') as first,zipfile.ZipFile(v/'print/Thesis.docx') as second:
    images=lambda z:{hashlib.sha256(z.read(i)).hexdigest()for i in z.namelist() if i.startswith('word/media/')}
    assert images(second)==images(first)|{sha(v/'crown/c09.png')}
heads={norm(t):(pg,folio) for t,pg,folio in book['headings']}
text=(old/'SECTION_RESULTS.md').read_text('utf8').replace('V15','V16').replace('[正式回复](../../briefing13/Report.pdf)','[导师答复及本次补充](Reply.md)').replace('正文第 156 页，PDF 第 164 页','正文第 157 页，PDF 第 165 页')
updated=[];count=0
for line in text.splitlines():
    if re.match(r'^\|\d+\.',line):
        fields=line.split('|')
        pg,no=heads[norm(fields[1])]
        fields[2]=f'{no} / {pg}'
        if fields[1].startswith('5.4.5'):
            fields[4:7]=['结合部两侧同刻取值，另按轴向应力分开初态和扰动，比较混凝土与筋束弯矩投影','额定单风由两级组合逐分量分离。12对工况顶节外层轴向拉应力降幅中初态差占74.51%～90.03%，两类峰时同刻比较的筋束投影占比差均小于0.010个百分点','表5-13（a、b）、图5-9至图5-11（b）']
        line='|'.join(fields);count+=1
    updated.append(line)
assert count==104
(v/'SECTION_RESULTS.md').write_text('\n'.join(updated)+'\n','utf8')
it=rd(old/'ITEMS.csv')
assert len(it)==47
it[0][-1]='V16复核状态'
for row in it[1:]:
    row[6]={'A17':'表2-9、3.6.5及组会第4页','A23':'3.6.2、3.6.4表3-32（a、b）、图3-41、表4-17、图4-18、表5-14','A27':'六章正文与题注、组会第5～6页','A30':'六章正文及Reply.md','A31':'图4-16、图4-19、表4-14至表4-17、组会第9页','A41':'1.4、4.7、5.6、6.1及组会第18页','A42':'Reply.md和本台账','A44':'组会第18页、会前预告草稿'}.get(row[0],row[6])
    if row[0]=='A08':row[7]='研究钢混结合部，法兰内环厚度是构造变量，基础边界另行简化'
    if row[0]=='A11':row[7]+='。额定单风另补相邻构件线性分离结果，钢塔和混凝土于57 s达峰，筋束增量于237 s达峰'
    if row[0]=='A13':row[8]+='。112 m下方的顶层外侧存在轴向初拉应力，线弹性绑定不验证开裂和界面开闭'
    if row[0]=='A36':
        row[6]+='、图5-11（b）'
        row[7]+='。顶节主拉峰值在111.650 m外层。C24筋束投影占比随选帧从2.270%降至1.060%'
    if row[0]=='A37':row[7]+='。12对工况控制点轴向应力降幅中初态差占74.51%～90.03%'
    if row[0]=='A38':row[7]+='。补齐额定单风的相邻构件对照，未计作独立求解'
    if row[0]=='A45':row[7]=row[7].replace('V15','V16').replace('172页','173页').replace('95个图','96个图')
with (v/'ITEMS.csv').open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp,lineterminator='\n').writerows(it)
record=dict(changed_pages_excluding_folio=diff,added_page=153,all_existing_figures_preserved=True,table_body_cells_checked=(len(T)-1)*7,
    toc_entries=book['toc_entries'],chapters_sections=count,comments=len(it)-1,new_plot=sha(v/'crown/c09.png'),new_text_verified=True,
    changed_source_blocks=[k for k,val in B.items() if A.get(k)!=val],docx_sha256=book['docx_sha256'],pdf_sha256=book['pdf_sha256'])
(v/'review.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
print(record)
