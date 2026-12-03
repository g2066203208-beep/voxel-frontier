from pathlib import Path
import json,re,shutil
old=Path('outputs/学位论文修订V21');o=Path('outputs/学位论文修订V22');o.mkdir(exist_ok=True)
shutil.copytree(old/'figures',o/'figures',dirs_exist_ok=True)
base,overlay='manuscript-v8-bem.json','owner-published-draft.json'
d=json.loads((old/base).read_bytes());e=json.loads((old/overlay).read_bytes())
rx=re.compile('simpack|simbeam|rotorblade generator|SIMDB',re.I)
rep={'deg-evidence-40':'3.6.6 确定性风震工况矩阵与数值闭合','b0156':'1.3.3 风轮柔性与变桨载荷','b0159':'AeroDyn按叶素位置计算入流和气动力[121]。气动力模型的空间分辨率及叶片变形对载荷预测的影响见文献[123,125]。','b0162':'本文采用OpenFAST—ROSCO计算两类湍流条件下的整机响应，再将同步风载时程施加于Abaqus塔架。','b0366':'3.4.1 Abaqus塔架模型与OpenFAST整机模型','b0368':'Abaqus模型包含混凝土塔段、钢塔段、普通钢筋、预应力筋及连接构件，上部风轮和机舱用B31梁、集中质量及转动惯量等效。OpenFAST—ROSCO模型用于计算整机气动弹性响应。两套模型在相同参考点和坐标轴下比较塔顶质量属性及六分量载荷。','b0476':'表3-11给出DTU公开HAWC2实现、Abaqus等效模型和OpenFAST模型的RNA质量。报告值673 998.5 kg采用不同组件范围，比较时分别列出各模型计入的部件。','deg26-3':'3.6.6 确定性风震工况矩阵与数值闭合'}
ids={f'deg-evidence-{i}' for i in range(35,39)}|{'b0909','b0910'}
ch=d['chapters'][3]['blocks'];a=next(i for i,b in enumerate(ch) if b['id']=='b0539');z=next(i for i,b in enumerate(ch) if b['id']=='eq-r10-001')
ids.update(b['id'] for b in ch[a:z] if b['id'] not in ['b0623','b0625','b0626'])
rep['b0203']=next(b['text'] for c in d['chapters'] for b in c['blocks'] if b['id']=='b0203').split('对于柔性RNA')[0].strip()
kept=[b for b in ch if b['id'] in ('b0623','b0625','b0626')]
ch[:]=[b for b in ch if b not in kept]
pos=next(i for i,b in enumerate(ch) if b['id']=='b0368')+1
ch[pos:pos]=kept
rep['b0626']='式中，A、B为同一力系的两个参考点，rBA为从B指向A的位矢，F为合力。转换参考点时合力保持不变，合矩需计入力臂项。'
def cite(m):
 parts=[]
 for item in re.split('[,，、]',m[1]):
  ab=re.split('[–—-]',item.strip());lo=int(ab[0]);hi=int(ab[-1])
  if not (1<=lo<=hi<=143):return m[0]
  vals=[i if i<109 else i-2 for i in range(lo,hi+1) if i not in (109,110)]
  if vals:parts.append(str(vals[0]) if len(vals)==1 else f'{vals[0]}–{vals[-1]}')
 return '['+','.join(parts)+']' if parts else ''
def rewrite(s,chapter):
 s=re.sub(r'\[(\d+(?:\s*[–—,，、-]\s*\d+)*)\]',cite,s)
 s=re.sub(r'表3-(2[4-7])(?!\d)',lambda m:'表3-'+str(int(m[1])-6),s)
 s=re.sub(r'(?<![\d.])3\.(10|11)(?=\s|节|\.\d|章)',lambda m:'3.'+str(int(m[1])-4),s)
 return s
for c in d['chapters']:
 c['blocks']=[b for b in c['blocks'] if b['id'] not in ids]
 for b in c['blocks']:
  i=b['id'];patch=e['patches'].get(i,{})
  t=rep.get(i,patch.get('value',b.get('text','')))
  for k in ('text','figure_caption_match'):
   if k in b:b[k]=rewrite(t if k=='text' else b[k],c['id'])
  if patch and 'value' in patch:patch['value']=b['text']
  if b.get('rows'):b['rows']=[[rewrite(v,c['id']) if isinstance(v,str) else v for v in row] for row in b['rows']]
for i in ids:e['patches'].pop(i,None)
d['online_revision']['version']='V22'
for f,v in [(base,d),(overlay,e)]:
 s=json.dumps(v,ensure_ascii=False,indent=2);(o/f).write_text(s,'utf8')
 for ln in s.splitlines():
  if rx.search(ln):print('REMAINS',ln[:300])
print('removed',len(ids),'formulas',sum(bool(b.get('equation_latex')) for c in d['chapters'] for b in c['blocks']))

