from pathlib import Path
import base64,json,io,csv,hashlib,collections,re,math
from bs4 import BeautifulSoup
import fitz,numpy as np, matplotlib.pyplot as plt
from playwright.sync_api import sync_playwright
src=Path('work/degree_publish_v10.py').read_text('utf-8-sig')
exec(src[:src.index('tip=git')].replace('degree-v10.index','ch4-typeset.index').replace("'http.version=HTTP/1.1'","'http.version=HTTP/1.1','-c','http.postBuffer=157286400'"))
parent=git('rev-parse','origin/main').decode().strip();assert parent.startswith('74f812e');tip=git('rev-parse','0a08833').decode().strip()
pub='public/thesis-studio/';f=pub+'editor-data/manuscript-v8-bem.json'
def read(k):return git('show',tip+':'+k)
def dump(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def rows(n):return csv.DictReader(io.StringIO(read('research/wind-tower/experiments/T062/recomputed-load-fatigue/'+n).decode('utf-8-sig')))
j=json.loads(read(f));c=j['chapters'][4];bs=c['blocks'];blobs={};out=Path('outputs/学位论文修订V25').resolve();out.mkdir(exist_ok=True)
ledger=collections.defaultdict(list)
for r in rows('03_RAINFLOW_CYCLE_LEDGER_RECOMPUTED.csv'):ledger[r['case_id'],r['channel']].append([float(r['range'])/1000,float(r['count'])])
errors=[]
for r in rows('05_LOAD_DEL_M4_ALL36_RECOMPUTED.csv'):
 x,n=np.array(ledger[r['case_id'],r['channel']]).T
 errors.append(abs((sum(n*x**4)/1e5)**.25*1000-float(r['DEL'])))
assert len(errors)==72 and max(errors)<1e-7
x,n=np.array(ledger['U11p4_ETM_S04','TwrBsMyt']).T
edges=np.arange(0,np.ceil(x.max()/50)*50+1,50);cent=(edges[1:]+edges[:-1])/2
a=np.histogram(x,edges,weights=n)[0];w=n*x**4;b=np.histogram(x,edges,weights=w)[0]
fig,axs=plt.subplots(2,1,figsize=(6.3,4),sharex=True,layout='constrained')
plt.rcParams['font.sans-serif']=['Microsoft YaHei']
for ax,y,label in zip(axs,[100*a/a.sum(),100*b/b.sum()],['循环数占比 / %','四次方加权贡献 / %']):
 ax.bar(cent,y,width=42,color='#325c78');ax.set_ylabel(label,fontfamily='Microsoft YaHei');ax.grid(axis='y',alpha=.2)
axs[1].set_xlabel('塔底弯矩循环范围 / (MN·m)',fontfamily='Microsoft YaHei');axs[1].set_xticks(edges)
buf=io.BytesIO();fig.savefig(buf,format='png',dpi=250);cap='图4-8　控制记录塔底弯矩循环范围与等效载荷贡献（11.4 m/s，ETM，第4号种子，塔底y向弯矩）';file='thesis-figures/图4-8 塔底弯矩循环谱.png';blobs[pub+file]=buf.getvalue()
i=next(i for i,z in enumerate(bs) if z.get('text','').startswith('4.6 '))
k=int(b.argmax());t=f'以50 MN·m为组距，逐循环统计次数及其对Σnᵢ(ΔMᵢ)⁴的贡献。图4-8中，{edges[k]:.0f}～{edges[k+1]:.0f} MN·m组占总循环数的{100*a[k]/a.sum():.2f}%，贡献加权总量的{100*b[k]/b.sum():.2f}%。组内直接累加原始循环范围的四次方，保留剩余半循环的权重。该分布描述载荷谱，材料损伤还取决于局部应力与材料疲劳曲线。'
bs[i:i]=[dict(id='fat24-range',kind='text',text=t,style='Normal'),dict(id='fat24-fig',kind='figure',text=cap,figure_asset='./'+file,figure_caption_match=cap,style='图题')]
# Attach citations and bibliography verified in the journal articles.
for z in bs:
 if 'Zhao等' in z.get('text',''):z['text']=z['text'].replace('Zhao等','Zhao等[142]')
 if 'Qu等' in z.get('text',''):z['text']=z['text'].replace('Qu等','Qu等[143]')
refs=['[142] ZHAO et al. Fatigue Life Evaluation of Wind Turbine Tower Based on Measured Data[J]. Advances in Civil Engineering, 2023, 2023: 1100725. DOI: 10.1155/2023/1100725.','[143] QU et al. Fatigue Life Evaluation of a Steel–Prestressed Concrete Hybrid Tower Under Prestress Relaxation Using a Bidirectionally Coupled Damage Model and Neural Network Surrogate[J]. Buildings, 2026, 16(19): 3854. DOI: 10.3390/buildings16193854.']
refs[0]=refs[0].replace('ZHAO et al.','ZHAO Y, LI X, WANG X, et al.')
refs[1]=refs[1].replace('QU et al.','QU C, MIAO P, LI C, et al.')
j['online_revision']['version']='V25'
for k,tref in enumerate(refs):j['chapters'][-1]['blocks'].append(dict(id=f'fat24-ref{k}',kind='text',text=tref,style='Normal'))
s=BeautifulSoup(Path('outputs/学位论文修订V23/论文全文.html').read_text('utf8'),'html.parser');sec=s.select('section')[4]
old=sec.h1.get_text();sec.h1.string=c['title'];s.select_one('.toc a[href="#'+sec.h1['id']+'"]').string=c['title']
for z in j['chapters'][0]['blocks']:
 if z.get('text')==old:z['text']=c['title']
for t in refs:
 tag=s.new_tag('p',attrs={'class':'ref'});tag.string=t;s.select('section')[-1].append(tag)
pos=s.select_one('.toc a[href="#'+sec.select('h2')[-1]['id']+'"]').parent
for z in bs[next(i for i,z in enumerate(bs) if z.get('text','').startswith('4.5 ')):]:
 text=z['text'];kind=z['kind'];tag=s.new_tag({'h2':'h2','figure':'figure'}.get(kind,'p'))
 if kind=='figure':
  path=pub+z['figure_asset'][2:];img=s.new_tag('img',src='data:image/png;base64,'+base64.b64encode(blobs[path] if path in blobs else read(path)).decode(),alt=text);tag.append(img);capt=s.new_tag('figcaption');capt.string=text;tag.append(capt)
 else:tag.string=text
 sec.append(tag)
 if kind=='h2':
  tag['id']=z['id'];row=s.new_tag('p');anchor=s.new_tag('a',href='#'+z['id']);anchor.string=text;row.append(anchor);num=s.new_tag('span');num.string='0';row.append(num);pos.insert_after(row);pos=row
# Use the same print layout and verify all bookmarks and page numbers.
clock_data=read(pub+'primary-data/ntm18-annual-clock.csv') if False else Path('work/ch4fat/ntm18-annual-clock.csv').read_bytes()
assert hashlib.sha256(clock_data).hexdigest()=='ef2be95dc831b217cd02f9fad3a2d2ff40eeec7509786a2d6aa2d4e7e47891c8'
cl=list(csv.DictReader(io.StringIO(clock_data.decode('utf-8-sig'))))
era=list(csv.DictReader(io.StringIO(read(pub+'primary-data/era5-wind-bins.csv').decode('utf-8-sig'))))
assert len(cl)==len({r['case_id'] for r in cl})==18
bins=sorted({int(r['bin_lower_mps']) for r in cl})
h={};q={}
for low in bins:
 records=[r for r in cl if int(r['bin_lower_mps'])==low];assert len(records)==6
 h[low]=float(era[low]['equivalent_annual_hours_8760']);q[low]=0.
 for r in records:
  repeats=float(r['annual_600s_block_repeats_per_seed'])
  assert abs(repeats-h[low])<1e-7 and '_NTM_' in r['case_id']
  ranges,counts=np.array(ledger[r['case_id'],'TwrBsMyt']).T
  q[low]+=repeats*sum(counts*ranges**4)
total=sum(h.values());qt=sum(q.values())
annual=[['风速区间 / (m·s⁻¹)','年等效小时 / h','塔底y向弯矩四次方和占比 / %']]+[[f'{low}～{low+1}',f'{h[low]:.3f}',f'{100*q[low]/qt:.3f}'] for low in bins]
note=f'2005—2025年ERA5衍生轮毂高度风速频数表共含{sum(int(r["hours"]) for r in era):,}个小时。已有正常湍流记录覆盖9～10、11～12和19～20 m/s三个风速箱，每箱含6个随机种子，单条有效时长600 s。三个箱合计折合{total:.2f} h/年，占全年{100*total/8760:.2f}%。表4-4按各箱年小时数等权分配给箱内种子，逐循环累加塔底y向弯矩范围的四次方。'
result=f'在这三个风速箱内，9～10 m/s箱的年小时数占{100*h[9]/total:.2f}%，对加权四次方和的贡献为{100*q[9]/qt:.2f}%。两列分别反映风况出现时间和循环载荷强度。统计量仅覆盖三个风速箱，且未区分机组实际可利用率与风向条件；将其外推为构件全年损伤会遗漏其他工况及截面局部应力转换。'
sec=s.select('section')[4]
anchor=next(x for x in sec.select('h2') if x.get_text().startswith('4.8 '))
i=next(i for i,z in enumerate(bs) if z.get('text','').startswith('4.8 '))
for off,(kind,txt) in enumerate([('text',note),('caption','表4-4　已有正常湍流样本的风速箱年小时数及载荷谱贡献'),('table',''),('text',result)]):
 z=dict(id=f'fat25-bin-{off}',kind=kind,style='Normal',text=txt,has_math=False,has_media=False)
 tag=s.new_tag('table' if kind=='table' else 'p')
 if kind=='table':
  z['rows']=annual
  for k,values in enumerate(annual):
   tr=s.new_tag('tr')
   if k<2:
    group=s.new_tag('thead' if not k else 'tbody');tag.append(group)
   group.append(tr)
   for v in values:
    td=s.new_tag('th' if not k else 'td');td.string=v;tr.append(td)
 else:
  tag.string=txt
  if kind=='caption':tag['class']='caption'
 anchor.insert_before(tag);bs.insert(i+off,z)
print(annual,note,result,flush=True)

ht=out/'论文全文.html';pdf=out/next(Path('outputs/学位论文修订V23').glob('*.pdf')).name
style=s.new_tag('style');s.html.append(style)
fmt=Path('work/v23/format.py').read_text('utf8')
extra=s.new_tag('style');extra.string='section:nth-of-type(5) h1{text-wrap:balance}section:nth-of-type(5) table{break-inside:avoid}section:nth-of-type(5) .caption{break-after:avoid}';s.html.append(extra)
exec(fmt[fmt.index('css="""'):])
with fitz.open(pdf) as doc:
 toc=doc.get_toc();a=next(r[2]-1 for r in toc if r[1]==c['title']);b=next(r[2]-1 for r in toc if r[1].startswith('第五章'))
 from PIL import Image,ImageDraw
 sheet=Image.new('RGB',(4*282,((b-a+3)//4)*405),'white');audit=[]
 for idx in range(a,b):
  pg=doc[idx];pix=pg.get_pixmap(matrix=fitz.Matrix(.46,.46));im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);sheet.paste(im,((idx-a)%4*282,(idx-a)//4*405));assert pg.get_text().count('武汉理工大学硕士学位论文')==1
  audit.append(dict(page=pg.get_label(),images=len(pg.get_images()),words=len(pg.get_text('words'))))
 sheet.save(out/'第四章逐页预览.jpg')
 ext=fitz.open();ext.insert_pdf(doc,from_page=a,to_page=b-1);ext.save(out/'第四章.pdf')
 report.update(chapter_pages=audit,DEL_max_difference_kNm=max(errors),load_spectrum_result=next(z["text"] for z in bs if z["id"]=="fat24-range"))
blobs[f]=dump(j);of=pub+'editor-data/owner-published-draft.json';ov=json.loads(read(of));ov['base_sha256']=hashlib.sha256(blobs[f]).hexdigest();blobs[of]=dump(ov)
for path in [ht,pdf,out/'第四章.pdf']:blobs[pub+'downloads/'+path.name]=path.read_bytes()
wb=pub+'manuscript-workbench.html';blobs[wb]=read(wb).decode().replace('V23 历史排印稿（第四章修订前）','学位论文 V25 全文').encode()
rp='research/wind-tower/manuscript-history/2026-12-04-chapter4/'
blobs[rp+'逐页核查.json']=dump(report);blobs[rp+'第四章逐页预览.jpg']=(out/'第四章逐页预览.jpg').read_bytes();print(a,b,t,flush=True)
import pickle
with open(out/'publish.tmp','wb') as stream:pickle.dump(blobs,stream)

blobs[rp+'windbins.py']=Path('work/ch4fat/windbins.py').read_bytes();tip=parent
blobs={k:v for k,v in blobs.items() if k.endswith('windbins.py') or git('show',tip+':'+k)!=v}
exec(src[src.index("git('read-tree'"):].replace('degree-v10-sha.txt','ch4-v25-sha.txt').replace('Publish typeset seven-chapter wind and seismic thesis with recovered equations and verified result exhibits','Quantify coverage and annual weighting of available normal turbulence load spectra'))
