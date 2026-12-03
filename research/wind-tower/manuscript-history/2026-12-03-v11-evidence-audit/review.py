from pathlib import Path
import json,re,html,csv,collections,subprocess,hashlib,math,unicodedata
import numpy as np,pandas as pd,fitz
from urllib.parse import quote,urljoin
from scipy.sparse import csr_matrix
from collections import Counter,defaultdict
o=Path('work/thesis-audit');out=Path('outputs/学位论文逐项对照');out.mkdir(exist_ok=True)
sha='0d1807d6ac967b1698af8c94ef569da9330e96b0';git=lambda path:subprocess.check_output(['git','-C','work/r57repo','show',sha+':'+path])
d=json.loads(git('public/thesis-studio/editor-data/manuscript-v8-bem.json'));owner=json.loads(git('public/thesis-studio/editor-data/owner-published-draft.json'))['patches'];reg={a['id']:a for a in json.loads(git('public/thesis-studio/figure-reference-register.json'))['figures']}
for c in d['chapters']:
 for b in c['blocks']:
  if b['id'] in owner:b['rows' if b['kind']=='table' else 'text']=owner[b['id']]['value']
src=Path('outputs/学位论文图文修订');pdf=fitz.open(next(src.glob('*.pdf')))
norm=lambda t:re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',t).lower())
paper=[norm(p.get_text()) for p in pdf];matchedrefs=set()
def cites(s):
 ans=set()
 for g in re.findall(r'[\[［]([0-9\s,，、–—~\-]+)[\]］]',s):
  for v in re.split(r'[,，、]',g):
   ns=list(map(int,re.findall(r'\d+',v)))
   if ns and 0<ns[0]<=ns[-1]<=142:ans.update(range(ns[0],ns[-1]+1))
 return ans
docs=[json.loads(p.read_bytes()) for p in sorted(o.glob('*.pages'))]; lookup={a['title']:a for a in docs}
refs={int(b['text'].split(']')[0][1:]):b['text'] for b in d['chapters'][-1]['blocks'] if re.match(r'^\[\d+\]',b.get('text',''))}
refdoc=defaultdict(list)
for n,t in refs.items():
 m=re.search(r'10\.\d{4,9}/[^\s]+',t);doi=m[0].rstrip('.。').lower() if m else ''
 for a in docs:
  if doi and doi in ''.join(a['pages'][:1]).lower().replace('\n',''):refdoc[n].append(a['id'])
refdoc[1]=[a['id'] for a in docs if a['title'].startswith('He_Zeyu')]
def by(k):return next(a for a in docs if a['title'].startswith(k))
cards={
'H':('He_Zeyu',59,'图5-7；同塔对象的分方向、分记录位移时程。输入和模型配置另行核对。'),
'M':('He_Zeyu',36,'图3-6、3-7及表3-4；塔顶归一化振型和一阶频率，复现基线与设计分支分别列示。'),
'G':('He_Zeyu',34,'表3-2；分节高度、外径、壁厚及内外层钢筋数量，可对照原型表。'),
'S':('He_Zeyu',35,'表3-3；原表标“半径”，模型使用外径，比较时注明口径。'),
'W':('Brown_2024',12,'图10；不同高程、模拟与实测、分量及统计窗。场址、机组、实测条件与本文不同。'),
'B':('He_Zeyu',21,'图2-4、2-5；动量与叶素模型几何。需保留坐标和力分量正号。'),
'J':('Compression-bending behavior',12,'图18；试件实测筋束预应力演化。与本塔固定内力截面对照的对象和加载方式不同。'),
'C':('Li_2020_IOP',4,'混凝土压缩输入与应变关系，图2。材料等级与参数的来源须逐项对应。'),
'L':('High-fidelity integrated',9,'图7；结构与整机子系统交换量。单向预计算荷载与双向耦合分别定义。'),
'I':('Ishihara_2024',15,'图23、24；停机状态下比较耦合解与向量和的沿高剪力、弯矩，并检验风震夹角。'),
'R':('Robertson_2019',9,'图3；比较极限与疲劳载荷的参数影响。本文参数网格上的最大低估量有独立定义。'),
'E':('Ji_2025',8,'图2；ERA5与观测站风速比较。嘉鱼点风速外推还须同地点、同高度观测。'),
'P':('Huang_2022',9,'图9；遗传算法收敛和结构设计变量。改变模态阶数及阻尼属于数值试验。'),
'F':('Natarajan_2022',6,'图3、4；测量与模拟的10 min等效载荷。峰值与等效疲劳载荷分开报告。'),
'K':('Stiesdal_2019',13,'图5；运行频率随工况变化及与激励频带的关系。'),
'O':('Abbas_2022',6,'图3；控制器逻辑。控制模型的预测需与运行测量分别说明。'),
'T':('Tan_2025_Engineering',22,'图21；截面受压区和扭转载荷平衡。本文接触压力与开口属于不同荷载路径下的数值量。'),
'A':('He_Zeyu',60,'图5-8；分记录塔顶前后向加速度。必须统一相对/绝对口径。'),
'X':('Berg_2011',2,'图1；载荷由一维截面映射至三维网格。合力及关于同一点的合矩均须闭合。')}
def card(k):
 pr,pg,ex=cards[k];a=by(pr);return a['title']+' · PDF '+str(pg)+' · '+ex,a['url']+'#page='+str(pg)
