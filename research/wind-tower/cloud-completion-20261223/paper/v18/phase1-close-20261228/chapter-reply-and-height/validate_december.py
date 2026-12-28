"""Audit the 09:16 meeting deck by rendered page and timestamp. Never export raw speech."""
from pathlib import Path as P
from collections import Counter
import fitz, csv,hashlib, json,re, zipfile,docx
D=P('D:/WT52/导师汇报_20261228');p=P('../p13')
L=P('../../../advisory_audit_20261227/ADVISOR_REQUIREMENTS_MASTER.csv')
doc=P('D:/xwechat_files/wxid_l0l1b20xxxiu22_3129/msg/file/2026-12/AI总结.docx')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def readcsv(f):
 with f.open(encoding='utf-8-sig')as g:return list(csv.DictReader(g))
def save(f,rows):
 with P(f).open('w',encoding='utf-8-sig',newline='')as g:
  o=csv.DictWriter(g,list(rows[0]));o.writeheader();o.writerows(rows)
def split(f,n):
 a=[s.split('|')for s in P(f).read_text('utf8').splitlines()if s.strip()]
 assert all(len(x)==n for x in a)
 return a
def read_pdf(f):return [' '.join(x.get_text().split())for x in fitz.open(f)]
def make():
 assert sha(doc)=='3c888217c7f2712a597070d4657b88c649d5c37a2f50f675e64ab757c428f878'
 ps=[p.text.strip()for p in docx.Document(doc).paragraphs if p.text.strip()]
 assert len(ps)==272 and sum(map(len,ps))==14316 and '00:00:04'in ps[3] and '00:52:44'in ps[270]
 const=json.loads((p/'QA.json').read_text('utf8'));ck=const['checked_sha']
 inp=[D/'梁宇_阶段汇报_p13.pptx',D/'梁宇_阶段汇报_p13.pdf',D/'梁宇_导师意见逐项回复_p13.docx',D/'梁宇_导师意见逐项回复_p13.pdf']
 assert [sha(f)for f in inp]==[ck[k]for k in ['Meeting_p13.pptx','Slides.pdf','Advisor.docx','Advisor.pdf']]
 S=read_pdf(inp[1]);M=read_pdf(inp[3]);assert len(S)==28 and len(M)==9
 script=(p/'SCRIPT.md').read_text('utf8');T=re.split('## 第 [0-9]+ 页',script)[1:];assert len(T)==28
 assert '09:16'in S[4] and '20 项'in S[4] and '2 对'in S[7] and '98.85%'in T[9] and '87.84%'in M[1]and '98.85%'not in ''.join(S)
 assert '0.1361'in S[3] and '0.1492'in S[3] and '0.5745'in S[3]
 assert all(x in S[26]for x in ('12 月 29 日','1 月 8 日','金宇辉'))and const['missing_or_clipped_text']==0
 base={x['编号']:x for x in readcsv(L)}
 items=[];pages=[]
 for code,topic,page,word,flag,status,way,scope in split('review_topics.txt',8):
  if code.startswith('A'):
   h=base[code];rg=h['转录非空段'];tm=h['时间定位'];kind=h['性质'];ch=h['论文位置']
   assert all(1<=int(q)<=272 for q in re.findall(r'\d+',rg))
   if code=='A02':kind='教师强调重点，单章为建议'
   if code=='A15':kind='学生提问，教师确认概念'
   if code=='A22':kind='条件性建议'
  else:rg='单独消息';tm='12月26日';kind='会后补充';ch='汇报与协作'
  items.append(dict(编号=code,事项=topic,原文时间=tm,原件段号=rg,性质=kind,论文位置=ch,PPT页=page,书面回复页=word,汇报判断=flag,已见证据=status,处理办法=way,科研或沟通边界=scope))
 assert [x['编号']for x in items]==['A%02d'%i for i in range(1,28)]+['B%02d'%i for i in range(1,7)]
 for num,ids,action,desc in split('screen_notes.txt',4):
  i=int(num)
  assert i==len(pages)+1 and all(q in {x['编号']for x in items}for q in ids.split())
  title=T[i-1].splitlines()[0].strip()
  pages.append(dict(PPT页=i,原页标题=title,对应事项=ids,处理=action,复核意见=desc,页文字校验=hashlib.sha256(S[i-1].encode('utf8')).hexdigest()))
 assert len(pages)==28
 assert set(' '.join(z['对应事项']for z in pages).split())==set(x['编号']for x in items)
 save('topics.csv',items);save('slides.csv',pages)
 C=Counter(x['汇报判断']for x in items[:27]);K=Counter(x['汇报判断']for x in items[27:])
 r=dict(p13={f.name:sha(f)for f in inp},transcript_sha256=sha(doc),nonempty=272,chars=14316,followup_text_sha256='955187c84d82ea5724932c95f1d7db27c45ecbe92337b307f9abe6e8f54f432f',notes_sha256=sha(p/'SCRIPT.md'),issue_register_sha256=sha(L),slides=28,notes=28,memo=9,December_meeting=dict(C),Dec26=dict(K),references=const)
 P('verification.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n','utf8')
 def report(A):return '、'.join(k+str(v)+'项' for k,v in A.items())
 header=f"""# 12 月导师意见和第 13 版汇报逐项核对

**可用于内部讨论，正式汇报前应更新。** 第 5、8 页是 12 月 28 日 09:16 的旧进度。第 10 页讲稿和书面回复第 2 页解释了重现期，投影画面缺少说明。现有第 11 至 26 页已能说明钢塔、法兰、混凝土顶节及预应力筋的不同控制位置和同条件对照。

核对了[第 13 版及讲稿](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8135640745)的 28 页投影、28 页讲稿和 9 页书面回复。原始会议记录共 272 个非空段、14 316 字符，起止 00:00:04 至 00:52:44。12 月 26 日的补充另列。下文均为按主题归纳的释义，编号仅用于核对。原件前 3 段的机器摘要、会前杂音及学生自报计划不计作教师要求。文字含混处不指定材料、尺寸或软件。

- 原会议按 27 个主题整理，包含明确要求、建议及教师对追问的确认。{report(C)}。
- 会后单条补充按 6 个动作核对。{report(K)}。
- 以上分类评价能否清楚汇报，不代表科研完成率。方向、组合适用性和局部失效判据的研究边界另列。独立高阶对照资料按有则用处理。

## 先解决的五个问题

1. 第 2 页补上次意见、章节逻辑及论文已有结果的对应关系。附逐节任务与完成情况。
2. 第 3、4 页讲清整机简化、支承、初态和第一阶文献对照。A100 前四阶为当前模型结果，0.8%属于文献原型复现。
3. 第 5、8 页更新计算数量。48 是动力风输入数，强风原塔长时范围是 28 项，56、70 m/s 的四个静力扰动另列。[已归档四对风样的复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8137422567)。
4. 在三类响应前把重现期、20 年概率、设计取值和同步输入放到主画面。年最大值独立平稳时，20 年内至少超越一次的概率为 1−(1−1/T)²⁰。5 年和 10 年一遇分别约 98.85% 和 87.84%。不能据此给地震波或风荷载乘权。
5. 在结合部局部图之前先展示整塔沿高响应。再给单风、单震和组合的控制工况、位置和时刻。结尾列出未解决事项、拟交付物及下次集中讨论的问题。

[带原文时间、段号、性质和对应页的表格](topics.csv) · [逐页复核记录](slides.csv) · [文件校验及分类统计](verification.json)
"""
 for j,(name,rs)in enumerate([('会议意见',items[:27]),('12 月 26 日会后补充',items[27:])]):
  header+=f'\n## {name}\n\n|定位和意见|PPT / 书面页|判断与证据|处理办法|\n|---|---|---|---|\n'
  for t in rs:
   header+=f"|{t['编号']}　{t['事项']}<br>{t['原文时间']}，{t['性质']}|{t['PPT页']} / {t['书面回复页']}|**{t['汇报判断']}**　{t['已见证据']}|{t['处理办法']}|\n"
 header+='\n## 核查范围\n\n两位老师的意见适用范围按原段落判断。研究者提出的三阶段分析、风样数和筛查偏差线不归入老师指定事项。尚未发群，拟议的 1 月 8 日未获确认。另一个同学的实际工作进度不代填。此处只公开定位与释义，不复制原始对话和私人资料。\n'
 P('README.md').write_text(header,'utf8')
 print(C,K)
if __name__=='__main__':make()
