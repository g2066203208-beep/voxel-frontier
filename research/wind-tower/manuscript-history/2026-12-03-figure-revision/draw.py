from pathlib import Path
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.ticker import MaxNLocator
from scipy.optimize import LinearConstraint
from numpy.linalg import lstsq
o=Path('work/plate-study');out=o/'drawings';out.mkdir(exist_ok=True)
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':9,'axes.linewidth':.65,'lines.linewidth':.85,'xtick.direction':'in','ytick.direction':'in','xtick.top':True,'ytick.right':True,'legend.frameon':False,'axes.unicode_minus':False,'savefig.dpi':320,'axes.formatter.useoffset':False})
col=['#164c78','#b14f20'];ls=['-','--']
def save(f,k):
 f.savefig(out/(k+'.png'),bbox_inches='tight',pad_inches=.045);plt.close(f)
def pair():return plt.subplots(1,2,figsize=(6.8,2.65),layout='constrained')
def leg(f,ax):
 ax.legend(loc='best',fontsize=8,handlelength=2.3)
# Wind input
fs=[pd.read_csv(o/('native-full-11.4-'+m+'-')/'hub_uvw.csv') for m in ['NTM','1ETM']]
f,ax=plt.subplots(2,1,figsize=(6.7,3.65),sharex=True,sharey=True,layout='constrained')
for j,(a,df) in enumerate(zip(ax,fs)):
 a.plot(df.time_s,df.u_m_s,color=col[0],lw=.42);a.set(ylabel='纵向风速 (m/s)',title='('+chr(97+j)+') '+['正常湍流','极端湍流'][j],xlim=(df.time_s.min(),df.time_s.max()))
ax[1].set_xlabel('时间 (s)');save(f,'wind-history')
f,ax=pair()
for j,(a,m) in enumerate(zip(ax,['NTM','1ETM'])):
 s=pd.read_csv(o/('native-full-11.4-'+m+'-')/'psd_u.csv');a.loglog(s.f_Hz,s.welch_psd,color=col[0],label='Welch 估计');a.loglog(s.f_Hz,s.target_psd,'--',color=col[1],label='Kaimal 目标谱');a.set(xlabel='频率 (Hz)',ylabel='纵向风速谱 [(m/s)²/Hz]',title=['(a) 正常湍流','(b) 极端湍流'][j]);leg(f,a)
save(f,'wind-spectrum')
f,ax=plt.subplots(1,2,figsize=(6.45,3.05),sharey=True,layout='constrained')
for j,m in enumerate(['NTM','1ETM']):
 s=pd.read_csv(o/('native-full-11.4-'+m+'-')/'profiles.csv')
 for a,x in zip(ax,[s.mean_u_m_s,s.TI*100]):a.plot(x,s.height_m,ls[j],color=col[j],label=m)
ax[0].set(xlabel='平均纵向风速 (m/s)',ylabel='高程 (m)',title='(a) 风速');ax[1].set(xlabel='纵向湍流强度 (%)',title='(b) 湍流强度');leg(f,ax[0]);save(f,'profiles')
# Native ODB structural detail
z=np.load(o/'tower-edges.npz');f,axes=plt.subplots(1,2,figsize=(6.6,4.0),layout='constrained',gridspec_kw={'width_ratios':[1,1.5]})
for j,a in enumerate(axes):
 for name in z.files:
  if j and name!='CSEG_17-1':continue
  e=z[name];x=e[:,:,0];y=e[:,:,1];t=e[:,:,2];h=.866*x-.5*t;v=y+(.14*(.5*x+.866*t) if j else 0)
  a.add_collection(LineCollection(np.stack([h,v],axis=-1),colors=('#313b41' if j else '#354650'),linewidths=.19 if j else .12,alpha=.72))
 a.autoscale();a.set_aspect('equal');a.set_ylabel('高程 (m)');a.set_xlabel('水平投影 (m)');a.set_title(['(a) 承重塔身','(b) 第17节混凝土塔段'][j])