def classify(t,sec,ch):
 if '钢塔段分节尺寸' in t:return 'S'
 for pat,k in [(r'CDP|塑性应变|混凝土损伤','C'),(r'风震|联合响应|地震动|反应谱|风震夹角','I'),(r'Campbell|1P|3P','K'),(r'参数敏感|筛选|排名|模态截断|低估','R'),(r'开口|受压区|CAREA|接触压力|闭合|脱开|偏心距','T'),(r'预应力筋|钢绞线|预压|纵筋|环筋','J'),(r'风切变|ERA5|嘉鱼|重现期','E'),(r'Kaimal|TurbSim|湍流|风速谱','W'),(r'叶素|攻角|BEM|诱导因子','B'),(r'疲劳|雨流|Miner|DEL','F'),(r'闭环|ROSCO|控制器','O'),(r'惯量|RNA|虚功|空间质量|分区|接口','L'),(r'映射|等效节点|力矩移置','X'),(r'优化|遗传|Pareto','P'),(r'振型|特征值|模态|阻尼|频率','M'),(r'塔段|截面|几何|厚度','G'),(r'加速度','A'),(r'位移','H')]:
  if re.search(pat,t,re.I):return k
 if t!=sec and sec:return classify(sec,'',ch)
 return {'01':'H','02':'G','03':'L','04':'H','05':'R','06':'T','07':'I'}.get(ch,'H')
# Original sentence retrieval, restricted to explicitly cited papers with resolved full texts.
def terms(s):
 s=unicodedata.normalize('NFKC',s.lower());cn=re.findall(r'[\u4e00-\u9fff]{2,}',s);return set(re.findall(r'[a-z]{3,}|\d+\.\d+',s))|{v[i:i+2] for v in cn for i in range(len(v)-1)}
pageTerms={}
for a in docs:
 if a['id'] not in set(sum(refdoc.values(),[])):continue
 for i,t in enumerate(a['pages']):pageTerms[(a['id'],i)]=terms(t)
idx={a['id']:a for a in docs}
from functools import lru_cache
@lru_cache(None)
def search(t,nums):
 q=terms(t);best=(0,None,0)
 for n in nums:
  for h in refdoc[n]:
   for i,p in enumerate(idx[h]['pages']):
    term=pageTerms.get((h,i),set());hits=q&term
    if len(hits)<3 or not q:continue
    score=len(hits)/len(q)/max(1,math.log(2+len(term)))
    if score>best[0]:best=(score,h,i)
 if best[1] and best[0]>.053:
  a=idx[best[1]];return ('引文页检索候选：'+a['title']+' PDF '+str(best[2]+1),a['url']+'#page='+str(best[2]+1))
 return ('','')
