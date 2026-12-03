from pathlib import Path
import json,shutil,subprocess
import pandas as pd
w=Path('work/v13');o=Path('outputs/学位论文修订V13');o.mkdir(exist_ok=True)
prev=Path('outputs/学位论文修订V12');shutil.copytree(prev/'figures',o/'figures',dirs_exist_ok=True)
pub='public/thesis-studio/editor-data/'
raw=lambda f:subprocess.check_output(['git','-C','work/r57repo','show','957e835:'+pub+f])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'))
df=pd.read_csv('outputs/风震候选验证/heldout.csv');keys=['modes','damping','onset_s'];records=[];table=[['指标','居首输入','居首设定数 / 12','领先第二名的最小～最大间距 / %']]
for metric,label in [('postU','水平位移'),('postA','绝对加速度'),('postV','基底剪力')]:
 for k,g in df.groupby(keys):
  assert len(g)==14
  a,b=g.nlargest(2,metric).iloc[:2].to_dict('records')
  records.append(dict(metric=label,**dict(zip(keys,k)),first=a['wind']+'_'+a['eq'],second=b['wind']+'_'+b['eq'],y1=a[metric],y2=b[metric],gap_pct=100*(a[metric]-b[metric])/a[metric]))
r=pd.DataFrame(records);r.to_csv(w/'留出参数逐项排名.csv',index=False,encoding='utf-8-sig')
for (m,k),g in r.groupby(['metric','first'],sort=False):table.append([m,k,str(len(g)),f'{g.gap_pct.min():.3f}～{g.gap_pct.max():.3f}'])
def insert(ch,after,blocks):
 c=next(c for c in d['chapters'] if c['id']==ch);i=next(i for i,b in enumerate(c['blocks']) if b['id']==after);c['blocks'][i+1:i+1]=blocks
insert('05','results-order',[dict(id='v13-cap',kind='caption',text='表5-5　低预压模型留出设定中各指标的控制输入及前两名间距'),dict(id='v13-table',kind='table',rows=table),dict(id='v13-rank',kind='paragraph',text='以每组参数下的第一名峰值为分母，将第一、第二名峰值之差归一化。表5-5逐指标汇总同一输入居首时的间距范围。每组参数均比较全部14个联合输入；居首次数描述12个离散设定，不赋予各设定发生概率。间距越小，判别控制输入所需的响应精度越高。')])
state=json.loads(Path('outputs/BF8_EQ01_review/odb_state.json').read_bytes())['PT_BALANCE']
assert state['strands']==36 and state['frames']==2
insert('06','deg26-23',[dict(id='v13-equilibrium',kind='paragraph',text='设计预压详细整塔采用36束钢绞线，每束截面积1120 mm²，有效预压力设计值为39.7536 MN。EQ01作业在预压平衡步的最后收敛步时间为0.394（目标步时间1.0）；末个已保存场帧位于0.388281。由该帧36束钢绞线的轴向应力和当前方向计算，竖向力合计39.1927 MN，较目标值低1.41%。该差值属于预压施加过程。重力步尚无场帧，故重力平衡后的有效张力及其对风震响应的影响均未取得。')])
d['online_revision']['version']='V13';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8');print(table)
