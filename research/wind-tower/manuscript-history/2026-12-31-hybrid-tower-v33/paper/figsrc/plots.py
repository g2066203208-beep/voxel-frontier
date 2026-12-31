"""Draw the analytical figures directly from the numerical exports."""
from plot_style import *
def plot_route():
    f=fig(114);a=f.add_axes([0,0,1,1]);a.set_axis_off();a.set(xlim=(0,146),ylim=(0,114))
    def text(x,y,s,c=ink,size=9.2,b=False,**kw):
        return a.text(x,y,s,ha='center',va='center',color=c,size=size,weight='bold'if b else'normal',**kw)
    def path(p,c=grey,lw=.73,**kw): a.plot(*zip(*p),color=c,lw=lw,**kw)
    def at(x,y,X,Y,c=grey):
        a.add_patch(FancyArrowPatch((x,y),(X,Y),shrinkA=.35,shrinkB=.3,arrowstyle='-|>',mutation_scale=9,color=c,lw=.88))
    def band(x,top,w,h,n,title,desc,c,face):
        a.add_patch(Rectangle((x,top-h),w,h,fc=white,ec=c,lw=.8))
        a.add_patch(Rectangle((x+.15,top-7),w-.3,6.86,fc=face,ec='none'))
        text(x+w/2,top-3.42,n+'　'+title,c,9.7,True)
        for j,t in enumerate(desc):text(x+w/2,top-10.6-j*5.4,t,ink,9.0)
    # The height coordinate is to scale. Radii, connection and rotor are schematic.
    cx=11.5;base=13;scale=80/158
    g=pd.read_csv(INP/'tower_sections.csv')
    for i,t in g.groupby('i'):
        if i==32:continue
        p=t.iloc[[0,-1]]
        y=base+p.height_m.to_numpy()*scale
        r=p.outer_m.to_numpy()*1.7
        v=np.array([[cx-r[0],y[0]],[cx+r[0],y[0]],[cx+r[1],y[1]],[cx-r[1],y[1]]])
        a.add_patch(Polygon(v,facecolor=sky if i<=31 else sea,edgecolor=blue if i<=31 else teal,lw=.47))
    a.add_patch(Rectangle((2.6,base-1.6),17.8,1.6,fc=ink,ec='none'))
    for x in np.arange(3.9,20.4,2):path([(x,base-1.6),(x-1.5,base-3.2)],lw=.46)
    yf=base+112*scale
    a.add_patch(Rectangle((cx-5.35,yf-1.),10.7,2,fc=rust,ec='none'))
    a.add_patch(Polygon([(6.8,93),(16,93),(16.8,97),(8,97),(6.8,96)],fc=ink,ec=ink,lw=.5))
    pt=np.array([6,95.4])
    for x,y in [(-1.2,14),(1.2,-14)]:
        a.add_patch(Polygon([pt+(-.4,0),pt+(.4,0),pt+(.55+x*.26,y*.26),pt+(x,y),pt+(-.5+x*.26,y*.26)],fc=grey,ec=ink,lw=.48))
    a.add_patch(Circle(pt,1.38,fc=white,ec=ink,lw=.85))
    for yy,x,t,d in [(93,14.7,'158 m','顶环'),(yf,16.8,'112 m','过渡法兰'),(13,20.4,'0 m','固定端')]:
        c=rust if yy==yf else ink
        path([(x,yy),(25,yy)],c,.7)
        text(29.5,yy+2.22,t,c,8.8,True);text(29.5,yy-2.6,d,c,8.6)
    text(28.5,81,'钢塔段',teal,8.8)
    text(28.5,41,'混凝土段',blue,8.8)
    text(23.5,104,'10 MW',ink,9.4,True)
    text(20,4.3,'几何示意　横向放大',grey,8.3)
    path([(40,3),(40,111)],pale,.9)
    x0=44;w=100;mid=x0+w/2
    band(x0,112,w,19,'第二章','整机模型与数值校核',['塔筒和柔性叶片离散　　预应力与重力平衡','比较整体柔度、首弯频率和模态截断误差'],blue,sky)
    band(x0,88,w,19,'第三章','风与地震输入',['机组运行与停驻条件　　双水平地震记录','核对力系、谱偏差、方向和时间基准'],blue,sky)
    band(x0,64,w,19,'第四章','固定原构造，改变荷载',['单风、单震、风震组合　　沿高分解与同刻内力','给定峰值低估限度，求多个部位共用的最少时段'],teal,sea)
    band(x0,40,w,19,'第五章','固定输入，改变连接与截面',['对应位置的厚向内力　　周向分量和改型动力校准','分离加厚与内力重分配的作用，跨工况复核误差'],rust,sand)
    for y in [93,69,45,21]:at(mid,y,mid,y-5)
    a.add_patch(Rectangle((x0,2),w,14,fc='#F4F6F7',ec=ink,lw=.75))
    text(mid,12,'第六章　主要结论、创新与适用范围',ink,9.7,True)
    text(mid,6,'给出可复算的误差、适用条件和未覆盖的破坏形式',ink,8.95)
    save(f,'route')

