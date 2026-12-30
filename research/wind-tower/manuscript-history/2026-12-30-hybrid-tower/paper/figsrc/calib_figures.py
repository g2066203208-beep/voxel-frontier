"""Response coordinates and signed error accounting for Chapter 5.
Each curve or bar is drawn from the published numeric inputs or results.
"""
from plot_style import *
from scipy.spatial import ConvexHull

sys.path.insert(0,str(SCI/'src'))
from calibration import clouds

LOADS=['S01_YP8','S02_YM8','EQ05']
LABELS=['第 1 号风 +8°','第 2 号风 −8°','单震 EQ05']

def plot_pilots():
    f=fig(99)
    a=f.add_axes([.104,.597,.865,.278])
    b=f.add_axes([.125,.126,.824,.244])
    locked=result('calibration_locked')
    hs=[]
    for group,basis,C,Vt in clouds(None):
        if group!='six':continue
        r=locked.query('group==@group and basis==@basis').iloc[0]
        i=int(basis=='POD')
        q=np.vstack((C,Vt))
        L=np.abs(np.linalg.solve(C[[r.initial_a,r.initial_b]].T,q.T)).sum(0)
        ts=np.arange(len(q))/20
        hs.append(line(a,ts,L,i,lw=.84,ls='-',zorder=3-i))
        idx=L.argmax()
        a.plot(ts[idx],L[idx],['o','s'][i],c=palette[i],ms=4.5,zorder=4)
        call(a,f'{L[idx]:.3f}（{ts[idx]:.2f} s）',(ts[idx],L[idx]),[(66.2,6.75),(118,6.75)][i],c=palette[i],ha='center')
    a.axvspan(0,30,fc=sea,zorder=0)
    a.axvline(30,c=grey,ls=':',lw=.85)
    a.text(15,5.3,'校准风段',c=teal,ha='center',fontsize=8.6)
    a.set(xticks=np.arange(0,136,15),xlim=(0,135),ylim=(-.12,7.7),yticks=[0,2,4,6],ylabel='放大系数',xlabel='风启动后时间 / s')
    grid(a);legend(f,hs,['静力周向坐标','动力正交分解坐标'],2,y=1,x=.69)
    f.text(.104,.966,'(a)  六层法兰',va='center',fontsize=9.4)
    d=result('pilot_three_scores').query("zone=='inner'")
    bars=[]
    for i,m in enumerate(('pair_static','pair_minimax_static')):
        y=d.query("method==@m").set_index('evaluate').loc[LOADS,'point_MAE'].to_numpy()
        x=np.arange(3)+(2*i-1)*.175
        bars.append(b.bar(x,y,.28,color=[blue,rust][i]))
        for u,v in zip(x,y):
            b.text(u,v+.012,f'{v:.4f}',ha='center',va='bottom',c=[blue,rust][i],fontsize=8.45)
    b.set(xticks=np.arange(3),xticklabels=LABELS,yticks=[0,.1,.2,.3],ylim=(0,.379),xlim=(-.55,2.55),ylabel='平均绝对误差 / MPa')
    grid(b)
    legend(f,bars,['最大面积','最小放大'],2,y=.465,x=.734)
    f.text(.104,.431,'(b)  三层法兰内区',va='center',fontsize=9.4)
    save(f,'pilots')

def poly(points):
    p=np.vstack([points,-points])
    ids=ConvexHull(p).vertices
    return p[np.r_[ids,ids[0]]]