issues=[
('表6-3、图6-2','结果时窗','表6-3的“5 s内”实际使用止于4.960311 s的R57_PT_RETRY。30%、40%阈值下越限17、10道。另一份R57_IMPACT_A达到5.000 s，对应19、11道；表6-1的50.55%来自后者。','分别给出求解设置、步末时刻和ODB；截至共同截止时刻4.960311 s，按已保存帧统计，两个作业分别有17/10道和17/9道达到30%/40%阈值。两作业的输出采样时刻不同。','T'),
('表3-24、图3-29','输入定义','PGA栏与台站原记录轴的较大分量吻合。EQ05为1.6154 m/s²，旋转入模后X、Z分量峰值分别为1.42169和1.44049 m/s²；EQ02也有差别。','表头注明“原记录轴两分量PGA的较大值”，并列入模X、Z峰值和台站方位。','I'),
('3.10 地震动选取','频带口径','选谱段落围绕历史一阶周期7.3937 s；设计配置频率0.16059 Hz对应6.2270 s。当前设计周期处的谱匹配误差须与历史结果分别列示。','用原七组谱在设计周期和相应检验区间重算，再报告与历史选谱的差别。','I'),
('图3-19、3.4节','验证对象','图只给原生低预压模型前两阶的X、Z主分量。相邻段落同时提到四组ElastoDyn形状函数及拟合误差。当前图的约束拟合RMSE分别为0.000705和0.000702。','区分R57两阶拟合与另一支路四阶导入。四组系数、频率、误差及其输入文件分别列明。','M'),
('图3-11、表2-5、表3-4','图表编排','真实图3-11为风速谱；3.4节另留一行同编号的阻尼图题，未绑定图件。表2-5同时用于历史剪扭和推覆结果。表3-4题名与数据之间穿插多幅图及正文。','统一表号、移动题名与表体，删除孤立图题或接回从源数据生成的阻尼图。同步更新文中指引。','W'),
('3.6及3.8节','参考资料残留','八段“证据图 E80～E87”仍以纯文本图题进入主稿，均无图件绑定。项目资料目录和用户可见的论文插图登记也存在历史条目。','将引文定位移入对照附录；正文保留具体技术判断和正式引文号。','L'),
('第3章对第4～6章','篇幅及主线','第三章从PDF第39页至107页，第四至六章从108页至121页。输入与历史软件验证占69页，三章核心结果共14页。','将软件配置、历史版本对账和通道表移至附录；正文保留输入依据、独立验证和影响结论的误差。','H'),
('7.1、7.2及摘要','模型外推','固定模态子空间合并更新是简化模型结果。1ETM_EQ05的直接积分与分量叠加差2.84×10⁻¹²检验同一线性方程；没有给出设计预压、全时程耦合整塔的预测误差。','区分算法一致性、详细纯风对照和详细联合验证；补设计平衡态及完整控制工况。','I'),
('7.2第2、3项','原创性边界','逐缝滞后属于所检短程输入。压力合力位于受压截面凸包是经典静力条件。偏心距越界直接约束线性回代，不能证明真实干缝失衡或损坏。','将监测滞后的反例与回代误差诊断分列；增加其他记录、预压力和完整塔接触压力积分。','T'),
('第5章、表5-3','验证总体','留出参数沿用相同风与地震。168行覆盖12套设定×14个组合；13.35%的加速度漏选量度的是冻结名单在参数外推时的最坏低估。','保留此结果；若主张对新输入有效，应按风种子和地震记录整体留出。','R')]
assoc={'table-6-3':0,'results-threshold':0,'ed10-fig-6-2':0,'ed10-area':0,'deg-evidence-9':0,'eq-r10-008':1,'eq-r10-009':1,'eq-r10-011':2,'eq-r10-015':2,'b0382':3,'b0384':3,'b0385':3,'b0468':4,'b0222':4,'rev25-rebar-table':4,'b0356':4,'deg-evidence-6':9}
for c in d['chapters']:
 for b in c['blocks']:
  if b.get('text','').startswith('证据图 E'):assoc[b['id']]=5
  if c['id']=='07' and b.get('text','').startswith(('（2）','（3）')):assoc[b['id']]=8
