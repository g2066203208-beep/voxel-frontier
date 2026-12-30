"""Archive-derived wind series and performance. Data provenance: wind_archive.py."""
from plot_style import *
from wind_archive import psd
WIND=['winduvw','windpsd','windresponse']
def series():
    with np.load(D/'wind114.npz',allow_pickle=False)as z:
        return z['uvw_mmps'].astype(float)/1000,z['t'],z['sync']
def inputs(ax,x,y,k,idx,ticks,lim,ylabel,lw=.38):
    assert y.max()<=lim[1] and y.min()>=lim[0]
    ax.set(xlim=(100,700),ylim=lim,xticks=np.arange(100,701,100),yticks=ticks)
    if idx==0:ax.set_ylabel(ylabel,labelpad=4,linespacing=1.04)
    else:ax.tick_params(axis='y',labelleft=False)
    ax.tick_params(axis='x',length=2.0)
    if lim[0]<0 and lim[1]<15:ax.axhline(0,lw=.5,c='#B2C4D2')
    line(ax,x,y,idx,lw=lw,ls='-',solid_joinstyle='round')
    grid(ax)
def plot_winduvw():
    u,_,_=series();t=np.arange(4000,28000)*.025
    labels=['纵向风速','横向风速','竖向风速']
    with matplotlib.rc_context({'path.simplify':False}):
        f,axes=layout(3,2,92,left=.135,right=.973,top=.91,bottom=.142,hspace=.17,wspace=.177,sharex=True,sharey='row')
        for j,c in enumerate([blue,rust]):
            for i,ax in enumerate(axes[:,j]):
                inputs(ax,t,u[j,0,:,i],i,j,[[0,10,20],[-8,0,8],[-6,0,6]][i],
                       [(-1.9,25),(-10,10),(-8,8)][i],labels[i]+'\n/ (m·s⁻¹)',.30)
                if i==0:sub(ax,['(a)  正常湍流，S01','(b)  极端湍流，S01'][j],color=c,pad=5.5)
                if i==2:ax.set_xlabel('风场时间 / s',labelpad=2.5)
        f.align_ylabels(axes[:,0])
        save(f,'winduvw')
def plot_windpsd():
    u,_,_=series();fr,S,R=psd(u[:,:,:,0])
    with matplotlib.rc_context({'path.simplify':False}):
        f,axes=layout(1,2,78,left=.121,right=.973,top=.791,bottom=.185,wspace=.10,sharey=True)
        for j,(ax,c)in enumerate(zip(axes,[blue,rust])):
            assert S[j].min()>1e-5 and max(S[j].max(),R[j].max())<1e3
            ax.set_xscale('log');ax.set_yscale('log')
            ax.set(xlim=(.0046,23),ylim=(1e-5,1e3),xticks=[.01,.1,1,10],yticks=10.**np.arange(-5,4,2),xlabel='频率 / Hz')
            ax.grid(True,axis='both',which='major',ls='-',color=pale)
            ax.yaxis.set_minor_locator(mt.NullLocator())
            ax.xaxis.set_minor_locator(mt.LogLocator(base=10,subs=(.2,.5),numticks=20))
            ax.tick_params(which='minor',length=1.65)
            if not j:ax.set_ylabel('纵向功率谱密度 / [(m/s)²/Hz]')
            ax.fill_between(fr,S[j].min(0),S[j].max(0),color=sky,lw=0)
            line(ax,fr,S[j].mean(0),0,lw=.62,ls='-',color=blue)
            line(ax,fr,R[j],ls=(0,(4,2)),lw=1.16,color=rust)
            sub(ax,['(a)  正常湍流','(b)  极端湍流'][j],pad=5.5)
        handles=[Line2D([],[],c=blue,lw=1.1),Rectangle((0,0),1,1,fc=sky),Line2D([],[],c=rust,ls=(0,(4,2)),lw=1.16)]
        legend(f,handles,['六风样平均谱','六风样最小值至最大值','Kaimal 参考谱'],3,y=.999,x=.515,columnspacing=1.25)
        save(f,'windpsd')
def plot_windresponse():
    _,t,z=series()
    s=data('wind36_check')
    with matplotlib.rc_context({'path.simplify':False}):
        f=fig(148);axes=f.subplots(4,2,sharex=True,sharey='row')
        f.subplots_adjust(left=.144,right=.973,top=.944,bottom=.385,hspace=.155,wspace=.18)
        labels=['轮毂风速\n/ (m·s⁻¹)','轴向推力\n/ MN','塔顶前后向\n位移 / m','塔底前后向\n弯矩 / (MN·m)']
        for j,c in enumerate([blue,rust]):
            for i,ax in enumerate(axes[:,j]):
                s0=z[j,:,i]/[1,1000,1,1000][i]
                inputs(ax,t,s0,i,j,[[0,10,20],[.5,1,1.5,2.0],[.5,1.,1.5],[50,150,250,350]][i],
                       [(-2,26),(.26,2.29),(.17,2.15),(10,367)][i],labels[i],.35 if i<2 else .55)
                tx=t[s0.argmax()];v=s0.max()
                ax.plot(tx,v,marker='o',color=c,mec=white,mew=.48,ms=4.1,zorder=4)
                if i==0:sub(ax,['(a)  正常湍流，11.4 m/s','(b)  极端湍流，11.4 m/s'][j],color=c,pad=5.5)
                if i==3:ax.set_xlabel('OpenFAST 时间 / s',labelpad=2)
        f.align_ylabels(axes[:,0])
        # Eighteen within-seed contrasts. Show all points, never treat 36 records as independent.
        a=f.add_axes([.144,.058,.829,.177])
        a.set(xlim=(-.48,2.48),ylim=(-13,31),xticks=[0,1,2],xticklabels=['9.344 m/s','11.4 m/s','19.202 m/s'],yticks=[-10,0,10,20,30],ylabel='变化率 / %')
        a.axhline(0,c=grey,lw=.72);grid(a)
        for x in (.5,1.5):a.axvline(x,c='#CAD5DC',lw=.63,ls=(0,(3,2)))
        hs=[]
        for k,col in enumerate(['mean_F_MN','max_F_MN','max_M_MNm']):
            tb=s.pivot(index=['speed','seed'],columns='turbulence',values=col)
            d=100*(tb.ETM/tb.NTM-1)
            for j,(v,series0) in enumerate(d.groupby(level=0)):
                assert len(series0)==6 and ((series0<0).all() if k==0 else (series0>0).all())
                x=j+(k-1)*.29
                h=a.scatter(x+np.linspace(-.096,.096,6),series0.to_numpy(),s=12.3,marker=['o','s','^'][k],facecolors=palette[k],edgecolors=white,linewidths=.36,zorder=3)
                a.plot([x-.107,x+.107],[series0.median()]*2,c=ink,lw=.9,zorder=4)
            hs.append(h)
        hs.append(Line2D([],[],color=ink,lw=.95))
        f.text(.144,.294,'(c)  相同风速与种子下，极端湍流相对正常湍流的变化（各 6 对）',fontsize=9.0,va='center')
        legend(f,hs,['平均推力','推力峰值','塔底合弯矩峰值','中位数'],4,y=.276,x=.55,columnspacing=1.28,handletextpad=.4)
        save(f,'windresponse')