def plot_coverage():
    with np.load(INP/'three_coordinates.npz') as z:
        C,Vt=z['static_C'],z['static_V']
    r=result('calibration_counts').query("group=='three' and basis=='static' and factor==1").iloc[0]
    p=result('calibration_locked').query("group=='three' and basis=='static'").iloc[0]
    h=np.array([r.dual_1,r.dual_2]);x=Vt[r.extreme_index]/r.gauge
    ids=np.array(r.original_indices.split(),int)
    e=C[[r.edge_1,r.edge_2]]
    e*=np.sign(e@h)[:,None]
    assert np.allclose(np.abs(C@h).max(),1) and np.allclose(x@h,1)
    hulls=[poly(C[[p.initial_a,p.initial_b]]),poly(C[ids]),poly(Vt/r.gauge)]
    f=fig(86)
    a=f.add_axes([.092,.2,.35,.605]);b=f.add_axes([.590,.2,.392,.605])
    hs=[]
    for j,pts in enumerate(hulls):
        style=dict(ls=['--','-','-'][j],lw=[1.3,1.4,1][j],c=[blue,teal,rust][j])
        if j==2:
            a.fill(*pts.T,color=sand,alpha=.68,zorder=.5)
            b.fill(pts[:,1],pts@h,color=sand,alpha=.68,zorder=.5)
        hs.append(a.plot(*pts.T,**style)[0])
        b.plot(pts[:,1],pts@h,**style)
    grid(a,'both');grid(b,'both')
    a.set(xlim=(-2.7,2.7),ylim=(-7.25,7.25),xticks=[-2,-1,0,1,2],yticks=range(-6,7,3),xlabel=r'第一坐标 $q_1$',ylabel=r'第二坐标 $q_2$')
    a.plot(*x,'o',color=ink,ms=4.4)
    a.add_patch(Rectangle((-2.48,1.49),1.41,3.75,ec=ink,ls=':',fc='none',lw=.95))
    b.set(xlim=(1.45,5.25),ylim=(.90,1.012),xticks=[2,3,4,5],yticks=[.90,.925,.95,.975,1.0],xlabel=r'第二坐标 $q_2$',ylabel=r'支承方向投影 $\mathbf{q}\mathbf{u}$')
    for pt,j,tx in zip(e,[r.edge_1,r.edge_2],[4.12,1.88]):
        b.plot(pt[1],pt@h,'s',ms=4.7,c=teal)
        call(b,f'{j*.05:.2f} s',(pt[1],1),(tx,.944 if tx>3 else .962),c=teal,ha='center')
    b.plot(x[1],x@h,'o',ms=4.4,c=ink)
    call(b,'最不利点',(x[1],1),(3.39,.978),ha='center')
    sub(a,'(a)  全部待评方向');sub(b,'(b)  沿支承方向的局部投影')
    legend(f,hs,['最优两帧','重选三帧',r'待评坐标凸包 $V_0/L_{\ast}$'],3,y=1.01)
    save(f,'coverage')

def plot_residual():
    d=result('residual_terms').query("zone=='inner'")
    A,B=(d.query('method==@m').set_index('load').loc[LOADS] for m in ['best_pair','minimum'])
    K=['pilot_energy','interaction','total']
    E=(B[K]-A[K]).to_numpy()
    assert np.allclose(E[:,:2].sum(1),E[:,2]) and np.allclose(A.target_energy,B.target_energy)
    f=fig(81)
    a=f.add_axes([.123,.146,.84,.698])
    patches=[]
    for i,c in enumerate([teal,rust,ink]):
        x=np.arange(3)+(i-1)*.292
        bars=a.bar(x,E[:,i]*1000,width=.224,color=c,zorder=2)
        patches.append(bars)
        for u,y in zip(x,E[:,i]*1000):
            a.text(u,y+np.sign(y)*1.55,f'{y:+.2f}'.replace('-','−'),color=c,fontsize=8.15,ha='center',va='bottom' if y>=0 else 'top')
    a.axhline(0,c=ink,lw=.8)
    for x in [.5,1.5]:a.axvline(x,c=grey,ls=':',lw=.67)
    grid(a);a.set(xticks=np.arange(3),xticklabels=LABELS,xlim=(-.48,2.48),ylim=(-53,70),yticks=range(-40,61,20),
                ylabel=r'三帧减两帧 / ($10^{-3}$ MPa$^2$)')
    legend(f,patches,['传播残差平方项','交叉项','均方误差合计'],3,y=.99)
    save(f,'residual')
CALIB=['pilots','coverage','residual']
