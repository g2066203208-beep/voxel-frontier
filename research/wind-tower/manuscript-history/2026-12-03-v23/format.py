from pathlib import Path
import fitz,json
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
src=Path('outputs/学位论文修订V22')
out=src.with_name('学位论文修订V23').resolve()
out.mkdir(exist_ok=True)
ht=out/'论文全文.html'
pdf=out/next(src.glob('*.pdf')).name
s=BeautifulSoup((src/ht.name).read_text('utf8'),'html.parser')
import re, hashlib
manuscript='manuscript-v8-bem.json'
j=json.loads((src/manuscript).read_bytes())
mapping={}
for i,c in enumerate(j['chapters']):
 eqs=[b for b in c['blocks'] if b.get('equation_latex')]
 nodes=s.select('section')[i].select('.num')
 assert [b['text'] for b in eqs]==[n.get_text() for n in nodes]
 for k,b in enumerate(eqs,1):
  old=b['text'];new=f'（{i}-{k}）'
  assert old not in mapping
  mapping[old]=new
  b['equation_label']=new[1:-1]
expr=re.compile('|'.join(map(re.escape,mapping)))
def renumber(t):return expr.sub(lambda m:mapping[m.group()],t)
for n in s.body.find_all(string=expr):
 if not n.find_parent('math'):n.replace_with(renumber(str(n)))
for c in j['chapters']:
 for b in c['blocks']:
  if 'text' in b:b['text']=renumber(b['text'])
j['online_revision']['version']='V23'
def dump(name,v):(out/name).write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
dump(manuscript,j)
draft='owner-published-draft.json'
v=json.loads((src/draft).read_bytes())
v['base_sha256']=hashlib.sha256((out/manuscript).read_bytes()).hexdigest()
dump(draft,v)

style=s.new_tag('style')
s.html.append(style)
css="""
@page{size:A4;margin:35mm 32mm;@bottom-center{content:counter(page,folio);font:10.5pt "Times New Roman"}}
@page bodypage{@top-center{content:"武汉理工大学硕士学位论文";font:10.5pt SimSun;vertical-align:bottom;padding-bottom:4mm}}
section+section{page:bodypage}
body{width:146mm;max-width:100%;font:12pt/20pt "Times New Roman",SimSun,serif}
section:nth-of-type(2) p,section p{line-height:20pt}
section p.caption,figcaption{line-height:15pt}
h1{font: bold 18pt/26pt SimHei}h2{font:bold 15pt/23pt SimHei}h3{font:bold 12pt/20pt SimHei}
.toc p{line-height:17pt}.coverpage{min-height:205mm}
table{table-layout:fixed}img{height:auto}
"""
for i,sec in enumerate(s.select('section')[1:]):
 for h in sec.select('h1'):
  if h.get_text(strip=True)=='参考文献':h['style']='break-before:page'
rows=s.select('.toc p')
def roman(n):return ('I','II','III','IV','V','VI','VII','VIII','IX','X')[n-1]
start=5
with sync_playwright() as p:
 br=p.chromium.launch(executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
 page=br.new_page()
 for _ in range(5):
  labels=[' ']+[roman(i) for i in range(1,start)]+list(map(str,range(1,400)))
  style.string=css+'@counter-style folio{system:fixed 1;symbols:'+' '.join('"'+l+'"' for l in labels)+';suffix:""}'
  ht.write_text(str(s),'utf8');page.goto(ht.as_uri());page.emulate_media(media='print');page.evaluate('document.fonts.ready')
  changes=page.evaluate("""()=>Array.from(document.querySelectorAll('.expr math')).map(m=>{let e=m.closest('.expr');let w=m.getBoundingClientRect().width;let z=Math.min(1,(e.clientWidth-2)/w);return z<0.995 ? parseFloat(getComputedStyle(m).fontSize)*z : 0})""")
  if any(changes):
   for m,size in zip(s.select('.expr math'),changes):
    if size:m['style']=m.get('style','')+';font-size:'+str(size)+'px'
   continue
  page.pdf(path=pdf,prefer_css_page_size=True,print_background=True,outline=True)
  with fitz.open(pdf) as d:names=d.resolve_names()
  first=names['heading-0']['page']
  expected=[str(names[r.a['href'][1:]]['page']-first+1) for r in rows]
  if start==first and expected==[r.span.get_text() for r in rows]:break
  start=first
  for r,n in zip(rows,expected):r.span.string=n
 else:raise ValueError('pagination failed')
 br.close()
with fitz.open(pdf) as d:
 anomalies=[];blank=[];edges=[]
 for i,p in enumerate(d):
  words=p.get_text('words')
  foot=''.join(w[4] for w in words if w[1]>p.rect.height-85)
  if foot!=(labels[i].strip()):anomalies.append((i+1,foot,labels[i]))
  content=[w for w in words if 90<w[1]<p.rect.height-90]
  if not content and not p.get_images():blank.append(i+1)
  if any(w[0]<85 or w[2]>p.rect.width-85 for w in content):edges.append(i+1)
 report=dict(pages=len(d),first_chapter_physical_page=start+1,contents=len(rows),figures=len(s.select('figure')),tables=len(s.select('table')),equations=len(s.select('.equation')),references=len(s.select('.ref')),footer_errors=anomalies,empty_pages=blank,text_margin_flags=edges)
 print(report)
 assert not anomalies and not blank
 d.set_page_labels([dict(startpage=0,prefix=''),dict(startpage=1,style='R',firstpagenum=1),dict(startpage=start,style='D',firstpagenum=1)])
 d.set_toc([[1 if s.find(id=r.a['href'][1:]).name=='h1' else 2,r.a.get_text(),names[r.a['href'][1:]]['page']+1] for r in rows])
 d.save(out/'indexed.pdf')
(out/'indexed.pdf').replace(pdf)
(out/'排印核查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
