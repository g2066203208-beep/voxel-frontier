"""Independent read-back and plotting of the new BF8 results. Run after scenario.py."""
from pathlib import Path
import csv,json,os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from scipy.signal import lsim
from hashlib import sha256
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import findfont
out=Path(__file__).resolve().parent
def get(name):
    with (out/name).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def f(rows,k):return np.array([float(r[k]) for r in rows])
S=next(r for r in get('site.csv') if r['scenario']=='I7R')
T1=float(S['T1_s']);tg=float(S['tg_s'])
all_tar=get('targets.csv')
tar=[r for r in all_tar if r['scenario']=='I7R']
psa=[r for r in get('raw_spectra.csv') if r['eq']=='EQ07']
targ=np.array([[.04,.12,.28],[.08,.23,.50],[.16,.45,.90]])
assert len(get('site.csv'))==9
for i,r in enumerate(get('site.csv')):
    g=targ.flat[i]*9.81;t=.4 if i%3==2 else .35
    a=(.2**.9-.02*(6-5*t))*g
    assert abs(float(r['target_at_6'])-a)<1e-10 and abs(float(r['CD_at_T1'])-a*36/T1**2)<1e-10
    assert abs(float(r['CV_at_T1'])-a*6/T1)<1e-10
    tr=[s for s in all_tar if s['scenario']==r['scenario']]
    assert abs(float(tr[0]['CD_target'])-.45*g)<1e-10
    assert abs(f(tr,'CD_target').max()-g)<1e-10
T=f(tar,'T_s');cd=f(tar,'CD_target');cv=f(tar,'CV_target');fit=f(tar,'fit_mean')
j=np.argmin(abs(T-T1))
upper=5*f([r for r in get('raw_spectra.csv') if float(r['T_s'])==T1],'RotD50').mean()
assert abs(upper-float(S['upper_at_T1']))<1e-12
H=np.load(out/'histories.npz');ts=H['t_s'];p=H['T1_CD']
assert len(ts)==49800 and np.allclose(np.diff(ts),.005)
rows=get('combined.csv'); assert len(rows)==4
for r in rows:
    if float(r['damping'])!=.01:continue
    data=H[r['method']]
    for k in (0,1):
        assert np.allclose(np.linalg.norm((data[:,2:6]+data[:,6:10])[:,2*k:2*k+2],axis=1),data[:,10+k])
    assert np.allclose(np.max(data[:,-3:],axis=0),[float(r[key]) for key in ['U_m','A_ms2','tendon_delta_MPa']],rtol=1e-11)
    assert np.allclose(ts[np.argmax(data[:,-3:],axis=0)],[float(r[key]) for key in ['U_time_s','A_time_s','tendon_time_s']],rtol=1e-11)
scale=float(rows[0]['raw_scale'])
scaled=f(psa,'RotD50')*scale
checks=[]
angles=np.deg2rad(np.arange(180))
for period in (0,tg,T1):
    x=p[:,:2]
    if period:
        w=2*np.pi/period
        a=np.pad(x,((0,round(2*period/.005)),(0,0)))
        q=[]
        for b in a.T:
            _,u,_=lsim(([[0,1],[-w*w,-.1*w]],[[0],[-1]],[[w*w,0]],[[0]]),U=b,T=.005*np.arange(len(a)))
            q.append(u)
        x=np.stack(q,axis=1)
    v=np.median([np.abs(x[:,0]*np.cos(theta)+x[:,1]*np.sin(theta)).max() for theta in angles])
    err=abs(v/scaled[T==period].item()-1)
    assert err<1e-8
    checks.append(dict(period=period,RotD50_ms2=v,rel_err=err))
print(checks)
with (out/'readback.json').open('w') as h:
    json.dump(dict(histories_sha256=sha256((out/'histories.npz').read_bytes()).hexdigest(),
                   check_RotD50_direct_180_angles=checks,site_rows_checked=9,history_cases_checked=2),h,indent=2)
    h.write('\n')
