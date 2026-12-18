# coding: utf-8
from audit import *
import numpy as np,matplotlib as mpl
mpl.use('Agg');import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
mpl.rcParams.update({'font.family':'Microsoft YaHei','axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'axes.linewidth':.7,'pdf.fonttype':42,'font.size':10,'path.simplify':False})
D=P('data'); a={};report={}
for f in D.glob('*.csv.gz'):
 k=f.name.split('.')[0];v=np.loadtxt(f,delimiter=',',skiprows=1);m=json.load(open(D/(k+'_history.json')));report[k]={};a[k]=[v[:,0]];assert len(v)==m['samples']
 for name,col,scale in [('rp_U_m',1,1),('rp_Aabs_ms2',7,1),('base_RF_N',9,1e6),('base_RM_Nm',11,1e6)]:
  y=np.hypot(v[:,col],v[:,col+1]);j=y.argmax();ratio=abs(y[j]/m[name][0]-1);assert ratio<1e-8 and abs(v[j,0]-m[name][1])<1e-4;report[k][name]=[float(y[j]),float(v[j,0]),float(ratio)];a[k].append(y/scale)
assert len(a)==7;(D/'recheck.json').write_text(json.dumps(report,indent=2));colors=['#163f68','#ac462e'];labels=['位移 / m','绝对加速度 / (m/s²)','剪力 / MN','弯矩 / (MN·m)']
with PdfPages('deliver/Curves.pdf') as pdf:
 for title,cases,names in [('两种正常湍流运行样本的整塔响应',['W100','H22'],['11.4 m/s','22 m/s']),('原构造与加厚构造的风震响应',['C100','C'],['原构造','IR120']),('较强研究谱下的整塔响应',['K03','K05'],['EQ03','EQ05'])]:
  fig,axes=plt.subplots(4,1,figsize=(8.3,10.3),sharex=True);fig.subplots_adjust(left=.16,right=.95,top=.87,bottom=.12,hspace=.22);fig.text(.16,.945,title,fontsize=17,color=colors[0]);fig.text(.16,.906,'160 m 参考点与基底水平合量，采样间隔 0.005 s',color='#414f5c')
  for j,ax in enumerate(axes):
   for i,k in enumerate(cases):ax.plot(a[k][0],a[k][j+1],color=colors[i],label=names[i],linewidth=.84,linestyle='--' if i else '-')
   ax.grid(axis='y',color='#cdd3da',linewidth=.45);ax.set_ylabel(labels[j]);ax.set_ylim(bottom=0);ax.set_xlim(0,max(a[k][0][-1] for k in cases));
   if cases[0]=='C100':ax.axvspan(30,109.995,color='#aaaaaa',alpha=.12)
  axes[0].legend(frameon=False,loc='lower right',bbox_to_anchor=(1,1.05),ncol=2);axes[-1].set_xlabel('分析时间 / s');fig.text(.16,.045,{'C100':'灰色区间为地震输入段。两结构的整体位移时程接近，曲线局部重合。','K03':'两条记录分别从各自的起点计时，按各自的实际时长绘制。','W100':'比较前 110 s。两个运行样本的气动力时程和湍流相位不同。'}[cases[0]],fontsize=9);pdf.savefig(fig);plt.close(fig)
for k in ('E03','E05'):
 d=P(k);(d/'input_errors.txt').write_text('\n'.join(sorted(set(l.strip() for l in (d/'check.dat').read_text(errors='replace').splitlines() if '***ERROR:' in l)))[:3500]);
print('verified',len(a))
