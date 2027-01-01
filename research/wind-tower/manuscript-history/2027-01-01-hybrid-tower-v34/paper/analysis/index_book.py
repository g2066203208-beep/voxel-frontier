"""Link body, original figures, bibliography and derived audit records.
python -B index_book.py V33_1 path/to/proof
"""
from pathlib import Path as P
import sys,hashlib,csv,json,re,zipfile,io,shutil,math,collections
from lxml import etree as X
from PIL import Image
import fitz
root=P(__file__).resolve().parents[2];old=P(sys.argv[1]);proof=P(sys.argv[2])
src=root/'source';ev=src/'evidence';oe=old/'source/evidence';qu=root/'quality'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 with p.open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def save(n,rows):
 with (ev/n).open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(rows)
def copy(a,b):
 b.parent.mkdir(parents=True,exist_ok=True)
 if not b.exists():shutil.copyfile(a,b)
 assert sha(a)==sha(b),b
for sub in ['paper/figsrc','paper/data']:
 for p in (old/sub).glob('*'):
  if p.is_file():copy(p,root/sub/p.name)
for t in ('standards.csv','searches.csv'):copy(oe/t,ev/t)
m=json.loads((src/'manuscript.json').read_bytes());cc=m['chapters'];block=[v for c in cc for v in c['blocks']]
counts=json.loads((ev/"layout_counts.json").read_bytes())
nm=json.loads((proof/'Thesis.numbers.json').read_bytes());dest=root/'release';d=fitz.open(dest/'Thesis.pdf')
toc=d.get_toc();ofs=toc[0][2]-1
assert ofs==7 and len(toc)==127
with zipfile.ZipFile(dest/'Thesis.docx')as z:
 assert z.testzip() is None
 a=X.fromstring(z.read('word/document.xml'))
 wlist=[(int(e.attrib['cx'])/36000,int(e.attrib['cy'])/36000)for e in a.xpath('//*[local-name()="inline"]/*[local-name()="extent"]')][1:]
 assert len(wlist)==len(nm['fig'])==counts["figure"]
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
 count=lambda expr:len(a.xpath(expr,namespaces=ns))
 targets=set(a.xpath('//w:bookmarkStart/@w:name',namespaces=ns))
 refs=a.xpath('//w:hyperlink/@w:anchor',namespaces=ns)
 assert not(set(refs)-targets)
 assert count('//w:tbl')==counts["table"] and count('//m:oMath')==counts["equations"]
 wordlinks=count('//w:hyperlink[@r:id]')
 links=[l for pg in d for l in pg.get_links()]
 assert all(0<=l['page']<len(d)for l in links if l.get('kind')==fitz.LINK_GOTO)
 info=dict(pages=len(d),numberedPages=len(d)-ofs,tocFields=len(toc),wordBookmarks=len(targets),wordInternalLinks=len(refs),wordExternalLinks=wordlinks,
  pdfInternalLinkRects=sum(l['kind']==fitz.LINK_GOTO for l in links),pdfExternalLinkRects=sum(l['kind']==fitz.LINK_URI for l in links),
  externalDestinations=len(set(l.get('uri')for l in links if l.get('uri'))),tables=count('//w:tbl'),equations=count('//m:oMath'),figures=len(wlist))
links2=read(ev/'renumbered_references.csv')
ids={int(a):int(b)for a,b,_,_ in links2[1:] if a}
bib={int(b):re.sub(r'^\[\d+\]\s*','',s)for _,b,_,s in links2[1:]}
assert len(bib)==133
pat=re.compile(r'\[(\d+(?:[,\-–]\d+)*)\]')
def expand(s):
 out=[]
 for q in s.split(','):
  z=re.split('[-–]',q);out+=list(range(int(z[0]),int(z[-1])+1))
 return list(dict.fromkeys(out))
def remap(x):
 return pat.sub(lambda t:'['+','.join(str(ids[v])for v in expand(t[1]))+']',x)