try:findfont('Microsoft YaHei',fallback_to_default=False);font='Microsoft YaHei'
except ValueError:font='Noto Sans CJK SC'
mpl.rcParams.update({'font.family':font,'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#b2bcc8','axes.labelcolor':'#20344b','xtick.color':'#425568','ytick.color':'#425568','axes.unicode_minus':False,'path.simplify':False})
fig=plt.figure(figsize=(12.2,6.55),facecolor='white')
gs=fig.add_gridspec(2,2,width_ratios=[1,1.1],left=.07,right=.974,bottom=.15,top=.79,hspace=.5,wspace=.23)
l=fig.add_subplot(gs[:,0])
axes=[fig.add_subplot(gs[i,1]) for i in (0,1)]
navy='#143454';sea='#00897A';orange='#CC5623';grey='#92a6ba'
for ax in [l,*axes]:ax.grid(axis='y',lw=.55,c='#dee3e9');ax.set_axisbelow(True)
fig.text(.07,.916,'首阶对齐后，短周期谱值仍偏低',fontsize=19,color=navy,weight='bold')
fig.text(.07,.861,'Ⅱ类场地 · 第一组 · 7 度 0.10g 罕遇假设     |     5% 阻尼输入谱     |     1% 阻尼 BF8 线性响应     |     1ETM 11.4 m/s + EQ07',color='#475c70',fontsize=11)
l.set_title('a    水平拟加速度谱  (m/s²)',loc='left',color=navy,fontsize=11,pad=10)
l.axvspan(6.,9,color='#eff3f7')
l.plot(T,cd,c=navy,lw=2,label='目标谱及等位移延拓')
l.plot(T[T>=6],cv[T>=6],c=navy,ls=':',lw=2,label='等速度延拓')
l.plot(T,fit,c=sea,lw=1.9,ls='--',label='七组限幅拟合均谱')
l.plot(T,scaled,c=orange,lw=1.9,label='EQ07 × 4.41755')
l.scatter([tg,T1],[scaled[T==tg].item(),scaled[j]],color=orange,zorder=6,s=29)
l.set(xlim=(0,9),ylim=(0,7.2),xlabel='周期  (s)')
l.set_xticks([0,1,2,3,4,5,6,7,8,9])
l.legend(loc='upper right',fontsize=9,frameon=False)
l.annotate('0.40 s 处仅达目标的 40.4%',xy=(tg,scaled[T==tg].item()),xytext=(.58,.29),fontsize=9,color=orange,arrowprops=dict(arrowstyle='-',color=orange))
l.annotate('首阶 6.227 s',xy=(T1,scaled[j]),xytext=(6.5,1.8),fontsize=9,color=orange,arrowprops=dict(arrowstyle='-',color=orange))
l.text(6.12,3.0,'超过 6 s\n研究延拓',fontsize=9,color='#566a7e')
for i,ax in enumerate(axes):
    main=p[:,10+i];wind=np.linalg.norm(p[:,2+2*i:4+2*i],axis=1)
    ax.set_title(['b    顶部水平相对位移  (m)','c    顶部水平绝对加速度  (m/s²)'][i],loc='left',color=navy,fontsize=11,pad=10)
    ax.plot(ts,main,c=orange,lw=.85,label='组合')
    ax.plot(ts,wind,c=navy,lw=.75,label='单风')
    peak=main.argmax()
    ax.set(xlim=(30,279),ylim=(0,2.78))
    ax.set_xticks([30,60,90,120,150,180,210,240,270])
    ax.scatter([ts[peak]],[main[peak]],s=18,c=orange,zorder=5)
    ax.text(ts[peak],main[peak]+.19,f'{main[peak]:.4f}',fontsize=10,color=orange,ha='center')
    if i:ax.set_xlabel('全程时间  (s)')
    else:ax.legend(loc='upper right',ncol=2,frameon=False,fontsize=9)
fig.text(.07,.03,'EQ07 采用 NNZ 双水平记录，30 s 起震。图 b、c 采用等位移延拓倍率。仅作同窗响应研究，未通过全谱匹配，未核实嘉鱼场址。',fontsize=9,color='#536575')
fig.savefig(out/'comparison.png',dpi=145)
