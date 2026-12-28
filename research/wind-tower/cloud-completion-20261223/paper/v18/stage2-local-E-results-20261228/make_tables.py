"""Numerical tables and circumferential plots. No rendered text in the source CSV."""
from pathlib import Path
import csv,os
root=Path(__file__).resolve().parent
os.chdir(root)
assert root.drive.upper()=='D:'
os.environ['MPLCONFIGDIR']=str(root/'mpl')
import matplotlib
matplotlib.use('Agg')
from matplotlib.font_manager import FontProperties as F
from matplotlib import pyplot as plt
from matplotlib.ticker import MultipleLocator
import numpy as np
plt.rcParams.update({'svg.fonttype':'path','axes.unicode_minus':True,'figure.facecolor':'white','font.family':'Times New Roman','mathtext.fontset':'stix'})
def read(p):
    with open(p,encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
cn=F(fname='C:/Windows/Fonts/simsun.ttc')
hd=F(fname='C:/Windows/Fonts/simhei.ttf')
en=F(fname='C:/Windows/Fonts/times.ttf')
def save(fig,f):
    fig.savefig(f+'.png',dpi=205)
    fig.savefig(f+'.svg')
    fig.savefig(f+'_preview.png',dpi=95)
    plt.close(fig)
def layout(title):
    f=plt.figure(figsize=(12,6.45))
    ax=f.add_axes([.04,.018,.92,.964])
    ax.set_xlim(0,100);ax.set_ylim(0,100);ax.axis('off')
    def label(x,y,s,n=15,ft=cn,a='center'):
        ax.text(x,y,s,fontproperties=ft,fontsize=n,ha=a,va='center',color='#141414')
    def line(x0,x1,y,w=1.1):
        ax.plot([x0,x1],[y,y],lw=w,c='black',clip_on=False,solid_capstyle='butt')
    label(50,94,title,18,hd)
    line(0,100,86.8,1.5)
    return f,label,line
def fmt(v,d=2):
    return ('%.*f'%(d,float(v))).replace('-','−')
data={(r['job'],r['zone'],r['step']):r for r in read('C31_rings.csv') if r['Y_m']=='111.65'}
fig,t,l=layout('混凝土塔筒顶节 111.65 m 截面轴向应力分布')
t(10,78.1,'加载状态');t(25,78.1,'径向位置')
for a,n in [(32,48),(66,96)]:
    t(a+17,82.4,'周向 '+str(n)+' 等分')
    l(a+1,a+33,78.6,.75)
    for x,s in zip([6,17,28],['最小值','最大值','受拉点数']):t(a+x,74.2,s,14)
l(0,100,69.9,.85)
for i,(k,name) in enumerate([('PT_BALANCE','预应力平衡后'),('Gravity','重力平衡后'),('59.25 s','风震组合作用')]):
    y=64.5-i*16.6
    t(10,y-3.6,name,15)
    for j,z in enumerate(['inner','outer']):
        y0=y-j*7.2
        t(25,y0,['内层','外层'][j])
        for off,job in [(32,'P100'),(66,'C96')]:
            rr=data[job,z,k]
            for h,col in [(10,'min_MPa'),(21,'max_MPa')]:t(off+h,y0,fmt(rr[col]),16,en,'right')
            t(off+28,y0,rr['positive'],16,en)
l(0,100,18.9,1.5)
t(0,13,'注  正值为拉应力，负值为压应力，单位为 MPa。每层的取样点数等于该模型的周向等分数。',12.6,cn,'left')
t(0,6.6,'　　组合工况取 59.25 s。内、外层均为混凝土实体单元积分点，距钢混承托面约 0.35 m。',12.6,cn,'left')
save(fig,'section_stress')
slope={(r['metric'],r['parameter']):float(r['signed_center']) for r in read('summary/selected.csv')}
base={r['metric']:r for r in read('summary/peaks.csv') if r['job']=='P100'}
sel=[('钢塔底节','等效应力','S01_VM_MPa'),('法兰内区','等效应力','inner_sample_total_VM_MPa'),('法兰外区','等效应力','outer_sample_total_VM_MPa'),('混凝土顶节','最大主应力','C31_tension_MPa'),('混凝土顶节','最小主应力','C31_compression_MPa')]
fig,t,l=layout('风震组合作用下钢混过渡区峰值应力及局部灵敏度')
t(8,78.4,'部位');t(24,78.4,'评价指标')
t(44,82.6,'原塔响应');l(32,56,78.6,.75)
t(38,74,'峰值/MPa',14);t(50,74,'峰时/s',14)
t(78.5,82.6,'无量纲灵敏度系数')
l(57,100,78.6,.75)
for x,c in [(63.5,'钢塔底节'),(78.5,'混凝土顶节'),(93,'预应力筋')]:t(x,74,c,14)
l(0,100,69.7,.85)
for i,(part,m,k) in enumerate(sel):
    y=63-i*9.3
    if i<3:t(8,y,part)
    if i==3:t(8,y-4.65,part)
    t(24,y,m)
    t(42,y,fmt(base[k]['value']),16,en,'right')
    t(53.8,y,fmt(base[k]['t_s']),16,en,'right')
    for x,col in [(67.5,'ES01'),(82.5,'EC31'),(97,'PT')]:t(x,y,fmt(slope[k,col],3),16,en,'right')
l(0,100,19.4,1.5)
t(0,13,'注  三列系数依次对应钢塔底节弹性模量、混凝土顶节弹性模量和筋束初应力，差分步长均为基准值的 1%。',12,cn,'left')
t(0,6.6,'　　法兰内、外区分别取 32、16 个监测积分点。各行独立取峰，峰时自风荷载起算。',12,cn,'left')
save(fig,'joint_stress')
raw=read('C31_azimuth.csv')
fig,ax=plt.subplots(1,2,figsize=(11.8,5.05),sharey=True)
fig.subplots_adjust(left=.095,right=.973,top=.83,bottom=.21,wspace=.1)
for i,(tag,title) in enumerate([('pre_MPa','（a）预应力平衡后'),('at_59_25_MPa','（b）风震组合作用下 59.25 s')]):
    a=ax[i]
    for zone,color,lab in [('inner','#224e78','内层'),('outer','#9d381c','外层')]:
        for job,style in [('C96','-'),('P100','o')]:
            ss=[r for r in raw if r['job']==job and r['zone']==zone]
            x=[float(v['theta_deg'])for v in ss];y=[float(v[tag])for v in ss]
            a.plot(x,y,style,color=color,lw=1.5,ms=4,markerfacecolor='white',label=lab+('，周向96等分' if job=='C96' else '，周向48等分'))
    a.set_xlim(0,360);a.set_ylim(-32,32)
    a.xaxis.set_major_locator(MultipleLocator(60));a.yaxis.set_major_locator(MultipleLocator(10))
    a.tick_params(labelsize=12,direction='in')
    a.set_xlabel('周向角／（°）',fontproperties=cn,fontsize=13,labelpad=5)
    a.axhline(0,ls='--',lw=.65,c='#676767',zorder=0)
    a.set_title(title,fontsize=14,fontproperties=cn,pad=11)
ax[0].set_ylabel('轴向应力 / MPa',fontproperties=cn,fontsize=14)
fig.legend(*ax[0].get_legend_handles_labels(),loc='lower center',ncol=4,frameon=False,prop=F(fname='C:/Windows/Fonts/simsun.ttc',size=11),bbox_to_anchor=(.53,.004))
save(fig,'azimuth')
