
"""Continuous-share, block selection and whole-plate checks."""
from plot_style import *

def plot_switch():
    f=fig(96);a=f.add_axes([.123,.684,.812,.208])
    d=result('operating_segments')
    for k,r in enumerate(('D05','D07')):
        y=1-k
        for j,z in enumerate(d.loc[d.record==r].itertuples()):
            c=[blue,rust,teal,plum][j]
            a.add_patch(Rectangle((z.s0,y-.266),z.s1-z.s0,.532,fc=c,ec='none'))
            label=f'{z.time_s:.2f} s'
            mid=(z.s0+z.s1)/2
            if z.s1-z.s0>.123:
                a.text(mid,y,label,va='center',ha='center',color=white,size=8.9,weight='bold')
            else:
                x,yto={(0,1):(.565,1.82),(1,2):(.86,-.78),(1,3):(1.015,-.78)}[k,j]
                call(a,label,(mid,y),(x,yto),c,ha='center')
    a.set(xlim=(0,1),ylim=(-1.04,2.05),yticks=[0,1],yticklabels=['D07','D05'],xticks=np.arange(0,1.01,.2),xlabel='地震乘数份额 $s$')
    a.spines['left'].set_visible(False);a.tick_params(axis='y',length=0,pad=6)
    sub(a,'(a)  各份额区间的法兰弯矩控制时刻',pad=8)
    b=f.add_axes([.115,.14,.365,.316]);c=f.add_axes([.606,.14,.367,.316])
    s=np.unique(np.r_[np.linspace(.52,.64,701),.57540852691]);p=[]
    for i,z in enumerate(d.loc[d.record=='D05'].itertuples()):
        vals=np.hypot(z.wx*(1-s)+s*z.ex,z.wz*(1-s)+s*z.ez)
        p.append(vals)
        line(b,s,vals,i,lw=1.15,label='%.2f'%z.time_s)
    y=np.max(p,0)
    b.set(ylim=(30,43.5),yticks=[30,34,38,42],ylabel='归一化弯矩 / (MN·m)')
    for t in [.55357299043,.60883192238]:
        b.axvline(t,c=grey,ls=':',lw=.65,zorder=0)
        b.scatter(t,np.interp(t,s,y),s=14,c=ink,ec=white,lw=.4,zorder=6)
    b.legend(loc='lower left',handletextpad=.3,handlelength=1.45,labelspacing=.15,fontsize=7.65,borderaxespad=.28)
    sub(b,'(b)  D05 三个候选时刻（s）',pad=6)
    miss=100*np.maximum(0.,1.-np.maximum(p[0],p[2])/y)
    i=miss.argmax()
    c.fill_between(s,0,miss,color=sand)
    line(c,s,miss,color=rust)
    c.plot(s[i],miss[i],marker='o',c=rust,ms=4.6)
    call(c,'2.145%',(s[i],miss[i]),(.596,2.39),rust)
    c.axhline(1,c=ink,lw=.7,ls='--')
    c.set(ylim=(-.10,2.75),yticks=[0,.5,1,1.5,2,2.5],ylabel='峰值低估率 / %')
    sub(c,'(c)  不取 93.25 s 的后果',pad=6)
    for ax in [b,c]:
        ax.set(xlim=(.52,.64),xticks=[.52,.56,.6,.64],xlabel='地震乘数份额 $s$')
        grid(ax)
    save(f,'switch')

