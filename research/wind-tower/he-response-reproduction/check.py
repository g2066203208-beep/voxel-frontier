from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from scipy.signal import find_peaks
from scipy.linalg import expm
w=Path('work/he_response');o=Path('outputs/何泽瑜动力响应复现');o.mkdir(exist_ok=True)
import fitz,subprocess,io
doc=fitz.open(stream=subprocess.check_output(['git','-C','work/r57repo','show','7c09923:public/thesis-studio/documents/He_Zeyu_2024_hybrid_tower_thesis.pdf']),filetype='pdf')
reference=io.BytesIO(doc.extract_image(790)['image'])
rgb=np.array(Image.open(reference).convert('RGB'),dtype=int)
blue=(rgb[:,:,2]-rgb[:,:,0]>65)&(rgb[:,:,1]-rgb[:,:,0]>30)
x=np.arange(133,374);upper=np.array([(238-np.where(blue[20:238,i])[0][0]-20)/100 if blue[20:238,i].any() else np.nan for i in x]);y=np.nan_to_num(upper)
ids=find_peaks(y,distance=8,prominence=.045)[0];t=(x[ids]-110)*600/877;amp=y[ids];print(list(zip(t.round(1),amp.round(2))))
def fit(t,a):
 period=np.polyfit(np.arange(len(t)),t,1)[0];dec=-np.polyfit(t,np.log(a),1)[0];return [1/period,dec/np.hypot(2*np.pi/period,dec),np.exp(-dec*100)]
print('He',fit(t,amp))
pd.DataFrame({'peak_t_s':t,'peak_m':amp}).to_csv(o/'原图蓝线正峰.csv',index=False)
z=np.load('outputs/整塔简化研究_V2/simple_modes.npz');freq=z['freq'][0];om=2*np.pi*freq;xi=.014523/(2*om)+.00342442*om/2
time=np.arange(0,600.01,.025);state=np.array([1.,0.]);M=expm(.025*np.array([[0,1],[-om**2,-2*xi*om]]));u=[]
for tick in time:u.append(state[0]);state=M@state
u=np.array(u);ix=find_peaks(u)[0];print('R57',fit(time[ix],u[ix]),freq,xi)
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10});fig,ax=plt.subplots(1,2,figsize=(8.2,3.25),layout='constrained')
ax[0].plot(time[time<=40],u[time<=40],color='#285273');ax[0].set(xlabel='时间 / s',ylabel='归一化位移',title='R57 前后一阶模态自由衰减')
ref=t[0];ax[1].plot(t-ref,amp/amp[0],'o',markersize=3,label='何文图3-9蓝线读数');ax[1].plot(time[ix]-time[ix[0]],u[ix]/u[ix[0]],label='R57 单模态');ax[1].set(xlim=(0,158),ylim=(0,1.05),xlabel='相对首个比较峰的时间 / s',ylabel='归一化正峰值',title='峰值包络');ax[1].legend(frameon=False)
fig.savefig(o/'自由衰减核对.png',dpi=240)
