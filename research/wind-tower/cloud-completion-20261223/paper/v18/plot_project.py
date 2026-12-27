import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
from matplotlib import ticker
mpl.rcParams.update({'font.size':9.3,'svg.hashsalt':'a100_20261227_v18'})
navy='#234d73';teal='#08796e';orange='#b64f2c';grey='#e0e6e9';purple='#6e568c'
def save(fig,name):
 for fmt in ('svg','pdf','png'):fig.savefig(name+'.'+fmt,dpi=270,bbox_inches='tight',pad_inches=.065,facecolor='white')
 plt.close(fig)

df=pd.read_csv('axial_profile.csv')
p=pd.read_csv('projection_window.csv')
c=pd.read_csv('joint_cuts.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(8.55,3.95),gridspec_kw={'width_ratios':[1,1.14]})
fig.subplots_adjust(left=.087,right=.985,top=.84,bottom=.20,wspace=.415)
for i,(t,k,style) in enumerate([(59.25,navy,'-'),(93.50,orange,'--')]):
 z=df.loc[df.global_s==t].sort_values('height_m')
 a.plot(z.dM_MNm,z.height_m,color=k,ls=style,lw=1.6,label='%.2f s'%t)
 sel=z[z.cut=='CUT125'];a.scatter(sel.dM_MNm,sel.height_m,s=23,c=k,edgecolors='white',linewidth=.55,zorder=4)
a.legend(loc='lower left',frameon=False,handlelength=1.8,borderpad=.12)
a.set_title('（a）组合工况的截面弯矩增量',fontsize=10.4,pad=10)
a.set_xlabel('水平合弯矩增量 / (MN·m)');a.set_ylabel('截面高度 / m')
a.set_ylim(0,160);a.set_xlim(-8,310);a.set_xticks([0,75,150,225,300]);a.set_yticks([0,40,80,112,140,160]);a.axhline(112,c='#8b9da7',lw=.7,ls=':',zorder=-1)
a.grid(axis='x',color=grey,lw=.5)
regions=['S01','FL3','FL2','FL1','C31t','C31b']
labels=['钢筒底段','法兰上层','法兰中层','法兰下层','混凝土顶层','混凝土次层']
y=np.arange(len(regions))
for j,(code,k,sign,lab) in enumerate([('L3S24C48',navy,'o','3 / 24 / 48'),('L6S48C96',orange,'D','6 / 48 / 96')]):
 d=p[(p.mesh==code)&(p.action=='WE')].set_index('zone').loc[regions]
 b.hlines(y+(j-.5)*.23,0,d.resid_pct,lw=1.45,color=k)
 b.scatter(d.resid_pct,y+(j-.5)*.23,s=30,c=k,marker=sign,edgecolor='white',lw=.4,zorder=3,label=lab)
 for ii,val in enumerate(d.resid_pct):
    b.text(val+2.6,ii+(j-.5)*.28,('%.2f' if val<1 else '%.1f')%val,fontsize=8.5,ha='left',va='center',color=k)
b.set_title('（b）全时窗轴向应力增量的空间残差',fontsize=10.4,pad=10)
b.set_xlabel('残差平方占比 / %');b.set_xlim(-3,108);b.set_xticks(np.arange(0,101,20));b.set_yticks(y,labels);b.set_ylim(5.47,-.52)
b.set_axisbelow(True);b.grid(axis='x',color=grey,lw=.5);b.tick_params(axis='y',length=0,pad=4)
b.legend(frameon=False,bbox_to_anchor=(1,.0),loc='lower right',fontsize=8.5,handletextpad=.32)
save(fig,'joint_projection')
