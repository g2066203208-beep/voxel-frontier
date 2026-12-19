"""Paper figure 4-16 from ODB extraction. Matplotlib 3.x with Chinese fonts."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import numpy as np
def draw():
    with Path('data/profile_peaks.csv').open(encoding='utf8') as f: rows=list(csv.DictReader(f))
    plt.rcParams.update({'font.sans-serif':['Microsoft YaHei','SimHei','Noto Sans CJK SC','DejaVu Sans'],'font.size':10.5,'axes.spines.right':False,'axes.spines.top':False,'axes.edgecolor':'#41515F','xtick.color':'#243747','ytick.color':'#243747','axes.labelcolor':'#122A40','text.color':'#122A40','svg.fonttype':'path','svg.hashsalt':'ir120'})
    fig,axs=plt.subplots(2,2,figsize=(7.5,6.1),dpi=120)
    fig.subplots_adjust(left=.101,right=.98,bottom=.091,top=.895,wspace=.31,hspace=.48)
    specs=[
        ('U13_m','top_m',slice(None),'(a)  段顶环水平位移 / m',(0,2.05),.5,(0,162),[0,40,80,112,158]),
        ('dM_MNm','cut_m',slice(None,31),'(b)  混凝土截面弯矩 / (MN·m)',(0,314),75,(0,114),[0,28,56,84,112]),
        ('dS22_abs_MPa','top_m',slice(None,31),'(c)  混凝土段轴向应力扰动峰值 / MPa',(0,26),5,(0,114),[0,28,56,84,112]),
        ('dS22_abs_MPa','top_m',slice(31,None),'(d)  钢塔段轴向应力扰动峰值 / MPa',(0,147),35,(120,160),[123.5,135,146.5,158])]
    for ax,(x,y,sl,lab,lim,tick,ylim,yticks) in zip(axs.flat,specs):
        ax.grid(True,color='#dce3e8',lw=.6,zorder=0)
        for color,style,marker,case,title in [('#175495','-','o','W','单风 NTM'),('#21755D','-.','^','E','单震 EQ04'),('#D65418','--','s','C','组合 NTM + EQ04')]:
            data=[r for r in rows if r['tag']==case][sl]
            u,v=(np.array([float(r[k]) for r in data]) for k in [x,y])
            ax.plot(u,v,style,marker=marker,color=color,label=title,markersize=3.6 if len(data)>4 else 4.8,mfc='white',lw=1.6 if case=='W' else 1.3,markevery=((2,5) if case=='C' else (0,5)) if len(data)>4 else 1,zorder=3,clip_on=False)
            assert u.max()<lim[1],(u.max(),lim)
        ax.set(xlabel=lab,ylabel=('截面高程 / m' if y=='cut_m' else '段顶高程 / m'),xlim=lim,ylim=ylim,yticks=yticks)
        ax.set_yticklabels([str(y) for y in yticks])
        ax.xaxis.set_major_locator(MultipleLocator(tick))
        ax.tick_params(which='both',labelsize=9.5,direction='out',length=2.4)
        if x=='U13_m':
            ax.axhline(112,color='#818e99',lw=.9,ls=':',zorder=2)
            ax.text(2.00,115,'钢混过渡处',fontsize=9,ha='right',va='bottom',color='#43596C')
    handles,labels=axs[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=3,loc='upper center',frameon=False,bbox_to_anchor=(.515,1.0),columnspacing=1.9,handlelength=2.8,fontsize=10.5)
    fig.savefig('ir120_height.png',dpi=350,bbox_inches='tight',pad_inches=.055)
    fig.savefig('ir120_height.svg',metadata={'Date':None},bbox_inches='tight',pad_inches=.055)
    fig.savefig('proof.png',dpi=130,bbox_inches='tight',pad_inches=.055)
if __name__=='__main__':draw()
