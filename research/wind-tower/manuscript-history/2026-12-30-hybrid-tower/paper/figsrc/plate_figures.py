
"""Figures on redistribution, spatial transfer and two contact surfaces."""
from plot_style import *

def plot_partition():
    f=fig(91)
    a=f.add_axes([.128,.595,.842,.292])
    b=f.add_axes([.138,.153,.361,.27]);c=f.add_axes([.596,.153,.373,.27])
    d=result('line_terms');t=d.time.to_numpy()
    assert np.allclose(d.B-d.A,d.geometry+d.gravity_shift+d.dynamic_shift,atol=1e-8)
    X=d.loc[d.time==59.25].iloc[0]
    line(a,t,d.A,0,lw=1.05,label='原构造')
    line(a,t,d.B,1,ls=(0,(3.7,1.3)),lw=1.0,label='内悬臂加厚')
    a.set(xlim=(30,135),xticks=[30,45,60,75,90,105,120,135],ylim=(-319,-299.6),ylabel='环向弯曲项 / MPa',xlabel='时间 / s',yticks=[-318,-314,-310,-306,-302])
    a.legend(loc='upper left',ncol=2,bbox_to_anchor=(.003,1.045),columnspacing=1.0)
    a.axvline(59.25,color=grey,lw=.7,ls=':')
    sub(a,'(a)  421 个存档时刻的同位弯曲应力')
    line(b,t,d.B-d.A,2,ls='-',lw=1.05)
    b.plot([X.time],[X.B-X.A],'o',color=rust,zorder=5)
    b.set(xlim=(30,135),xticks=[30,60,90,120],ylim=(.725,.875),yticks=[.75,.80,.85],ylabel='改后值减原值 / MPa',xlabel='时间 / s')
    call(b,'59.25 s',(.0+X.time,X.B-X.A),(80,.738),rust)
    sub(b,'(b)  有符号变化量')
    vals=[X.geometry,X.gravity_shift,X.dynamic_shift,X.B-X.A]
    bottoms=[0,vals[0],sum(vals[:2]),0]
    c.set(xlim=(-.55,3.55),ylim=(-4.6,30),xticks=[0,1,2,3],xticklabels=['几何','平衡态','动力','合计'],yticks=[0,10,20,30])
    for i,(v,y,cc) in enumerate(zip(vals,bottoms,[teal,rust,rust,ink])):
        c.bar(i,v,bottom=y,color=cc,width=.62,edgecolor=cc,lw=.3)
        if i<3:c.plot([i+.31,i+.69],[v+y]*2,ls=':',lw=.75,c=grey)
        yy=[24.6,12.4,5.3,2.1][i]
        c.text(i,yy,f'{v:+.3f}'.replace('-','−'),size=7.95,color=ink if i!=1 else white,
               ha='center',va='bottom'if i!=1 else'center',rotation=90 if i==1 else 0)
    c.set_xlabel('应力分解项（MPa）')
    sub(c,'(c)  59.25 s 的分项贡献')
    c.axhline(0,c=grey,lw=.6)
    for k in (a,b,c):grid(k)
    save(f,'partition')

def section():
    with np.load(INP/'sections9216.npz',allow_pickle=False) as z:
        return [z[k]for k in ['r','angle','zone','area','A100','F103844']]