save(f,'mesh')
m=pd.read_csv(o/'modal-sections.csv');f,ax=pair()
for j,a in enumerate(ax):
 g=m[m['mode']==j+1];h=np.r_[0,g.height_m];s=np.r_[0,g[['U1','U3'][j]].values];s=s/s[-1];x=h/h[-1];B=np.array([x**k for k in range(2,7)]).T
 # Impose the tip normalization exactly.
 v=lstsq(B[:,:4]-B[:,4,None],s-B[:,4],rcond=None)[0];v=np.r_[v,1-v.sum()];fit=B@v
 a.plot(fit,h,color=col[0],label='六次多项式');a.plot(s,h,'o',ms=2.7,mfc='white',mec=col[1],mew=.65,label='截面平均');a.set(xlabel='归一化水平位移',ylabel='高程 (m)',title='('+chr(97+j)+') '+['X','Z'][j]+f'向主分量，{g.frequency_Hz.iloc[0]:.5f} Hz');leg(f,a)
save(f,'mode-fit')
# Detailed benchmark
ref=np.load(next(Path('outputs').glob('*/validation_curves.npz')));f,ax=plt.subplots(2,2,figsize=(6.9,4.45),layout='constrained')
for a,k in zip(ax.flat,['U1','U3','A1','A3']):
 t,v,u=ref[k];a.plot(t,v,color=col[0],label='详细整塔');a.plot(t,u,'--',color=col[1],label='30 阶模态');a.set(xlabel='时间 (s)',ylabel='位移 (m)' if k[0]=='U' else '加速度 (m/s²)',title={'U1':'(a) X 向位移','U3':'(b) Z 向位移','A1':'(c) X 向加速度','A3':'(d) Z 向加速度'}[k],xlim=(0,t[-1]))
leg(f,ax[0,0]);save(f,'wind-validation')
# Seven earthquake records. Preserve narrow spikes when reducing curves for printing.
def envelope_trace(t,v,bins=850):
 width=max(1,len(v)//bins);n=len(v)//width;chunks=v[:width*n].reshape(n,width);offset=np.arange(n)*width
 idx=np.unique(np.r_[0,offset+chunks.argmin(1),offset+chunks.argmax(1),len(v)-1]);return t[idx],v[idx]
for key,sym,unit,stem in [('u','位移','m','displacement'),('a','绝对加速度','m/s²','acceleration')]:
 for section,ids in enumerate([[1,2,3,4],[5,6,7]]):
  f,ax=plt.subplots(len(ids),2,figsize=(6.85,1.52*len(ids)),layout='constrained',squeeze=False)
  for row,num in enumerate(ids):
   for j,b in enumerate(['R57','BF8']):
    with np.load(o/f'{b}-EQ{num:02d}.npz') as z:
     t=z['t'];v=z[key]
     for k,a in enumerate(ax[row]):
      a.plot(*envelope_trace(t,v[:,k]),ls[j],color=col[j],lw=.70,label=['低预压','设计预压'][j]);a.set(xlim=(0,t[-1]),title=f'EQ{num:02d} · '+['X 向','Z 向'][k],ylabel=f'{sym} ({unit})')
   for a in ax[row]:a.axvline(30,color='.35',lw=.55,ls=':');a.yaxis.set_major_locator(MaxNLocator(4))
  for a in ax[-1]:a.set_xlabel('风载开始后的时间 (s)')
  leg(f,ax[0,0]);save(f,stem+'-'+str(section+1))
# Joint mid-radius nodal pressure and opening, same angular stations and time.
d=np.load(next(Path('outputs').glob('*/all_native_rings.npz')));j=int(np.argmin(abs(d['height_m']-61.88)));assert abs(d['height_m'][j]-61.88)<.01
f,ax=plt.subplots(2,1,figsize=(6.6,3.85),sharex=True,layout='constrained')
for i,t in enumerate([3.5,4.5,5.]):
 k=int(np.where(d['time']==t)[0][0])
 for a,field in zip(ax,['p_MPa','gap_mm']):
  y=d[field][k,j,:,1];a.plot(np.linspace(0,360,49),np.r_[y,y[0]],[':','--','-'][i],color=['.45',col[1],col[0]][i],label=f'{t:g} s')
ax[0].set_ylabel('接触压力 (MPa)');ax[1].set_ylabel('接缝开口 (mm)');ax[1].set(xlabel='周向角 (°)',xticks=np.arange(0,361,60),xlim=(0,360));leg(f,ax[0]);save(f,'joint-circumference')