def plot_decay():
    from decay import get,model
    t,y,w,sp,ip,z,i=get();row=data('decay_fit').iloc[0];params=row.iloc[2:7].to_numpy()
    fit=model(params,t)
    assert len(i)==36 and abs(np.mean((y-fit)**2)**.5*1000-.238916)<1e-5
    f=fig(85); ax=f.add_axes([.126,.595,.842,.302]);b=f.add_axes([.126,.159,.374,.26]);c=f.add_axes([.62,.159,.347,.26])
    line(ax,t,y,lw=.95)
    r=np.hypot(*params[1:3])*np.exp(-params[3]*t)
    for sgn in (1,-1):line(ax,t,params[0]+sgn*r,1,lw=.87)
    ax.set(xlim=(0,300),xticks=np.arange(0,301,50),ylabel='位移 / m',ylim=(-.449,.259),yticks=[-.4,-.2,0,.2],xlabel='时间 / s')
    sub(ax,'(a)  数值自由衰减与指数包络（前 300 s）')
    grid(ax)
    tag(ax,.965,.91,'平衡位置  −0.10775 m',ha='right',c=blue)
    line(b,t,(y-fit)*1000,0,lw=.7)
    b.set(xlim=(0,40),xticks=[0,10,20,30,40],xlabel='时间 / s',ylabel='残差 / mm',ylim=(-5,5),yticks=[-4,-2,0,2,4])
    sub(b,'(b)  前 40 s 位移拟合残差')
    grid(b)
    line(c,w,sp/sp[ip],0,lw=1.26,marker='o',markersize=2.8)
    c.plot(w[ip],1,'o',color=rust,ms=4.5)
    c.set(xlim=(.11,.155),xticks=[.11,.12,.13,.14,.15],xlabel='频率 / Hz',ylim=(-.04,1.15),yticks=[0,.5,1],ylabel='归一化幅值')
    grid(c);sub(c,'(c)  首阶附近幅值谱')
    call(c,'0.13166',(w[ip],1),(.138,.82),rust)
    save(f,'decay')

def plot_rotation():
    x=data('records_curves')
    f,axes=layout(2,2,93,left=.108,right=.978,top=.848,bottom=.133,wspace=.206,hspace=.60,sharex=True,sharey=False)
    for j,(ax,title,kind) in enumerate(zip(axes.flat,['(a)  多遇，10 点','(b)  设防，10 点','(c)  罕遇，10 点','(d)  罕遇，6 s 以内 8 点'],'FDRR')):
        hs=[]
        for ii in range(3):
            g=x.query("scenario==@s",local_dict={'s':f'I{6+ii}{kind}'})
            col='worst_short_pct'if j==3 else'worst_pct'
            h=line(ax,g.angle_deg,g[col],ii,lw=1.5 if ii==0 else 1.28)
            hs.append(h)
        ax.set(xticks=np.arange(0,91,15),xlim=(0,90))
        if j<2:ax.set(ylim=(10,33),yticks=[10,15,20,25,30])
        else:ax.set(ylim=(17,45),yticks=[20,25,30,35,40,45])
        if not j%2:ax.set_ylabel('最大偏差 / %')
        if j>1:ax.set_xlabel('共同转角 / (°)')
        grid(ax)
        ref=ax.axhline(20,lw=.9,color=ink,ls=(0,(5,1,1,1)),zorder=1)
        sub(ax,title,pad=4)
        if not j:tag(ax,.5,.95,'七度与八度重合',ha='center',size=8.1,c=grey,box=True)
    legend(f,hs+[ref],['六度','七度','八度','20% 筛选线'],4,y=.997)
    save(f,'rotation')