def plot_map():
    from matplotlib.colors import BoundaryNorm
    r,t,zone,area,A,B=section()
    # Preserve the exact 88 projected lines per local 10-degree sector.
    ids=np.flatnonzero((zone==0)&(t>275)&(t<285))
    assert 5018 in ids and len(ids)==88
    rr=np.array([1.621,1.679,1.707,1.7275,1.741,1.758,1.7765,1.808])
    cc=np.unique(np.round(t[ids],2))
    x=np.argmin(abs(cc[None,:]-t[ids,None]),1); y=np.argmin(abs(rr[None,:]-r[ids,None]),1)
    assert np.max(abs(rr[y]-r[ids]))<.00055 and len(set(zip(x,y)))==88
    colors=['#163F68','#286994','#5694B9','#ABD4E5','#D8ECF3','#FBE6D2','#F6BC90','#E9824B','#C94722','#9C2418']
    limits=[-10,-6,-3,-1,-.2,0,.2,1,3,6,10];cmap=ListedColormap(colors);norm=BoundaryNorm(limits,len(colors))
    f=fig(83);a=f.add_axes([.125,.344,.394,.491]);b=f.add_axes([.582,.344,.394,.491])
    for i,(ax,j)in enumerate(zip([a,b],[2,3])):
        delta=abs(B[2,:,j])-abs(A[2,:,j])
        z=np.full((8,12),np.nan);z[y,x]=delta[ids]
        ax.set_facecolor('#F1F3F5')
        image=ax.pcolormesh(np.arange(13)-.5,np.arange(9)-.5,z,cmap=cmap,norm=norm,edgecolors='white',linewidth=.4)
        mark=np.flatnonzero(ids==5018)[0]
        ax.add_patch(Rectangle((x[mark]-.44,y[mark]-.44),.88,.88,fill=False,ec=ink,lw=1.45))
        ax.add_patch(Rectangle((x[mark]-.34,y[mark]-.34),.68,.68,fill=False,ec='white',lw=.72))
        ax.text(5.5,4.5,'×',ha='center',va='center',color=grey,size=9.5)
        ticks=[0,2,4,7,9,11]
        ax.set(xticks=ticks,xticklabels=[f'{cc[v]-280:+.2f}'.replace('-','−') for v in ticks],
               yticks=np.arange(len(rr)),xlabel='相对 280° 的角度 / (°)')
        ax.tick_params(axis='x',labelsize=7.15,length=1.8,pad=2)
        if i==0:
            ax.set_yticklabels([f'{v:.3f}' for v in rr]);ax.set_ylabel('半径（约） / m')
        else:ax.set_yticklabels([]);ax.tick_params(axis='y',length=0)
        ax.tick_params(axis='y',labelsize=8)
        pct=np.average(delta[zone==0]>0,weights=area[zone==0])*100
        ax.set_title(['(a)  弯曲项绝对值','(b)  厚向最大等效应力'][i]+f'\n全加厚区增大面积占 {pct:.2f}%',pad=6,fontsize=9.1)
    bar=f.add_axes([.156,.139,.77,.038]);obj=f.colorbar(image,cax=bar,orientation='horizontal',ticks=limits,spacing='uniform')
    obj.ax.set_xticklabels([f'{v:g}'.replace('-','−')for v in limits]);obj.ax.tick_params(length=2,pad=2,labelsize=7.8)
    f.text(.53,.024,'改后减原值 / MPa　　黑框为截线 5018，灰格无对应截线',ha='center',fontsize=8.45)
    save(f,'map')