def plot_share():
    f,axes=layout(1,2,73,left=.113,right=.97,bottom=.184,top=.862,wspace=.36)
    a,b=axes
    s=result('sampling')
    r=result('robustness')
    rows=[s.loc[s.method=='grid9','worst_pct'],r.mm9_hi_pct,
          result('allocation_cases').query('budget==2179').error_pct,s.loc[s.method=='min1','worst_pct']]
    labs=['九点法','逐组重选','跨组调配','按 1% 选帧']
    hs=[]
    for i,q in enumerate(rows):
        assert len(q)==630
        x=np.sort(np.clip(q.to_numpy(),0,100));u=np.r_[0,x,16]
        hs.append(line(a,u,np.searchsorted(x,u,'right'),i,lw=1.21,label=labs[i],drawstyle='steps-post'))
    a.axvline(1,c=grey,lw=.7,ls=':')
    a.set(xlim=(-.43,16),xticks=[0,4,8,12,16],xlabel='组内最大低估率 / %',ylim=(0,667),yticks=[0,150,300,450,630],ylabel='累计工况数')
    a.legend(loc='lower right',fontsize=8.05,labelspacing=.28)
    grid(a);sub(a,'(a)  630 组的误差分布')
    c=result('allocation_frontiers')
    eps=np.linspace(0,5,1001)
    # Skip the zero-loss last option in each group. Numerical brackets in the source data.
    v=np.sort(c[c.k<c.groupby('case').k.transform('max')].hi_pct.to_numpy())
    frames=630+len(v)-np.searchsorted(v,eps,'right')
    line(b,eps,frames,0,lw=1.55,drawstyle='steps-post')
    b.set(xlim=(-.18,5.3),ylim=(1740,2560),ylabel='合计帧数',xlabel='容许低估率 / %',xticks=np.arange(6),yticks=[1800,2000,2200,2400])
    for x,y,xt,yt in [(0,2486,.92,2482),(1,2218,2.05,2320),(2,2065,3.0,2150),(5,1826,4.3,1960)]:
        b.plot(x,y,'o',color=rust,ms=4.6,mec=white,mew=.55)
        call(b,str(y),(x,y),(xt,yt),rust,ha='center')
        assert frames[200*x]==y
    grid(b);sub(b,'(b)  达到给定误差所需的帧数')
    save(f,'share')

def plot_mixed():
    f=fig(93);a=f.add_axes([.128,.586,.356,.30]);b=f.add_axes([.608,.586,.356,.30]);d=data('mixed_example')
    for i,(a1,center)in enumerate(((a,74.5),(b,132.25))):
        x=d[(d.seconds>=center-.50)&(d.seconds<=center+.50)]
        a1.axvspan(center,center+.25,fc=sea,zorder=-1)
        line(a1,x.seconds,x.outer_MPa,color=blue,lw=1.15,marker='o',ms=3.3,mec=white,mew=.35)
        coarse=x[x.C31_r03125_MNm.notna()]
        a1.plot(coarse.seconds,coarse.outer_MPa,marker='s',ls='none',ms=4.5,mfc=white,mec=ink,mew=.9)
        p=x.loc[x.outer_MPa.idxmax()]
        if i:
            p=x.loc[x.loc[(x.seconds>=center)&(x.seconds<center+.25)].outer_MPa.idxmax()]
        a1.plot(p.seconds,p.outer_MPa,'o',color=rust,ms=4.6)
        if not i:call(a1,'124.825',(p.seconds,p.outer_MPa),(74.27,126.7),rust,ha='center')
        else:call(a1,'109.041',(p.seconds,p.outer_MPa),(132.22,121.2),rust,ha='center')
        a1.set(xlim=(center-.50,center+.50),xticks=[center-.5,center,center+.5],ylim=(80,132),
               yticks=[80,90,100,110,120,130],xlabel='时间 / s')
        grid(a1)
        sub(a1,['(a)  联合选入，编号 98','(b)  粗时刻选取，编号 329'][i],pad=6)
    a.set_ylabel('外区等效应力 / MPa')
    c=f.add_axes([.125,.133,.834,.224]);s=d.groupby('block').max()
    t=50+s.index.to_numpy()*.25
    bands=[('inner_MPa','内区应力，$r=1$'),('C31_r03125_MNm','C31 弯矩，$r=0.3125$')]
    # Show the best competing blocks rather than re-scaling an unlabelled truncated bar chart.
    m=[]
    for k,(col,lab)in enumerate(bands):
        top=s[col].nlargest(3)
        xx=np.arange(3)+k*3.75
        y=100*(1-top.to_numpy()/top.max())
        c.scatter(xx,y,s=26,marker='os'[k],facecolor=palette[k],edgecolor=white,linewidth=.5,zorder=4)
        for j,item in enumerate(y):
            c.vlines(xx[j],0,item,color=palette[k],lw=.95,zorder=2)
            c.text(xx[j],item+(.4 if item>0 else 1.40),f'{item:.3f}',size=8.2,c=palette[k],ha='center')
            m.append((xx[j],str(top.index[j])))
        c.text(xx[1],7.2,lab,ha='center',va='center',size=8.5,color=palette[k])
    c.set(xlim=(-.6,6.35),ylim=(-.45,8),xticks=[q[0]for q in m],xticklabels=[q[1]for q in m],xlabel='时段编号（分别列出低估率最小的三段）',ylabel='低估率 / %',yticks=[0,2,4,6,8])
    c.axhline(1,c=ink,ls='--',lw=.8,zorder=1)
    c.text(2.84,1.29,'1%',ha='center',size=8.0)
    c.axvline(2.865,color=pale,lw=.8,zorder=-1)
    grid(c)
    f.text(.545,.402,'(c)  两项指标在给定地震倍数下的时段选择',ha='center',fontsize=9.4)
    a0=Line2D([],[],color=blue,marker='o',ms=3.4,lw=1.2)
    b0=Line2D([],[],color=ink,marker='s',mfc=white,ms=4.5,ls='none')
    legend(f,[a0,b0,Rectangle((0,0),1,1,fc=sea)],['0.05 s 监测值','0.25 s 粗时刻','入选时段'],3,y=1.0)
    save(f,'mixed')