def disp(tx):return pat.sub(lambda t:'\\'+t[0],tx)
newinfo={
 'v34_pair':['按数据绘制','MPa','378个配对风震时段中两项单独加厚之和与同时加厚后的法兰外区等效应力峰值差，保留各时段原始读数。'],
 'v34_grid':['按数据绘制','MPa','八度三水准各7组地震输入，分别取改后减原塔的混凝土顶节上缘0.70 m外半壁分区轴向应力峰值和法兰外区等效应力峰值。'],
 'v34_tendon':['按数据绘制','°，MPa','25 m/s风与七度设防第7对，法兰内区及36束合力峰时的周向分布。'],
 'v34_wall_change':['Abaqus Viewer派生标量场','s，MPa','直接输入模态动力步广义坐标恢复总应力，按相同自然坐标逐点相减，按原塔控制时刻分区绘图。原图见SAME_POINT_MAPS.md。'],
 'v34_moment':['按数据绘制','s，MN·m','25 m/s风与七度设防第7对的相同时间窗，含水平效应系数对照。'],
 'v34_modes':['按数据绘制','%','前两阶在各自峰值方向的有符号投影，21对记录逐对对应。'],
 'v34_trace':['按数据绘制','s，%','原塔25 m/s风与八度罕遇第2对的四区应力相对本区峰值。'],
 'v34_wall':['按数据绘制','m，μrad','原塔八度罕遇第2对，沿弯矩方向的转角差投影。'],
 'v34_circle':['按数据绘制','°，MPa','八度设防第7对，法兰外区同一时刻的周向应力与改变量。'],
 'v34_stress_fit':['按数据绘制','MPa','同一组风震输入下的名义应力差和全时程局部峰值差，钢塔以受压为正。'],
}
oldfig=read(oe/'figures.csv');legacy={v[7]:v for v in oldfig[1:]}
fig=[oldfig[0]];tab=[read(oe/'tables.csv')[0]];eq=[read(oe/'equations.csv')[0]]
cit=[];citmap=collections.defaultdict(list)
body=['# '+m['title'],m['title_en'],'[Word](../release/Thesis.docx) · [PDF](../release/Thesis.pdf) · [图件](evidence/figures.csv) · [表格](evidence/tables.csv) · [公式](evidence/equations.csv) · [参考文献核读](evidence/bibliography.csv)']
for c in cc:
 sec=c['title'];code=c['id'];a=c['blocks'];cn=''
 for i,v in enumerate(a):
  k=v['kind'];s=v.get('text','');uid=v['id']
  if k=='title':continue
  if k in ('h1','h2','h3'):
   sec=s;cn=s.split(' ')[0] if k!='h1' else code
   if k=='h1'and code!='front':body.append('<a id="chapter-'+('refs'if s=='参考文献'else code)+'"></a>')
   body.append('#'*(int(k[1])+1)+' '+s)
   if s=='目　录':body.extend(['\n'.join('- ['+t['title']+'](#chapter-'+t['id']+')' for t in cc[1:])+'\n- [参考文献](#chapter-refs)'])
   continue
  if k=='reference':
   body.append('\\'+s)
   continue
  lines=[' | '.join(row)for row in v['rows']]if 'rows'in v else[s]
  for line in lines:
   for num in dict.fromkeys(q for t in pat.findall(line)for q in expand(t)):
    cit.append([num,cn,uid,k,line]);citmap[num].append(cn)
  if k=='keywords':
   body.append(('**关键词**　'if '混合' in s else '**Keywords**　')+s)
  elif v.get('equation_latex'):
   num=v['equation_label'];page=nm['eq'][num];lt=v['equation_latex']
   eq.append([num,code,sec,page-ofs,page,uid,lt])
   body.append('$$\n'+lt+r'\tag{'+num+'}\n$$')
  elif k in ('figure','caption'):
   typ,num=s[0],s.split('　',1)[0][1:];page=nm['fig' if k=='figure'else 'tab'][num]
   cap=[num,code,sec,s.split('　',1)[1],v['en'],page-ofs,page,uid]
   if k=='figure':
    f=src/v['figure_asset'];w,h=Image.open(f).size;stem=f.stem
    vec=src/'vector'/(stem+'.svg');has=vec.is_file()
    if uid in legacy:
     prior=legacy[uid];assert sha(f)==prior[19],(uid,stem,prior[19])
     specs=[prior[8],prior[9],remap(prior[10]),prior[11],prior[12]]
    else:
     src1,unit,note=newinfo[stem]
     assert (src/'series'/(stem+'.csv')).is_file()
     specs=[src1,unit,note,'paper/analysis/plots.py','source/series/'+stem+'.csv']
    ww,hh=wlist[len(fig)-1]
    assert abs(ww/hh*h/w-1)<.005,(f,w,h,ww,hh)
    fig.append(cap+specs+[v['figure_asset'],w,h,round(ww,3),round(hh,3),round(w*25.4/ww,1),sha(f),vec.relative_to(src).as_posix()if has else'',sha(vec)if has else''])
    im='![图'+num+']('+v['figure_asset']+')'
    body.append('['+im+']('+vec.relative_to(src).as_posix()+')'if has else im)
   else:
    tb=a[i+1];assert tb['kind']=='table';mat=tb['rows']
    assert all(len(r)==len(mat[0])for r in mat)
    note=a[i+2].get('text','') if i+2<len(a)and a[i+2].get('text','').startswith('注')else ''
    tab.append(cap+[tb['id'],len(mat),len(mat[0]),' | '.join(mat[0]),note])
   body.append('**'+disp(s)+'**  \n'+('Fig. 'if typ=='图'else 'Table ')+num+'　'+disp(v['en']))
  elif k=='table':
   def row(r):return '| '+' | '.join(disp(q).replace('|',r'\|').replace('\n','<br>')for q in r)+' |'
   mtx=v['rows']
   body.append('\n'.join([row(mtx[0]),'|'+'---|'*len(mtx[0])]+[row(r)for r in mtx[1:]]))
  else:body.append(disp(s))
for key,rows in [('figures',fig),('tables',tab),('equations',eq)]:save(key+'.csv',rows)
assert (len(fig),len(tab),len(eq))==(counts['figure']+1,counts['table']+1,counts['equations']+1)
assert list(citmap)==list(range(1,134)),list(citmap)[:25]
save('citations.csv',[read(oe/'citations.csv')[0]]+sorted(cit,key=lambda x:x[0]))
(src/'manuscript.md').write_text('\n\n'.join(body)+'\n',encoding='utf8')