def plot_transfer():
    sys.path.insert(0,str(SCI/'src'))
    from circumference import RepeatedSectors,predict
    r,t,zone,area,A,B=section()
    sectors=RepeatedSectors(r,t,area,zone,12)
    group=sectors.idx[np.flatnonzero((sectors.idx==5018).any(axis=1))[0]]
    P,aux=predict(A[:2],B[:2],A[2],sectors)
    f=fig(86);a=f.add_axes([.017,.205,.394,.646]);a.set_aspect('equal');a.set_axis_off()
    a.set(xlim=(-3,3),ylim=(-3.1,3))
    a.add_patch(Wedge((0,0),2.485,0,360,width=.885,fc='#E8EFF1',ec=grey,lw=.68))
    for j in np.arange(12):
        ang=j*np.pi/6
        a.plot([1.6*np.cos(ang),2.485*np.cos(ang)],[1.6*np.sin(ang),2.485*np.sin(ang)],lw=.5,color=grey)
    for ang in np.arange(36)*np.pi/18:
        a.add_patch(Circle((1.75*np.cos(ang),1.75*np.sin(ang)),.055,fc=white,ec=grey,lw=.46))
    u=r[group]*np.cos(np.radians(t[group]));v=r[group]*np.sin(np.radians(t[group]))
    a.scatter(u,v,marker='o',color=teal,edgecolors=white,s=22,lw=.45,zorder=6)
    k=np.where(group==5018)[0][0]
    a.scatter(u[k],v[k],marker='o',color=rust,edgecolors=white,s=28,lw=.4,zorder=7)
    call(a,'5018',(u[k],v[k]),(1.29,-2.72),rust,ha='center')
    a.text(0,0,'12 个扇区\n间隔 30°',size=8.7,ha='center',va='center')
    a.text(2.76,0,'0°',ha='center',va='center',size=8.0)
    a.text(0,2.72,'90°',ha='center',va='center',size=8.0)
    sub(a,'(a)  截线的周向对应',pad=6)
    w=f.add_axes([.553,.592,.404,.277]);b=f.add_axes([.553,.215,.404,.277])
    for i,(ax,c) in enumerate(zip([w,b],[0,2])):
        actual=(B[2,group,c]-B[1,group,c])-(A[2,group,c]-A[1,group,c])
        pred=P['pair'][group,i]-P['reuse'][group,i]
        r1=line(ax,t[group],actual,0,marker='o',ms=3.65,lw=1.06)
        r2=line(ax,t[group],pred,1,marker='s',ms=3.25,lw=1.0,mfc='white')
        ax.axhline(0,color=grey,lw=.52,zorder=0)
        ax.axvline(t[group[k]],color=grey,lw=.68,ls=':',zorder=0)
        ax.set(xlim=(-4,357),xticks=[0,90,180,270,350],yticks=[-.6,0,.6]if i==0 else [-.2,0,.2],ylabel=['膜项 / MPa','弯曲项 / MPa'][i])
        if i==0:ax.set_xticklabels([]);sub(ax,'(b)  59.25 s 的动力增量之差')
        else:ax.set_xlabel('周向角 / (°)')
        grid(ax)
    f.text(.211,.164,'对应半径 1.728 m',ha='center',va='center',size=8.7,c=grey)
    legend(f,[r1,r2],['改型计算值减原值','一阶分量联合修正'],2,y=.091,x=.475,columnspacing=1.7)
    save(f,'transfer')

def plot_errors():
    d=result('secant_error').query("band=='whole' and target in ('IR120','F103844')").reset_index(drop=True)
    f=fig(97);a=f.add_axes([.108,.589,.873,.289]);b=f.add_axes([.108,.20,.873,.242])
    x=np.arange(len(d));cols=[blue,teal,rust]
    g=result('field_transfer').query("band=='whole' and method=='scalar'").set_index(['target','time_s'])
    sc=[g.loc[(z.target,z.time_s),'linear_RMSE_MPa']for z in d.itertuples()]
    hs=[]
    for j,values in enumerate((d.reuse_rms,sc,d.residual_rms)):
        hs.append(a.bar(x+(j-1)*.245,values,.222,color=cols[j],ec=cols[j],lw=.3))
    a.set(ylabel='均方根误差 / MPa',ylim=(0,max(max(sc),d.reuse_rms.max())*1.23),xticklabels=[])
    a.text(1,.95*a.get_ylim()[1],'内悬臂加厚',ha='center',va='top',size=8.6)
    a.text(6.5,.95*a.get_ylim()[1],'IR120 联动改型',ha='center',va='top',size=8.6)
    legend(f,hs,['沿用增量','分量修正','联合修正'],3,y=.998)
    v=0;parts=[];q=d[['other_harmonics_share','other_component_share','coefficient_share']].to_numpy().T*100
    assert np.allclose(q.sum(0),100,atol=.001)
    for i,values in enumerate(q):
        parts.append(b.bar(x,values,width=.70,bottom=v,color=[gold,blue,teal][i],ec='none',lw=0))
        v+=values
    b.set(yticks=[0,25,50,75,100],ylim=(0,100),ylabel='误差平方占比 / %',xlabel='各构造的存档时刻 / s')
    b.set_xticks(x,[f'{t:.2f}'for t in d.time_s],rotation=35,ha='right',rotation_mode='anchor')
    b.tick_params(axis='x',labelsize=7.85)
    legend(f,parts,['其余周向分量','正交分量','平行系数偏差'],3,y=.542,columnspacing=1.15)
    for k in [a,b]:
        k.set_xlim(-.58,len(d)-.45)
        k.axvline(2.5,lw=.75,ls='--',c=grey)
        grid(k)
    save(f,'errors')

