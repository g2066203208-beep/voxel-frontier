"""Redraw input figures from the numerical series and model settings."""
from plot_style import *
INPUTS=['capacity','histogram','turbgrid','interface','spectrum']
def plot_capacity():
    d=data('capacity')
    x=d.year.to_numpy();y=d.capacity_10000_kW.to_numpy();dy=np.diff(y)
    g=100*dy/y[:-1]
    assert dy[-1]==11933 and x[0]==2015 and x[-1]==2025
    f=fig(94)
    a=f.add_axes([.158,.701,.832,.277])
    b=f.add_axes([.158,.425,.832,.217])
    c=f.add_axes([.158,.138,.832,.227])
    for i,(ax,t,yt,m) in enumerate([(a,'累计装机容量\n/ 万 kW',[0,30000,60000],77000),(b,'年末净增量\n/ 万 kW',[0,5000,10000],14600),(c,'增长率 / %',[0,20,40],43)]):
        ax.set(xlim=(2014.42,2025.58),xticks=x,ylim=(0,m),yticks=yt)
        if i<2:ax.tick_params(axis='x',labelbottom=False,length=0)
        grid(ax)
        ax.set_ylabel(t,linespacing=1.04,labelpad=3)
        ax.yaxis.set_label_coords(-.119,.5)
    c.set_xlabel('年份')
    for ax,xx,yy,col in [(a,x,y,blue),(b,x[1:],dy,teal)]:
        ax.bar(xx,yy,.64,fc=col,zorder=3)
        for u,v in zip(xx,yy):
            ax.annotate(str(v),(u,v),(0,2),textcoords='offset points',va='bottom',ha='center',size=8.05)
    line(c,x[1:],g,1,marker='o',ls='-',ms=4.1,mfc=white)
    for u,v in zip(x[1:],g):
        c.annotate(f'{v:.1f}',(u,v),((-3 if u==2019 else 3 if u==2021 else 0),3.4),textcoords='offset points',va='bottom',ha='center',size=8.1)
    for ax in (b,c):ax.text(2015,ax.get_ylim()[1]*.31,'—',color=grey,ha='center',va='center',size=9.2)
    save(f,'capacity')

def plot_histogram():
    d=data('wind_bins')
    n=d.hours.sum();total=d.hours.iloc[4:9].sum()
    assert n==184080 and abs(total/n-.518264)<1e-6
    assert np.allclose(d.hours/n,d.p_all_hours,atol=1e-11)
    assert d.hours.iloc[20:].sum()==0
    f=fig(82);a=f.add_axes([.123,.39,.85,.56]);b=f.add_axes([.123,.16,.85,.17])
    for ax in (a,b):
        ax.set(xlim=(0,25.5),xticks=range(0,26,5))
    a.tick_params(axis='x',labelbottom=False)
    a.set(ylim=(0,18),yticks=range(0,19,3),ylabel='逐时样本占比 / %')
    grid(a)
    x=d.bin_lower_mps.to_numpy()[:25]
    a.bar(x,d.hours[:25]/n*100,width=1,align='edge',fc=sky,ec=blue,lw=.52)
    a.bar(x[4:9],d.hours[4:9]/n*100,width=1,align='edge',fc=teal,ec=white,lw=.62)
    call(a,'4 ≤ v / (m·s⁻¹) < 9\n占全部时次的 51.83%',(7.5,6.2),(11.5,10.7),teal)
    tag(a,.985,.965,'2005—2025 年，轮毂高 161.369 m',grey,ha='right')
    tag(a,.985,.293,'组距 1 m/s，左闭右开',grey,ha='right')
    b.set(xlabel='轮毂高度风速 / (m·s⁻¹)',ylim=(0,2.1),yticks=[.47,1.58],yticklabels=['补充','代表'])
    for y,vals,marks,c in [(1.58,[9.343881,11.4,19.20214],['9.344','11.4','19.202'],'o'),(.47,[10,15,24,25],['10','15','24','25'],'s')]:
        co=blue if y>1 else rust
        b.axhline(y,lw=.6,c=pale)
        b.plot(vals,[y]*len(vals),ls='none',marker=c,color=co,ms=4.7)
        for p,s in zip(vals,marks):
            ha='right'if s in ('9.344','24')else 'left'if s in ('11.4','25')else'center'
            b.annotate(s,(p,y),(0,3),textcoords='offset points',va='bottom',ha=ha,size=8.1,color=co)
    save(f,'histogram')

def plot_turbgrid():
    # The rotor diameter and sampling grid use the same scale on both axes.
    h=161.368806; R=178.3/2
    y=np.arange(-100,101,4)
    a,b=np.meshgrid(y,y+h)
    extra=h-100-np.arange(16)*4
    assert np.isclose(extra[-1],1.368806)
    f=fig(116);q=f.add_axes([.123,.116,.52,.871]);q.set_aspect('equal')
    q.set(xlim=(-113,113),ylim=(0,272),xticks=range(-100,101,50),yticks=range(0,251,50),xlabel='横向坐标 / m',ylabel='高程 / m')
    q.add_patch(Rectangle((-100,h-100),200,200,fc='#f5f8fa',ec=blue,lw=.68))
    q.scatter(a,b,s=1.1,lw=0,color='#7495ac')
    q.add_patch(Circle((0,h),R,ec=teal,fc='none',lw=1.0,ls=(0,(4,2))))
    for angle in np.deg2rad([90,210,330]):
        d=np.array([np.cos(angle),np.sin(angle)])
        v=np.array([-d[1],d[0]]);o=np.array([0,h])
        q.add_patch(Polygon([o+v*1.6,o+.22*R*d+v*2.2,o+R*d,o+.22*R*d-v*2.2,o-v*1.6],fc=white,ec=ink,lw=.65))
    q.add_patch(Circle((0,h),3.1,fc=white,ec=ink,lw=.83))
    q.plot(0*extra,extra,ls='none',marker='o',mfc=rust,mec='none',ms=2.65)
    def note(y,point,word,c):
        q.annotate(word,point,xytext=(130,y),ha='left',va='center',fontsize=8.85,color=c,
                   annotation_clip=False,arrowprops=dict(arrowstyle='-',color=c,shrinkA=4,shrinkB=.8,lw=.7,
                   connectionstyle='angle,angleA=180,angleB=45,rad=0'))
    note(253,(98,h+81),'风轮入流网格\n200 m × 200 m\n51 × 51 点，间距 4 m',blue)
    note(196,(R,h),'风轮扫掠圆\n直径 178.3 m',teal)
    note(h,(3,h),'轮毂中心\n高程 161.369 m',ink)
    note(79,(100,h-100),'网格下缘\n高程 61.369 m',blue)
    note(29,(1,extra[10]),'塔身中心线补充点\n共 16 点\n最低点 1.369 m',rust)
    save(f,'turbgrid')