added={int(uid.rsplit('-',1)[1]):int(num)for oldnum,num,uid,entry in links2[1:]if uid.startswith('v34-reference-')}
assert set(added)=={128,129,130,131,132,133}
xrefs={
 added[132]:('10.1002/suco.202100710','摘要、试验目的与结论，页1370至1384','预应力水平干接缝的大型弯剪试验','预应力和弯剪荷载引起周向不均匀传力。试验讨论了外侧变形测量的限制。','有助于说明名义压应力和局部读数的差异。试验接缝与本文钢混承托面构造不同。','https://onlinelibrary.wiley.com/doi/10.1002/suco.202100710','','期刊正文'),
 added[133]:('10.1016/j.istruc.2023.104922','摘要，文章104922','钢混组合转换构件承压机理和极限承载力','通过钢筒与夹层混凝土的接触应力分析传力，评价轴压承载力计算方法。','支持比较相邻构件的受力。轴压结果不能转用于本塔动力弯矩下的定量验算。','https://www.sciencedirect.com/science/article/pii/S2352012423010123','','期刊摘要及正文片段'),
 added[128]:('10.5194/wes-5-983-2020','第4节测量系统及4.2节','陆上风场机组的加速度、应变、转角测量','记录塔身转角和应变。利用倾角信号间接估算塔底弯矩。','支持对转角反演弯矩的讨论。研究测点与本文混塔过渡段不同。','https://wes.copernicus.org/articles/5/983/2020/','','期刊正文'),
 added[129]:('10.1016/j.engstruct.2023.115703','摘要、引言及试验参数','六个钢混组合转换构件和一个钢筋混凝土构件的轴压试验及有限元分析','研究栓钉间距、加劲板厚度与底部环向配筋等参数。','用于阐明交接部位的传力依赖构造。不能代替本文法兰的弯压试验。','https://www.sciencedirect.com/science/article/abs/pii/S0141029623001177','','期刊摘要和可读正文片段'),
 added[130]:('10.1080/00029890.1973.11993339','第615至627页，积分号下求导','积分域及被积函数变化时的求导','以积分域边界的变化解释积分的导数。','仅为数学背景。离散模型转角公式在本研究中另行推导和核验。','https://www.tandfonline.com/doi/abs/10.1080/00029890.1973.11993339','','出版信息及方法主题'),
 added[131]:('10.3390/app11188683','摘要与算例说明','2 MW机组预应力混合塔筒几何优化','采用并行更新粒子群方法进行几何参数优化。','用于区分整塔造价优化与局部增厚比较。未采用其他机组的最优厚度。','https://www.mdpi.com/2076-3417/11/18/8683','','期刊摘要及算例'),
}
bk=read(oe/'bibliography.csv');bb={ids[int(t[0])]:t for t in bk[1:]}
ph=read(oe/'passages.csv');pr={ids[int(t[0])]:t for t in ph[1:]if t[0].isnumeric()};extra=[t for t in ph[1:]if not t[0].isnumeric()]
for key,(doi,pages,obj,found,scope,link,hh,source)in xrefs.items():
 bb[key]=[key,bib[key],doi,'期刊或出版机构',source,pages,'','','https://doi.org/'+doi,link if link!='https://doi.org/'+doi else '']
 if key!=added[130]:pr[key]=[key,bib[key],pages,obj,found,scope,link,hh]
for key,v in bb.items():
 v[0]=key;v[1]=bib[key];v[6]='、'.join(dict.fromkeys(citmap[key]));v[7]=len(citmap[key])
for key,v in pr.items():v[0]=key
save('bibliography.csv',[bk[0]]+[bb[q]for q in sorted(bb)])
save('passages.csv',[ph[0]]+[pr[q]for q in sorted(pr)]+extra)
info.update(wordMinFigurePPI=min(v[18]for v in fig[1:]),vectorFigures=sum(bool(v[20])for v in fig[1:]),citationContexts=len(cit),references=len(bb),locatedPassages=len(pr),extraReading=len(extra))
(ev/'book.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
oldtext=(oe/'illustrations.md').read_text(encoding='utf-8-sig').split('## 自有图件')[0]
assert len(set(v[7] for v in fig[1:]))==counts['figure']
s=remap(oldtext)+'## 图件索引\n\n'
s+=f"共 {len(fig)-1} 幅图，保留底稿的 61 幅原图，新增 {len(fig)-62} 幅结果图。见[图名、页码及来源](figures.csv)、[表格](tables.csv)和[公式](equations.csv)。\n\n"
for row in fig[1:]:
 title='图'+row[0]+'　'+row[3]
 s+='- ['+title+'](../'+row[13]+')'
 if row[20]:s+=' [矢量图](../'+row[20]+')'
 if row[7].startswith('v34-'):s+=' [数据](../../'+row[12]+')'
 s+='\n'
(ev/'illustrations.md').write_text(s,encoding='utf8')
print(info)