def plot_bearing():
    d=data('bearing_static')
    f,(a,b)=layout(1,2,73,left=.104,right=.97,top=.751,bottom=.184,wspace=.39)
    hs=[]
    for j,n in enumerate(['elastic','finite_elastic','original','finite']):
        u=d[d.case==n]
        for ax,m in [(a,'max_mm'),(b,'max_MPa')]:
            h=line(ax,u.step_fraction*100,u[m],j,marker=['o','s','^','D'][j],ms=3.4,markevery=(j%3,3),mfc='white' if j in (1,3)else palette[j],lw=1.18)
            ax.set(xlim=(0,102),xticks=[0,25,50,75,100],xlabel='静力步进度 / %')
        hs.append(h)
    a.set(ylim=(0,24),ylabel='最大节点开距 / mm',yticks=[0,5,10,15,20])
    b.set(ylim=(0,153),ylabel='最大接触压力 / MPa',yticks=[0,30,60,90,120,150])
    for ax in (a,b):grid(ax)
    legend(f,hs,['小变形 · 弹性','大变形 · 弹性','小变形 · 弹塑性','大变形 · 弹塑性'],2,y=1.,columnspacing=2.7)
    save(f,'bearing')

def plot_seam():
    d=data('joint_nodes');d['rr']=d.radius_m.round(3)
    f,axes=layout(2,2,h=90,left=.128,right=.971,top=.816,bottom=.14,wspace=.28,hspace=.265,sharex=True)
    for j,n in enumerate(('GAP56','GAP70')):
        s=d.loc[d.job==n]
        for i,ch in enumerate(['COPEN_mm','CPRESS_MPa']):
            ax=axes[i,j];hs=[]
            for k,(rr,g) in enumerate(s.groupby('rr')):
                g=g.sort_values('theta_deg');t=g.theta_deg.to_numpy();y=g[ch].to_numpy()
                assert len(t)==48
                h=line(ax,np.r_[t,360],np.r_[y,y[0]],k,ls=styles[k],marker='os^'[k],ms=2.9,markevery=(k,3),mfc='white',lw=1.06)
                hs.append(h)
            ax.axhline(0,color=ink,lw=.5,zorder=0)
            ax.set(xlim=(0,360),xticks=[0,90,180,270,360])
            if i==0:
                sub(ax,['(a)  56 m/s，分离 0/144','(b)  70 m/s，分离 91/144'][j],pad=6)
                ax.set(ylim=(-.13,.38)if j==0 else(-2,35),yticks=[-.1,0,.1,.2,.3]if j==0 else[0,10,20,30])
            else:ax.set(xlabel='周向角 / (°)',ylim=(-1,21)if j==0 else(-2,46),yticks=[0,5,10,15,20]if j==0 else [0,10,20,30,40])
            if j==0:ax.set_ylabel(['开距 / mm','接触压力 / MPa'][i])
            grid(ax)
    legend(f,hs,['半径 2.311 m','半径 2.518 m','半径 2.725 m'],3,y=.997)
    save(f,'seam')

PLATE=['partition','map','transfer','errors','bearing','seam']
if __name__=='__main__':run(PLATE,globals())
