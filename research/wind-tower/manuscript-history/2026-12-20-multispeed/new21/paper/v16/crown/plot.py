"""Build the C09 integration-point profiles from stress.py outputs."""
from pathlib import Path
import csv, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).resolve().parent
def rows(name):
    with (p/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
font=next((v for v in ('SimSun','Noto Sans CJK SC','Microsoft YaHei','SimHei') if v in {e.name for e in font_manager.fontManager.ttflist}),None)
assert font
plt.rcParams.update({'font.family':[font,'DejaVu Sans'],'font.size':9.4,'axes.labelsize':10,'axes.linewidth':.65,
  'axes.unicode_minus':False,'svg.hashsalt':'c09-131','mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False})
A=[v for v in rows('profile.csv') if v['case']=='C09' and v['mm']=='100']
B=[v for v in rows('circumference.csv') if v['mm']=='100']
assert len(A)==4 and len(B)==96 and all(float(v['t_s'])==131 for v in A+B)
fig,(l,r)=plt.subplots(1,2,figsize=(6.35,2.79),gridspec_kw={'width_ratios':[1,1.23]})
fig.subplots_adjust(top=.81,bottom=.20,left=.102,right=.975,wspace=.32)
for ax in [l,r]:
    ax.grid(axis='y',color='#dadfe4',lw=.5)
    ax.set_axisbelow(True);ax.axhline(0,c='#3d4750',lw=.65)
    ax.set_ylim(-32,33);ax.set_yticks([-30,-20,-10,0,10,20,30]);ax.tick_params(length=2.5,pad=2.8)
l.set_ylabel('轴向应力  $S_{22}$ / MPa',labelpad=2)
l.set_xticks(range(4),[v['y_m'] for v in A],fontsize=8.3)
l.set_xlim(-.28,3.29); l.set_xlabel('高程 / m   （方位角 −48.75°）',labelpad=4)
r.set_xlim(-180,180);r.set_xticks([-180,-90,0,90,180]);r.set_xlabel('方位角 / (°)   （高程 111.65 m）',labelpad=4)
r.axvline(-48.75,c='#667380',ls=':',lw=.8)
for side,cn,color,marker in [('outer','外层','#a13f16','o'),('inner','内层','#154e7a','s')]:
    items=sorted([v for v in B if v['side']==side],key=lambda q:float(q['angle_deg']))
    for key,stat,style in [('total','131 s','-'),('initial','初态','--')]:
        yy=[float(v[side+'_'+key+'_MPa']) for v in A]
        l.plot(range(4),yy,color=color,marker=marker,mfc=color if key=='total'else'white',ms=3.6,mew=.85,lw=1.1,ls=style,label=cn+' '+stat)
        r.plot([float(v['angle_deg']) for v in items],[float(v['S22_MPa' if key=='total' else 'S22_initial_MPa']) for v in items],color=color,ls=style,lw=1.15)
r.plot(-48.75,float(A[-1]['outer_total_MPa']),'o',color='#a13f16',ms=4.2)
fig.legend(*l.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.53,1.01),ncol=4,columnspacing=1.15,handletextpad=.4,frameon=False,fontsize=9.4)
for ext in ('png','svg'):fig.savefig(p/('c09.'+ext),dpi=400,metadata={'Date':None} if ext=='svg' else {})