ns=pd.read_csv(o/'numeric.csv');stats=ns.groupby('block').size().to_dict()
specific={'rev2_table_03':'G','rev2_table_06':'S','b0235':'M','v11-mesh':'G','b0384':'M','b0462':'K','b0219':'M','deg26-7':'I','deg-evidence-2':'R','deg-evidence-9':'T','mesh-tab':'T','table-6-3':'T','r55-rna-006':'X','b0327':'E','deg-evidence-6':'R'}
exhibits=dict(line.split('|',1) for line in (o/'exhibits.txt').read_text(encoding='utf-8-sig').splitlines() if line.strip())
used=set()
rows=[];nblocks=0;nfig=0;ncell=0;neq=0;nsent=0
def pdfpage(t,ch):
 if len(t)<2:return ''
 lo,hi={'front':(1,4),'01':(5,9),'02':(10,38),'03':(39,107),'04':(108,114),'05':(115,117),'06':(118,121),'07':(122,len(pdf))}[ch]
 for c in [norm(t)[:50],norm(t)[:21]]:
  if len(c)<3:continue
  hits=[str(i+1) for i in range(lo-1,hi) if c in paper[i]]
  if len(hits)==1:return hits[0]
 return ''
for ch in d['chapters']:
 section='';key=ch['id'];capt='';chaptext='';prev=''
 for b in ch['blocks']:
  k=b['id'];kind=b['kind'];t=b.get('text','');nblocks+=1
  if kind in ('h1','h2','h3'):section=t
  if re.match(r'^表[\d.]+-[\da-z]+[\s　]+',t):capt=t
  isref=bool(re.match(r'^\[\d+\]',t));nums=sorted(cites(t)) if not isref else []
  if kind=='table':
   t=capt or '表格';nums=sorted(cites(t+' '+str(b['rows']))); units=[('表格行 '+str(i),json.dumps(row,ensure_ascii=False),row) for i,row in enumerate(b['rows'])];ncell+=sum(len(r) for r in b['rows'])
  elif b.get('equation_latex'):units=[('公式',b['equation_latex'],None)];neq+=1
  elif b.get('figure_asset'):units=[('图件',t,None)];nfig+=1
  elif isref or kind in ('h1','h2','h3','caption') or key=='front' and len(t)<105:units=[('参考文献' if isref else '文稿结构',t,None)]
  else:
   units=[('正文句',v,None) for v in re.split(r'(?<=[。！？；])|(?<=[.!?])\s+(?=[A-Z])|\n+',t) if v.strip()] or [('空段',t,None)];nsent+=len(units)
  matchedrefs.update(nums); basepage=pdfpage(t,key)
  for j,(typ,v,cells) in enumerate(units,1):
   if typ=='正文句':ns0=sorted(cites(v))
   else:ns0=nums
   ctx=specific.get(k) or classify((t if kind=='table' or b.get('equation_latex') else v),section,key)
   a,u=card(ctx);note='方法或物理量近邻；不能据此确认本文数值。';pg=pdfpage(v,key) if typ in ['正文句','参考文献'] else basepage
   if not pg:pg=basepage
   if typ=='图件':
    rr=reg.get(k,{});src2=rr.get('reference')
    if src2:a=src2;u=rr.get('reference_url') or rr.get('pair') or u;u=urljoin('https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/',u);note=rr.get('note') or '已有来源登记；请对照原图的对象、轴、标度和荷载。'
   if k in stats:note=f'本表有{stats[k]}项项目数值或标签回算，逐格结果见数值清单；其余字段单列。'
   if typ=='图件' or kind=='table':
    ek=re.match(r'^图[\d.]+-[\da-z]+',t).group() if typ=='图件' else k
    note=exhibits[ek]+' '+note;used.add(ek)
   if typ=='正文句' and ns0:hint,hu=search(v,tuple(ns0))
   else:hint,hu='',''
   if isref or typ in ('文稿结构','空段'):a,u,note='','','题录、章标题、目录或图表题；不作物理结论对照。'
   pr=issues[assoc[k]][2:] if k in assoc else None
   rows.append(dict(ch=key,section=section,id=k,unit=j,kind=typ,page=pg,original=v,caption=t if kind=='table' else '',citations=','.join(map(str,ns0)),peer=a,url=u,match_class=note,candidate=hint,candidate_url=hu,finding=pr[0] if pr else '',action=pr[1] if pr else ''))