def plot_interface():
    f=fig(90)
    a=f.add_axes([0,0,1,1]);a.set(xlim=(0,146),ylim=(0,90));a.set_axis_off()
    def label(x,y,t,c=ink,s=9.2,b=False):
        a.text(x,y,t,ha='center',va='center',color=c,size=s,weight='bold' if b else 'normal')
    def band(x,y,w,h,t,ts,c=ink,face=white):
        a.add_patch(Rectangle((x-w/2,y-h/2),w,h,fc=face,ec=c,lw=.78))
        label(x,y+h/2-4.0,t,c,9.4,True)
        for j,g in enumerate(ts):label(x,y+h/2-9.8-5.15*j,g,ink,8.85)
    def arrow(x,y,Y):
        a.add_patch(FancyArrowPatch((x,y),(x,Y),arrowstyle='-|>',shrinkA=0,shrinkB=.35,mutation_scale=9,lw=.86,color=ink))
    band(73,81.65,106,13,'三分量湍流风场',['统一时间原点、空间坐标和方向约定'],ink,'#f4f6f8')
    band(35.5,59.5,67,19,'风轮气动荷载',['提取轮毂合力与力矩','风轮与机舱惯性由结构模型计入'],blue)
    band(110.5,59.5,67,19,'塔身分布风阻',['由局部来流与塔身外径计算线荷载','沿 36 个塔段分别积分合力与一阶矩'],teal)
    band(35.5,34.5,67,19,'移至 160 m 机组参考点',['计入平移力系所产生的附加力矩','3 个力分量和 3 个力矩分量'],blue,sky)
    band(110.5,34.5,67,19,'分配到各段上下缘节点环',['逐段核对水平合力和对塔底的一阶矩','72 个节点环，每环 2 个力分量'],teal,sea)
    band(73,12.5,106,13,'整机有限元模型，150 路同步输入',['单向传递，结构运动不反馈至气动计算'],ink,'#f4f6f8')
    for x in [35.5,110.5]:
        for y,Y in [(75.15,69),(50,44),(25,19)]:arrow(x,y,Y)
    save(f,'interface')

def plot_spectrum():
    a=data('records_individual');b=data('records_rotation')
    q=a[a['mode']==1];assert len(q)==63
    f=fig(83);l=f.add_axes([.12,.159,.378,.645]);r=f.add_axes([.577,.159,.397,.645])
    names=[]
    for j,row in b.iterrows():
        group=row.scenario
        names.append(group[1]+'度'+dict(F='多遇',D='设防',R='罕遇')[group[2]])
        sec=q[q.scenario==group]
        p=(sec.RotD50/sec.target).to_numpy()
        assert len(p)==7
        l.hlines(j,p.min(),p.max(),color='#8fabbc',lw=.75)
        l.scatter(p,[j]*7,color=white,ec=blue,lw=.83,s=13,marker='o',label='单条记录'if j==0 else None,zorder=3)
        l.scatter([p.mean()],[j],color=rust,s=17,marker='D',label='七条均值'if j==0 else None,zorder=4)
        for k,(name,v,mk) in enumerate(zip(('RotD50','X 向','Z 向'),(row.rotd50_max_pct,row.original_x_pct,row.original_z_pct),('o','^','s'))):
            r.scatter([v],[j+(k-1)*.14],color=palette[k],s=16,lw=.25,ec=white,marker=mk,label=name if j==0 else None,zorder=4)
    for ax,xval in [(l,1),(r,20)]:
        for v in [2.5,5.5]:ax.axhline(v,lw=.66,color='#acbbc5')
        ax.set_ylim(8.6,-.6)
        grid(ax,'x')
        ax.axvline(xval,lw=.9,c=grey,ls=(0,(3,2)),label='目标值'if ax is l else'20%')
        ax.set_yticks(range(9),labels=names if ax is l else ['']*9);ax.tick_params(axis='y',length=0)
    l.set(xlim=(-.14,4.5),xticks=range(5),xlabel='首阶周期处 RotD50 与目标值之比')
    r.set(xlim=(0,43),xticks=range(0,41,10),xlabel='均谱的最大绝对相对偏差 / %')
    for ax,t in [(l,'(a)  首阶周期 6.704 s'),(r,'(b)  十个检查周期')]:
        sub(ax,t)
        ax.legend(loc='lower center',bbox_to_anchor=(.5,1.125),ncol=4,handletextpad=.28,handlelength=1.12,columnspacing=.64,borderaxespad=0,fontsize=8.1)
    save(f,'spectrum')
if __name__=='__main__':run(INPUTS,globals())
