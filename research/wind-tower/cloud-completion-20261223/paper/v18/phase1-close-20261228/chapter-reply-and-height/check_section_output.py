from validate_december import *
import lxml.etree as ET,unicodedata,shutil
def norm(s):return re.sub('[\\s\\u200b\\ufeff]','',unicodedata.normalize('NFKC',s)).replace('−','-')
f=P('Chapter_reply.docx');pdf=P('Chapter_reply_r2.pdf')
assert f.read_bytes()==P('Chapter_reply_r2.input.docx').read_bytes()
tx=[norm(v)for v in read_pdf(pdf)];assert len(tx)==11
assert not json.loads(P('panels_Chapter_reply_r2/overlap.json').read_text('utf8'))
with zipfile.ZipFile(f)as z:
 assert z.testzip()==None
 x=ET.fromstring(z.read('word/document.xml'))
 pars=[''.join(n.text or ''for n in el.iter('{*}t'))for el in x.iter('{*}p')]
 missed=[t for t in pars if t and not any(norm(t)in p for p in tx)]
 assert len(pars)>500 and not missed,missed[:3]
rows=readcsv(P('section_86.csv'));assert len(rows)==86
for row in rows:
 assert any(all(norm(s)in t for s in [row['节号']+row['章节'],row['方法'],row['当前证据'],row['待办或限制']]) for t in tx),row
assert len(readcsv(P('D05_profiles.csv')))==861 and len(readcsv(P('D05_15checks.csv')))==15
D=P('D:/WT52/导师汇报_20261228')
final={}
for a,fn in [(pdf,'梁宇_分章分节回复与计划_12月28日.pdf'),(f,'梁宇_分章分节回复与计划_12月28日.docx'),(P('README.md'),'第13版汇报与导师意见核对.md'),(P('topics.csv'),'topics.csv'),(P('slides.csv'),'slides.csv'),(P('verification.json'),'verification.json'),(P('section_86.csv'),'分节工作清单_86项.csv'),(P('tower_D05_profile.pdf'),'三类作用沿高响应_D05.pdf')]:
 b=D/fn
 if not b.exists():shutil.copy2(a,b)
 assert sha(b)==sha(a)
 final[fn]=sha(a)
P('section_output_check.json').write_text(json.dumps(dict(pages=len(tx),nonempty_paragraphs=sum(bool(z)for z in pars),missing=missed,rows=86,flags=0,files=final),indent=2,ensure_ascii=False)+'\n','utf8')
print(len(tx),len(pars),len(missed),len(rows))