assert used==set(exhibits) and len(used)==115
with (out/'逐句逐图逐表.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
ns.to_csv(out/'逐格数值复核.csv',encoding='utf-8-sig',index=False)
counts=dict(blocks=nblocks,sentences=nsent,figures=nfig,tables=sum(b['kind']=='table' for c in d['chapters'] for b in c['blocks']),cells=ncell,eq=neq,files=len(docs),checks=len(ns),rows=len(rows),resolved=sum(bool(v) for v in refdoc.values()),unused=sorted(set(refs)-matchedrefs))
print(counts)
enc=html.escape;site='https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/';page=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>学位论文逐项审查</title><style>body{max-width:1080px;margin:2em auto;padding:0 1em;font:16px/1.65 system-ui;color:#172d35}h2{margin-top:2em}a{color:#155879}td,th{padding:.45em;text-align:left;vertical-align:top;border-bottom:1px solid #ccc}table{border-collapse:collapse;width:100%}summary{cursor:pointer;font-weight:600;padding:.6em 0}article{padding:.6em 0;border-bottom:1px solid #ddd}small{color:#52636e}input{padding:.6em;width:min(90%,36em)}p{margin:.35em 0}code{overflow-wrap:anywhere}details.auto{display:none}</style><h1>学位论文逐项审查</h1><p>审查基线 '+sha[:7]+'，2026年12月3日。原文按句号、问号、分号及换行分段，表格按原行保留所有单元格；可用段落编号在正文JSON中定位。只在文本能唯一定位时显示排印页码。</p>']
page.append(f'<p>登记{nblocks}个文稿块，{nfig}幅图、{counts["tables"]}张表（{ncell}个单元格）、{neq}个独立公式。{len(ns)}项复算包含对同一字段的原文和模型双重检查；其余条目以原文线索、同类方法或项目证据缺口标示。检索库含{len(docs)}份PDF文件，文件数不作为精读篇数。</p><p><a href="逐句逐图逐表.csv">下载逐句逐图逐表清单</a>　<a href="逐格数值复核.csv">下载逐格数值复核</a></p><h2>优先处理的问题</h2>')
for i,(loc,cat,problem,fix,code) in enumerate(issues,1):
 a,u=card(code);page.append(f'<article><b>{i}. {enc(loc)}　{cat}</b><p>{enc(problem)}</p><p>{enc(fix)}</p><small>对照：<a href="{enc(u)}">{enc(a)}</a></small></article>')
page.append('<h2>逐项原文与来源</h2><p>“同类方法”说明应比较的量或方法；“引文页检索候选”是从该句所引文献的可读文本中按词项检出的原页，须核对上下文，未据此判定引用正确。工程输出须由该模型验证。公式列保留LaTeX原式。</p><input placeholder="检索原句、图号、台站、章节或段落编号" oninput="lookup(this.value)">')
for ch in d['chapters']:
 rr=[r for r in rows if r['ch']==ch['id']];page.append('<details class="chap"><summary>'+enc(ch['title'])+'</summary>')
 for r in rr:
  link=lambda label,url:'<a href="'+enc(url,quote=True)+'">'+enc(label)+'</a>' if url else enc(label)
  page.append('<article><small>'+enc(f'{r["id"]} · {r["kind"]} · {r["section"]}'+(' · PDF '+r['page'] if r['page'] else ''))+'</small><p>'+enc((r['caption']+'　' if r['caption'] else '')+r['original'])+'</p><small>'+link(r['peer'],r['url'])+' '+enc(r['match_class'])+' '+link(r['candidate'],r['candidate_url'])+'</small>'+('<p>'+enc(r['finding'])+'</p>' if r['finding'] else '')+'</article>')
 page.append('</details>')
page.append('<script>function lookup(v){for(const d of document.querySelectorAll(".chap")){let n=0;for(const a of d.querySelectorAll("article")){a.hidden=!!v&&!a.textContent.toLowerCase().includes(v.toLowerCase());if(!a.hidden)n++}d.hidden=!n;d.open=!!v&&!!n}}</script></html>')
(out/'逐项审查.html').write_text(''.join(page),encoding='utf8')
(out/'审查范围.json').write_text(json.dumps(dict(version=sha,counts=counts,source_pdfs=[dict(title=a['title'],file=a['url'],page_count=len(a['pages'])) for a in docs],findings=issues),ensure_ascii=False,indent=2),encoding='utf8')

