"""Plot A100 C31 results. Inputs are the two audited CSV tables next to this file."""
from pathlib import Path
import os,csv
root=Path(__file__).resolve().parent
os.environ.update(MPLCONFIGDIR=str(root/'mpl'),TEMP=str(root),TMP=str(root))
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, font_manager as fm
from matplotlib.ticker import FormatStrFormatter
import numpy as np
def read(name):
    with (root/name).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))
layers=sorted([row for row in read('A100_layers.csv') if row['case']=='PT_BALANCE' and row['model']=='A100_3'],key=lambda r:float(r['y_m']))
diff={r['response']:r for r in read('differences.csv') if r['parameter']=='PT'}
y=np.array([float(r['y_m'])for r in layers])
assert np.allclose(y,[109.55,110.25,110.95,111.65])
terms=('mean','linear_bend','residual','total')
values=np.array([[float(diff['we_E162_'+s+'_MPa']['delta_'+j])for s in terms]for j in ['minus','plus']])
np.testing.assert_allclose(values[:,:3].sum(1),values[:,3],rtol=0,atol=1e-12)
cn=fm.FontProperties(fname='C:/Windows/Fonts/simsun.ttc')
bold=fm.FontProperties(fname='C:/Windows/Fonts/simhei.ttf')
ink='#18212B';grid='#d6dce2';blue='#105486';red='#AB4017'
plt.rcParams.update({'font.family':'Times New Roman','font.size':11,'text.color':ink,'axes.labelcolor':ink,
   'axes.edgecolor':ink,'xtick.color':ink,'ytick.color':ink,'mathtext.fontset':'stix','axes.linewidth':.85})
fig=plt.figure(figsize=(10.7,4.62),facecolor='white')
a=fig.add_axes([.088,.182,.355,.588]); b=fig.add_axes([.582,.182,.391,.588])
for ax,letter,title in [(a,'a','三层法兰模型   预应力平衡末态'),(b,'b','六层法兰模型   风震组合下的应力变化')]:
    ax.text(.5,1.286,f'({letter})  '+title,ha='center',va='center',fontproperties=bold,fontsize=13,transform=ax.transAxes)
    ax.set_axisbelow(True)
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(length=3.2,pad=4,direction='out')
    ax.axvline(0,lw=.9,color='#656e75',zorder=1)
def legend(ax):
    leg=ax.legend(ncols=2,loc='lower center',bbox_to_anchor=(.5,1.005),borderaxespad=0,frameon=False,
                  handlelength=2.15,handletextpad=.55,columnspacing=2,prop=cn.copy())
    for txt in leg.get_texts():txt.set_fontsize(11)
a.text(.5,1.177,'A100   混凝土顶节 C31，拉应力为正',ha='center',va='center',transform=a.transAxes,fontproperties=cn,fontsize=11)
a.set(ylim=(109.30,111.89),xlim=(-32.5,16.2),yticks=y,xticks=[-30,-20,-10,0,10])
a.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
a.set_ylabel('截面高度 / m',fontproperties=cn,fontsize=12)
a.set_xlabel(r'周向平均轴向应力 $S_{22}$ / MPa',fontproperties=cn,fontsize=12,labelpad=6)
a.grid(axis='y',color=grid,lw=.65)
for i,(n,lab,col,marker,style) in enumerate([('inner','内层',blue,'o','-'),('outer','外层',red,'s','--')]):
    vals=[float(r[n+'_mean_MPa'])for r in layers]
    a.plot(vals,y,marker=marker,lw=1.65,ms=6,linestyle=style,color=col,markerfacecolor='white' if i==1 else col,mew=1.4,label=lab)
    for j,(v,yy) in enumerate(zip(vals,y)):
        right=(i==0)==(j<2)
        a.annotate(f'{v:+.2f}'.replace('-','−'),(v,yy),xytext=(6 if right else -6,0),textcoords='offset points',
            ha='left' if right else 'right',va='center',color=col,fontsize=10.6,bbox=dict(pad=.15,fc='white',ec='none'))
legend(a)
b.text(.5,1.177,'A100   C31 第 162 号单元，59.25 s',ha='center',va='center',transform=b.transAxes,fontproperties=cn,fontsize=11)
b.set(xlim=(-.26,.26),ylim=(-.52,3.52),xticks=[-.2,-.1,0,.1,.2])
b.set_yticks([3,2,1,0],['截面平均','线性弯曲','局部分量','总变化'],fontproperties=cn,fontsize=11)
b.tick_params(axis='y',length=0,pad=7)
b.grid(axis='x',lw=.6,color=grid)
b.axhline(.5,ls='--',color='#a9b2bb',lw=.8)
for z,shift,c,lab in zip(values,[.174,-.174],[blue,red],[r'初应力 $-1\%$',r'初应力 $+1\%$']):
    loc=np.array([3,2,1,0])+shift
    b.barh(loc,z,height=.245,color=c,edgecolor=c,linewidth=.55,alpha=.97,label=lab)
    for yy,v in zip(loc,z):
        num=f'{v:+.5f}'.replace('-','−') if abs(v)>.00001 else r'$%+.2f\times10^{-7}$'%(v*1.e7)
        b.annotate(num,(v,yy),textcoords='offset points',xytext=(4 if v>0 else -4,0),ha='left' if v>0 else 'right',
                   va='center',color=c,fontsize=10.2,bbox=dict(pad=.08,fc='white',ec='none'))
legend(b)
b.set_xlabel(r'相对基准的轴向应力变化 $\Delta S_{22}$ / MPa',fontproperties=cn,fontsize=12,labelpad=6)
f=root/'A100_stress.png'
fig.savefig(f,dpi=215,facecolor='white',pil_kwargs={'compress_level':8})
plt.close(fig)
print(f.stat().st_size)
assert f.stat().st_size<320000
