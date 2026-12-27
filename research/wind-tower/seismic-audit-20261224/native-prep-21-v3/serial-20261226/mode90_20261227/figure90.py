"""Exact time index plus separately stored continuous-component checks. For the 90-mode job only."""
import numpy as np, pandas as pd,io
from pathlib import Path as P
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':9.6,'axes.unicode_minus':False,'text.color':'#172F47','axes.labelcolor':'#223F56','xtick.color':'#263F53','ytick.color':'#263F53','xtick.major.size':3,'ytick.major.size':3,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8195a3','svg.fonttype':'none','svg.hashsalt':'a100_modal_20261227','pdf.fonttype':42})
cases=['E_D05','W_114','WE_114_D05']
tags=['E','W','WE'];cn=['单震','单风','组合']
g=np.stack([np.loadtxt(io.StringIO(raw.split('\n',1)[1]),delimiter=',')[:,1] for raw in P('../package/inputs/NEW21_I7D_D05.inc').read_text().split('*Amplitude')[1:]],axis=1)
grid=np.r_[np.arange(0,21000,50),20999];t=np.arange(21000)*.005
navy='#234d73';teal='#067e75';orange='#bf5429';grey='#a0b2c0'
rec=[];data={};bars=None;repo=[]
for key in ['R46_33_L','R46_33_U','R46_36_U','RNA']:
 a=np.stack([np.load(s+'.npz')[key][o:,2:]+b for s,o,b in zip(cases,[0,6000,6000],[g,0,g])])
 mag=np.linalg.norm(a,axis=-1)
 assert np.max(abs(a[2]-a[1]-a[0]))<1e-5
 u=mag.argmax(1);q=grid[mag[:,grid].argmax(1)]
 for ix,indices in enumerate([u,q]):
  for it,j in enumerate(indices):
   fi=a[0,j];se=a[1,j];cos=float(fi@se/(np.linalg.norm(fi)*np.linalg.norm(se)))
   row=dict(site=key,controlled_by=tags[it],grid_ms=[5,250][ix],since_eq_s=t[j],global_s=t[j]+30,theta_deg=np.degrees(np.arccos(np.clip(cos,-1,1))),cross_term=2*fi@se)
   for z,tag in enumerate(tags):
    row[tag+'_X']=a[z,j,0];row[tag+'_Z']=a[z,j,1];row[tag+'_abs']=mag[z,j]
   rec.append(row)
 if key=='R46_33_U':
  bars=np.array([mag[:,grid].max(axis=1),mag.max(axis=1)])
  data={'t_s':t,'E':mag[0],'W':mag[1],'WE':mag[2]}
  for i in np.unique(np.r_[grid,np.flatnonzero((t>=48.1)&(t<=49.1)),u]):
   repo.append(dict(index=i,t_eq_s=t[i],in_250ms=int(i in set(grid)),E=mag[0,i],W=mag[1,i],WE=mag[2,i]))
pd.DataFrame(rec).to_csv('paired_vectors.csv',index=False,lineterminator='\n',float_format='%.10g')
pd.DataFrame(repo).to_csv('sampling_points.csv',index=False,lineterminator='\n',float_format='%.10g')
fig,(ax,bx)=plt.subplots(1,2,figsize=(9.4,3.55),gridspec_kw={'width_ratios':[1,1.35]})
fig.subplots_adjust(left=.079,right=.97,bottom=.22,top=.80,wspace=.24)
for x in [ax,bx]:
 x.set_ylim(0,3.04);x.set_yticks(np.arange(0,3.01,.5));x.grid(axis='y',lw=.6,c='#d7dfe4');x.set_axisbelow(True)
ax.set_ylabel('水平绝对加速度峰值（m/s²）')
ax.set_title('（a）输出间隔改变控制工况',pad=19,fontsize=11)
for i,(row,col,name) in enumerate(zip(bars,[grey,navy],['0.25 s','0.005 s'])):
 rect=ax.bar(np.arange(3)+(i-.5)*.38,row,width=.35,color=col,label=name)
 ax.bar_label(rect,fmt='%.2f',fontsize=8.5,padding=3)
ax.set_xticks(np.arange(3),cn)
ax.legend(loc='upper center',frameon=False,ncol=2,bbox_to_anchor=(.5,-.08),fontsize=9)
bx.set_title('（b）单震高频响应与原留帧时刻',pad=19,fontsize=11)
sel=(t>48.09)&(t<49.11);s=grid[(t[grid]>48.09)&(t[grid]<49.11)]
bx.plot(t[sel],data['E'][sel],c=navy,lw=1.3,label='0.005 s 时程')
bx.scatter(t[s],data['E'][s],s=31,zorder=5,edgecolor=orange,facecolor='white',lw=1.6,label='0.25 s 取样')
j=data['E'].argmax();bx.plot(t[j],data['E'][j],'o',color=orange,ms=4)
bx.annotate('48.675 s，2.734 m/s²',xy=(t[j],data['E'][j]),xytext=(48.15,2.68),arrowprops={'arrowstyle':'->','color':orange,'lw':1.1},color=orange,fontsize=8.7)
bx.set_xlim(48.10,49.10);bx.set_xticks([48.2,48.4,48.6,48.8,49])
bx.set_xlabel('起震后时间（s）');bx.set_ylabel('水平绝对加速度（m/s²）',labelpad=3)
bx.legend(frameon=False,ncol=2,bbox_to_anchor=(.5,1.055),loc='center',fontsize=8)
for ext in ['svg','pdf','png']:fig.savefig('sampling90.'+ext,dpi=240,bbox_inches='tight',facecolor='white')
print(bars)