def plot_height():
    f,axes=layout(1,3,87,left=.105,right=.977,bottom=.146,top=.885,wspace=.12,sharey=True)
    x=data('profiles')
    for j,(ax,key,label,mx,xt) in enumerate(zip(axes,['U','A','M'],['位移 / m','绝对加速度 / (m/s²)','弯矩增量 / (MN·m)'],[3.65,3.33,505],[[0,1,2,3],[0,1,2,3],[0,200,400]])):
        g=x.loc[x.measure==key]
        hs=[]
        for l,clr,ls,wd in [('W',grey,(0,(1,1)),1.0),('E05',blue,(0,(4,2)),.95),('E07',rust,(0,(4,2)),.95),('WE05',blue,'-',1.34),('WE07',rust,'-',1.34)]:
            hs.append(line(ax,g[l],g.height_m,color=clr,ls=ls,lw=wd))
        ax.set(xlim=(0,mx),ylim=(0,162),xticks=xt,yticks=[0,20,40,60,80,100,120,140,158],xlabel=label)
        ax.axhline(112,lw=.7,color=ink,ls=(0,(6,2,1,2)),zorder=0)
        grid(ax)
        if not j:
            ax.set_ylabel('高程 / m')
            ax.text(2.22,110,'112 m',color=ink,va='top',size=8.05)
        if j==1:
            for l,clr,target in [('WE05',blue,(.62,133)),('WE07',rust,(2.81,71))]:
                z=g.loc[g[l].idxmax()]
                ax.plot(z[l],z.height_m,'o',color=clr,mec=white,mew=.6,ms=5.2)
                call(ax,'%.2f'%z.height_m,(z[l],z.height_m),target,clr,ha='center')
    legend(f,hs,['W','E05','E07','WE05','WE07'],5)
    save(f,'height')

def motion(k):
    p=np.load(INP/'height_sums.npz',allow_pickle=False)[k]
    t=p[:,0];z=p[:,1:].reshape(-1,14,2)
    U=np.linalg.norm(z[:,0],axis=1);M=np.linalg.norm(z[:,1],axis=1)
    y=np.einsum('tki,ti->tk',z[:,2:10],z[:,0])/np.maximum(U[:,None],1e-14)*1000
    np.testing.assert_allclose(y.sum(axis=1),U*1000,atol=2e-8)
    return t,U,M,y

def plot_motion():
    f,axs=layout(2,2,98,left=.112,right=.98,top=.826,bottom=.142,wspace=.268,hspace=.65,gridspec_kw={'height_ratios':[.95,1.05]})
    for k,c in enumerate(['WE_D05','R01']):
        t,u,m,y=motion(c);ix=np.array([m.argmax(),u.argmax()])
        a,b=axs[:,k]
        hs=[]
        for j,q in enumerate((m,u)):
            hi=ix[j]
            hs.append(line(a,t,q/q[hi],j,lw=1.08,ls='-'if not j else (0,(4,1.2))))
            a.plot(t[hi],1,marker=('o','s')[j],ms=4.8,color=palette[j],mec=white,mew=.5)
            a.axvline(t[hi],color=palette[j],lw=.63,ls=':',zorder=1)
        a.set(xlim=((30,120) if not k else (17,30)),xticks=([30,60,90,120]if not k else [18,21,24,27,30]),
              ylim=(0,1.095),yticks=[0,.5,1],xlabel='时间 / s')
        if not k:a.set_ylabel('各自峰值归一化')
        sub(a,['(a)  运行风与 D05','(b)  单震 R01，峰值附近'][k])
        grid(a)
        z=np.c_[y[ix,0],y[ix,1:5].sum(axis=1),u[ix]*1e3]
        arr=[]
        for jj,(clr,face,hatch) in enumerate([(teal,sea,''),(plum,'#F1E9F0','///'),(ink,pale,'')]):
            xx=np.array([0,1])+(jj-1)*.237
            arr.append(b.bar(xx,z[:,jj],width=.211,color=face,edgecolor=clr,lw=.8,hatch=hatch,zorder=2))
            for r in range(2):
                v=z[r,jj];b.annotate(('%.0f'if not k else'%.1f')%v,(xx[r],v),xytext=(0,2 if v>0 else -1.5),textcoords='offset points',va='bottom'if v>0 else'top',ha='center',color=clr,size=7.7)
        b.set(ylim=((0,2560) if not k else (-50,70)),xlim=(-.49,1.49),
              xticks=[0,1],xticklabels=[f'弯矩峰 {t[ix[0]]:.2f} s',f'位移峰 {t[ix[1]]:.2f} s'])
        if not k:b.set_ylabel('位移投影 / mm');b.set_yticks([0,1000,2000])
        else:b.set_yticks([-40,-20,0,20,40,60])
        grid(b);b.axhline(0,color=ink,lw=.6)
    legend(f,hs,['法兰弯矩增量','塔顶环位移'],2,y=.998)
    legend(f,arr,['109.2 m 以下','109.2 m 以上','塔顶合位移（含余项）'],3,y=.077,columnspacing=1)
    save(f,'motion')

FIRST=['route','decay','rotation','height','motion']
if __name__=='__main__':run(FIRST,globals())

if __name__=='__main__':
    import selection
    run(selection.SELECTION,vars(selection))

if __name__=='__main__':
    import plate_figures
    run(plate_figures.PLATE,vars(plate_figures))

if __name__=='__main__':
    import calib_figures
    run(calib_figures.CALIB,vars(calib_figures))

if __name__=='__main__':
    import input_figures
    run(input_figures.INPUTS,vars(input_figures))

if __name__=='__main__':
    import wind_figures
    run(wind_figures.WIND,vars(wind_figures))