def whole_curves():
    key='W50S06P_R05_180_30'
    with np.load(INP/'endpoint.npz',allow_pickle=False)as z:
        t,x,y=z[key+'_ends'].T;q=z[key]
    r=np.linspace(.3125,1,601);U=np.outer(x,1-r)+np.outer(y,r)
    def low(idx):
        h=np.maximum(np.abs((1-r)*x[idx]-r*y[idx]),np.sqrt(q[idx]@np.vstack([np.ones_like(r),r,r*r])).max(axis=0))
        return h
    assert abs(t[234]-88.5)<1e-7
    L=np.array([low(i)for i in (233,234,235)])
    B=np.vstack([U[:233],U[236:]]).max(axis=0)
    assert np.max(B-L.max(0))<1e-8
    return t,x,y,r,U,L,B

def plot_bound():
    f,ax=layout(1,2,74,left=.113,right=.97,bottom=.194,top=.866,wspace=.38,gridspec_kw={'width_ratios':[1,1]})
    t,x,y,r,U,L,B=whole_curves();a,b=ax
    d=r<.526
    a.fill_between(r,L.max(0),U[[233,234,235]].max(0),alpha=1,fc=sky,label='三帧上下界')
    line(a,r,L.max(0),0,label='已选下界')
    line(a,r,U[[233,234,235]].max(0),0,ls='--',label='已选上界')
    line(a,r,B,1,ls='-.',label='未选上界')
    a.set(xlim=(.30,1.016),ylim=(360,604),xticks=[.3125,.5,.75,1],xticklabels=['0.3125','0.50','0.75','1.00'],yticks=[380,430,480,530,580],ylabel='全板等效应力 / MPa',xlabel='地震效应倍数 $r$')
    a.legend(loc='upper left',fontsize=7.8,borderaxespad=.15,labelspacing=.18)
    sub(a,'(a)  同时保留相邻三帧')
    I=[234]
    for i,j in enumerate((233,235)):
        loss=100*np.maximum(0.,1-L[1]/U[j])
        line(b,r[d],loss[d],i,label=f'{t[j]:.2f} s')
        if not i:
            assert abs(loss.max()-1.54945413)<1e-6
            b.plot(r[0],loss[0],'o',c=blue,ms=4)
            call(b,'1.549%',(r[0],loss[0]),(.355,1.58),blue)
    b.set(xlim=(.3,.52),ylim=(-.045,1.81),xticks=[.3125,.38,.44,.5],xticklabels=['0.3125','0.38','0.44','0.50'],yticks=[0,.5,1,1.5],xlabel='地震效应倍数 $r$',ylabel='可能低估率 / %')
    b.axhline(1,c=grey,ls=':',lw=.8)
    b.legend(fontsize=8.05,loc='upper right',bbox_to_anchor=(1,.826),borderaxespad=.1)
    sub(b,'(b)  只保留 88.50 s')
    for a1 in ax:grid(a1)
    save(f,'bound')
SELECTION=['switch','share','mixed','bound']
if __name__=='__main__':run(SELECTION,globals())
