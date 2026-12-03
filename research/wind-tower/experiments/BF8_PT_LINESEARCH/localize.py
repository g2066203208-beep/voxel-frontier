from pathlib import Path
import re,csv,collections
wd=Path('D:/temp/BF8_PT_linesearch_V13');out=Path('work/v13');rows=[]
for run,p in [('原设置',Path('outputs/BF8_EQ01_review/BF8_bounded.msg')),('线搜索',wd/'V13_LS_solve.msg')]:
 lines=p.read_text(errors='replace').splitlines();t=0;inc=att=0
 for i,line in enumerate(lines):
  a=re.search(r'STEP TIME COMPLETED\s+([.\dE+-]+)',line)
  if a:t=float(a[1].rstrip(','))
  a=re.search(r'INCREMENT\s+(\d+) STARTS. ATTEMPT NUMBER\s+(\d+)',line)
  if a:inc,att=map(int,a.groups())
  a=re.search(r'LARGEST SCALED RESIDUAL FORCE\s+(\S+)\s+AT NODE\s+(\d+)\s+DOF\s+(\d+)',line)
  if a and .35<=t<.40:
   loc=lines[i+1].strip().removeprefix('INSTANCE:').strip()
   rows.append((run,t,inc,att,loc,*a.groups()))
with (out/'平衡迭代最大残差位置.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['作业','尝试前最近收敛步时间','增量','尝试','实例','最大标度残差力','节点','自由度']);w.writerows(rows)
for run in ['原设置','线搜索']:
 r=collections.Counter(x[4] for x in rows if x[0]==run);print(run,sum(r.values()),r.most_common(4))
