"""Link body, original figures, bibliography and derived audit records.
python -B index_book.py V32_print path/to/proof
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
nm=json.loads((proof/'Thesis.numbers.json').read_bytes());dest=root/'release';d=fitz.open(dest/'Thesis.pdf')
toc=d.get_toc();ofs=toc[0][2]-1
assert ofs==7 and len(toc)==127
with zipfile.ZipFile(dest/'Thesis.docx')as z:
 assert z.testzip() is None
 a=X.fromstring(z.read('word/document.xml'))
 wlist=[(int(e.attrib['cx'])/36000,int(e.attrib['cy'])/36000)for e in a.xpath('//*[local-name()="inline"]/*[local-name()="extent"]')][1:]
 assert len(wlist)==len(nm['fig'])==61
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
 count=lambda expr:len(a.xpath(expr,namespaces=ns))
 targets=set(a.xpath('//w:bookmarkStart/@w:name',namespaces=ns))
 refs=a.xpath('//w:hyperlink/@w:anchor',namespaces=ns)
 assert not(set(refs)-targets)
 assert count('//w:tbl')==77 and count('//m:oMath')==107
 wordlinks=count('//w:hyperlink[@r:id]')
 links=[l for pg in d for l in pg.get_links()]
 assert all(0<=l['page']<len(d)for l in links if l.get('kind')==fitz.LINK_GOTO)
 info=dict(pages=len(d),numberedPages=len(d)-ofs,tocFields=len(toc),wordBookmarks=len(targets),wordInternalLinks=len(refs),wordExternalLinks=wordlinks,
  pdfInternalLinkRects=sum(l['kind']==fitz.LINK_GOTO for l in links),pdfExternalLinkRects=sum(l['kind']==fitz.LINK_URI for l in links),
  externalDestinations=len(set(l.get('uri')for l in links if l.get('uri'))),tables=count('//w:tbl'),equations=count('//m:oMath'),figures=len(wlist))
links2=read(ev/'renumbered_references.csv')
ids={int(a):int(b)for a,b,_,_ in links2[1:] if a}
bib={int(b):re.sub(r'^\[\d+\]\s*','',s)for _,b,_,s in links2[1:]}
assert len(bib)==127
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
 'modes90':['Abaqus原生振型排版','归一振型','从原模型导出六阶振型，保留各自的图例及变形倍率。','m90_mode_06.png|m90_mode_07.png|m90_mode_10.png|m90_mode_14.png|m90_mode_16.png|m90_mode_19.png|modal_heights.csv'],
 'mode_compare':['按数据绘制','阶次与m','比较21对地震记录下峰时投影最大的阶次和高程，标出振型与加速度峰值位置的差异。','modal_sites.csv|modal_summary.csv|modal_control.csv|modal_crosscheck.csv'],
 'interval_check':['按数据绘制','倍率与相对低估率','比较网格内的条件响应及连续校核。','gap_curve.csv'],
 'flange19':['Abaqus原生云图排版','MPa','同一输入126 s。两行使用不同量程。峰值来自积分点。','p23_A100_C19_126_FLANGE_SOLID.png|p23_IR120_C19_126_FLANGE_SOLID.png|p23_A100_C19_126_FLANGE_SOLID_outer.png|p23_IR120_C19_126_FLANGE_SOLID_outer.png|p23_results.csv'],
 'joint_field':['Abaqus原生云图排版','MPa','平衡态与同点增量合成。下图在对应积分点上取最大主应力之差。','C96A_WE_C31.png|C96_WE_diff_C31.png'],
 'flange_zone':['按数据绘制','MPa','法兰外区峰值及体积均值的差，组合工况第237帧。','volume_terms.csv'],
 'joint_profile':['按数据绘制','mm与MPa','与原控制点对应的六层法兰厚向截线，每条含12个积分点。','thickness_check.csv']}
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
     src1,unit,note,inputs=newinfo[stem]
     specs=[src1,unit,note,'paper/analysis/plots.py',' | '.join('paper/data/'+p for p in inputs.split('|'))]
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
assert (len(fig),len(tab),len(eq))==(62,78,108)
assert list(citmap)==list(range(1,128)),list(citmap)[:25]
save('citations.csv',[read(oe/'citations.csv')[0]]+sorted(cit,key=lambda x:x[0]))
(src/'manuscript.md').write_text('\n\n'.join(body)+'\n',encoding='utf8')

xrefs={45:('10.3969/j.issn.1001-0505.2025.03.011','第716—725页，特别是表6与图12—14','风震作用下钢与预应力混凝土混塔整体响应和局部材料替换','已有研究识别混凝土薄弱段，采用超高性能混凝土调整并比较响应及损伤。','局部换材已有先例。本文另检验同刻内力贡献、相邻构件应力及峰值位置。','https://doi.org/10.3969/j.issn.1001-0505.2025.03.011','5f151bccd6e39a09a77af89173373c64395d9046b6df6f8c8ca1cf4559460daa'),
59:('10.4230/LIPIcs.SEA.2017.7','第4.1节，Lemma 7(ii)','相对损失约束下的代表集','对每个方向保留满足损失上限的候选集合并要求代表集与其相交。','限误差选代表集已有先例。本文处理既定风震组合中不同时间步长下的弯矩和局部应力。','https://users.cs.duke.edu/~pankaj/publications/papers/regret.pdf',''),
117:('10.1137/1021091','定理2.2，式（2.2）与式（2.3）','最小改变量与割线约束','在指定约束和范数下构造对给定矩阵的最小修正。','用于界定局部校准的数学来源，不能证明工程预测先验可靠。','https://www.math.unm.edu/~vageli/courses/Ma576/Broyden/dennis_schnabel79.pdf','')}
bk=read(oe/'bibliography.csv');bb={ids[int(t[0])]:t for t in bk[1:]}
ph=read(oe/'passages.csv');pr={ids[int(t[0])]:t for t in ph[1:]if t[0].isnumeric()};extra=[t for t in ph[1:]if not t[0].isnumeric()]
for key,(doi,pages,obj,found,scope,link,hh)in xrefs.items():
 bb[key]=[key,bib[key],doi,'期刊或出版机构','原文定位核读',pages,'','','https://doi.org/'+doi,link if link!='https://doi.org/'+doi else '']
 pr[key]=[key,bib[key],pages,obj,found,scope,link,hh]
for key,v in bb.items():
 v[0]=key;v[1]=bib[key];v[6]='、'.join(dict.fromkeys(citmap[key]));v[7]=len(citmap[key])
for key,v in pr.items():v[0]=key
save('bibliography.csv',[bk[0]]+[bb[q]for q in sorted(bb)])
save('passages.csv',[ph[0]]+[pr[q]for q in sorted(pr)]+extra)
info.update(wordMinFigurePPI=min(v[18]for v in fig[1:]),vectorFigures=sum(bool(v[20])for v in fig[1:]),citationContexts=len(cit),references=len(bb),locatedPassages=len(pr),extraReading=len(extra))
(ev/'book.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
s=(oe/'illustrations.md').read_text(encoding='utf-8-sig').replace('54幅图。26幅保留既有模型、云图与计算结果原图。26幅用脚本绘制','61幅图。29幅为既有模型、原生振型、云图及计算结果。30幅用脚本绘制')
s+='\n新增图2-9为原生振型。图4-9、4-13和图5-13、5-14为响应数据图。图5-8、5-12保留原生Abaqus图及色标。图5-8对照同一时刻两个设计的全板及外区，积分点值另注。图5-12第二幅为同一时刻对应积分点最大主应力之差。见[排图脚本](../../paper/analysis/plots.py)。\n'
(ev/'illustrations.md').write_text(s,encoding='utf8')
print(info)
