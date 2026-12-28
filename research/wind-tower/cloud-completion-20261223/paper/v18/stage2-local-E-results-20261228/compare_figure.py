"""Numerical cross-check and plotted values. Run after compare_light and resolve_stress."""
import csv, json, math, os
from pathlib import Path
here=Path(__file__).resolve().parent
assert here.drive.upper()=='D:' and __debug__
os.chdir(here)
os.environ.update(MPLCONFIGDIR=str(here/'mpl'),TEMP=str(here),TMP=str(here))
import numpy as np, matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
plt.rcParams.update({'font.family':FontProperties(fname=r'C:\Windows\Fonts\msyh.ttc').get_name(),'axes.unicode_minus':False,
 'figure.facecolor':'white','text.color':'#182c40','xtick.color':'#344a60','ytick.color':'#344a60','svg.fonttype':'path'})
d=here/'summary'
def read(p):
    with (d/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(p,rows):
    with (d/p).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def ok(x,y):assert math.isclose(float(x),float(y),rel_tol=1.e-8,abs_tol=1.e-9),(x,y)
data=read('sensitivity.csv')
meta=json.loads((d/'verify.json').read_text(encoding='utf-8'))
peak={(v['job'],v['metric']):v for v in read('peaks.csv')}
pars=['ES01','EC31','PT']
names=['钢底弹性模量','混顶弹性模量','筋束初应力']
measures={'S01_VM_MPa':'钢底等效应力','inner_sample_total_VM_MPa':'法兰内区等效应力','outer_sample_total_VM_MPa':'法兰外区等效应力','C31_tension_MPa':'混顶最大主应力','C31_compression_MPa':'混顶压应力幅值','PT_max_MN':'筋束合力','U158_m':'158 m 水平位移','RNA_Aabs_mps2':'机组绝对加速度'}
# Confirm the same observable and peak selection for every derivative.
rows={}
for r in data:
    var,k=r['variable'],r['metric']
    a,z,b=[peak[n,k] for n in [r['low_job'],'P100',r['high_job']]]
    v0,vm,vp=[float(y['value']) for y in (z,a,b)]
    ok(vm,r['value_minus']);ok(v0,r['baseline']);ok(vp,r['value_plus'])
    if abs(v0)<=1.e-12:assert not r['S_center'];continue
    den=.01*v0
    ok((vp-vm)/(2*den),r['S_center']);ok((vp-v0)/den,r['S_plus']);ok((v0-vm)/den,r['S_minus'])
    if r['S_fixed']:ok((float(b['at_reference'])-float(a['at_reference']))/(2*den),r['S_fixed'])
    if k in measures or k=='K_norm_1pm':
        sc=float(r['S_center'])
        rows[k,var]=dict(metric=k,parameter=var,Y0=v0,delta_minus=vm-v0,delta_plus=vp-v0,
          signed_center=sc,fixed_ref=r['S_fixed'],lo_slope=float(r['S_minus']),hi_slope=float(r['S_plus']),
          time_switch=r['time_switch'],point_switch=r['point_switch'],abs_rank='')
assert len(rows)==26
for k in measures:
    rr=[rows[k,x] for x in pars]
    for r in rr:
        r['abs_rank']=1+sum(abs(s['signed_center'])>abs(r['signed_center']) for s in rr)
    print(k,' '.join('%.6g'%r['signed_center'] for r in rr))
save('selected.csv',list(rows.values()))
fig=plt.figure(figsize=(9.7,6.1))
ax=fig.add_axes([.278,.168,.653,.61])
z=np.array([[rows[k,var]['signed_center'] for var in pars]for k in measures])
cmap=LinearSegmentedColormap.from_list('ink',['#075a83','#87c2d9','#f7fafb','#f6c895','#a33e14'])
norm=matplotlib.colors.SymLogNorm(linthresh=.10,linscale=.6,vmin=-1.1,vmax=1.1,base=10)
im=ax.imshow(z,aspect='auto',cmap=cmap,norm=norm)
ax.set_xticks(range(3),names,fontsize=11)
ax.xaxis.tick_top()
ax.set_yticks(range(8),list(measures.values()),fontsize=10.5)
ax.tick_params(axis='both',length=0,pad=8)
for spine in ax.spines.values():spine.set_visible(False)
for v in (.5,1.5):ax.axvline(v,color='white',lw=2)
for u in np.arange(.5,7):ax.axhline(u,color='white',lw=2)
for i in range(8):
    for j in range(3):
        num=z[i,j]
        label='%+.3f'%num if abs(num)>=.0005 else ('<0.0005' if num>=0 else '>-0.0005')
        if abs(num)<.0005:label='≈0'
        ax.text(j,i,label,fontsize=11.8,ha='center',va='center',color='white' if abs(num)>.48 else '#122d44')
fig.text(.064,.929,'钢混过渡区及整塔响应的局部灵敏度',fontsize=16,weight='bold')
fig.text(.064,.868,'A100  ·  11.4 m/s 正常湍流风与七度设防候选 D05  ·  单参数 ±1% 中心差分',fontsize=10.4)
fig.text(.064,.098,'每行比较同一响应。暖色表示随参数增大而增大，冷色表示减小，颜色采用对称对数刻度。',fontsize=9.6)
fig.text(.064,.047,'法兰限于 48 个监测点。压应力取绝对值。≈0 表示绝对值小于 0.0005。仅限本工况与网格。',fontsize=9.6)
for ext in ('png','svg'):fig.savefig(d/('response.'+ext),dpi=190)
fig.savefig(d/'review.png',dpi=104)
plt.close(fig)
c={(v['metric'],v['variable']):v for v in read('contributions.csv')}
fig,axes=plt.subplots(1,2,figsize=(10.2,5.1))
fig.subplots_adjust(left=.122,right=.964,top=.70,bottom=.24,wspace=.30)
colors=['#08698b','#d3742b','#595986']
for ax,k,title in zip(axes,['S01_VM_MPa','C31_tension_MPa'],['钢底等效应力','混凝土顶节最大主应力']):
    xs=np.arange(3)
    for i,label in enumerate(['S_pt_balance','S_gravity_change','S_dynamic']):
        vals=[float(c[k,v][label])for v in pars]
        ax.bar(xs+(i-1)*.23,vals,width=.207,color=colors[i],label=['预压平衡','重力步变化','动力增量'][i])
    ax.scatter(xs,[float(c[k,v]['S_envelope'])for v in pars],marker='D',color='#1b293b',s=30,zorder=5,label='总灵敏度')
    ax.set_xticks(xs,['钢底 E','混顶 E','筋束初应力'],fontsize=10)
    ax.axhline(0,color='#506175',linewidth=.8)
    ax.spines[['top','right','left']].set_visible(False)
    ax.set_axisbelow(True);ax.grid(axis='y',color='#e3e8ec')
    ax.set_title(title,loc='left',fontsize=12,pad=10)
    ax.tick_params(length=0,pad=6)
    ax.set_ylim(min(-.035,ax.get_ylim()[0]*1.2),ax.get_ylim()[1]*1.05)
axes[0].set_ylabel('无量纲灵敏度')
fig.text(.06,.91,'原塔控制点的应力变化来自哪个分析步',fontsize=15.6,weight='bold')
fig.legend(*axes[0].get_legend_handles_labels(),ncol=4,loc='upper right',bbox_to_anchor=(.98,.87),frameon=False,fontsize=10)
fig.text(.06,.10,'两图纵轴范围不同。按基准控制点和应力方向分解，菱形包含应力方向变化与峰位切换的余项。',fontsize=9.6)
fig.text(.06,.045,'共同窗 30.000 至 134.995 s，基准钢底和混顶峰时均为 59.25 s。E 为弹性模量。',fontsize=9.6)
for ext in ('png','svg'):fig.savefig(d/('steps.'+ext),dpi=190)
fig.savefig(d/'check.png',dpi=104)
plt.close(fig)
print('checked',len(data),'slopes and',len(rows),'selected')
