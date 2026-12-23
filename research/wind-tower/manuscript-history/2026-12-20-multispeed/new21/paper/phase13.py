"""Peak decomposition for IR120 from signed, aligned samples. Input records are immutable."""
from pathlib import Path as P
import numpy as np,sys,csv,json,hashlib
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
here=P(__file__).resolve().parent;new=here.parent
root=P(sys.argv[1]);out=here/'fig'
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8')))
def write(p,x):
    with p.open('w',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,x[0].keys());w.writeheader();w.writerows(x)
hashes={}
def path(x,name):
    p=x/name
    hashes[x.name+'_'+name if x.name!='post'else x.parent.name+'/'+name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def g(series,case):
    p=path(root/series/'post',case+'_reference.npz')
    with np.load(p)as z:return z['rel'].copy()
def wind(s):
    b=root/s/'model.json'
    k=json.loads(b.read_bytes())['ratio']
    c=g(s,'C11');f=g(s,'F11')
    return (f-k*c)/(1-k)
w=wind('R120')[6000:]
e=g('A120','E07')
c=g('R120','C11')[6000:]
assert c.shape==e.shape==w.shape==(49800,4)
acc=np.loadtxt(path(new/'seismic','I7R_EQ07.csv'),delimiter=',',skiprows=1)
c[:,2:]+=acc[:,1:];e[:,2:]+=acc[:,1:]
s=rows(path(new/'rated/results','sections.csv'))
results=[]
def report(tag,W,E,C,time):
    norm=lambda v:np.linalg.norm(v,axis=1)
    X=norm(W);Y=norm(E);Z=norm(C);t=int(Z.argmax())
    P0=X.max()+Y.max();Q=(X+Y).max();R=norm(W+E).max()
    residual=norm(W+E-C).max()
    assert P0>=Q-1e-10 and Q>=R-1e-10 and abs(Z.max()-R)<2e-5 and residual<2e-5
    results.append(dict(metric=tag,P=P0,Q=Q,R=R,observed=Z.max(),delay_pct=100*(P0-Q)/Z.max(),direction_pct=100*(Q-R)/Z.max(),error_max=residual,phase_w=time[X.argmax()],phase_e=time[Y.argmax()],phase_c=time[t],cos_W_E=np.dot(W[t],E[t])/(X[t]*Y[t]),W_at_c=X[t],E_at_c=Y[t]))
report('U_m',w[:,:2],e[:,:2],c[:,:2],acc[:,0])
report('Aa_m_s2',w[:,2:],e[:,2:],c[:,2:],acc[:,0])
for key in ['M','F']:
    unit='MNm' if key=='M'else 'MN'
    def vec(case):
        rec=[x for x in s if x['case']==case and x['mm']=='120']
        assert len(rec)==250
        return np.array([[float(x['CT_'+key+k+'_'+unit])for k in 'xz']for x in rec])
    W,E,C=map(vec,['W11','E07','C11'])
    # E07 frame 0 is gravity equilibrium (zero incremental stresses and zero support motion).
    origin=E[0]
    report('d'+key+'_'+unit,W-origin,E-origin,C-origin,np.r_[np.arange(249),248.995])
write(out/'phase13.csv',results)
for r in results:print(r['metric'],*[round(float(r[k]),6) for k in ('P','Q','R','delay_pct','direction_pct','phase_c','cos_W_E','error_max')])
# Fig. 4-14: no decimation of time series, peaks evaluated before presentation.
t=np.arange(55800)*.005
X=wind('R');Y=g('B','W24')
table=[]
plt.rcParams.update({'font.family':'DejaVu Serif','mathtext.fontset':'stix','font.size':9,'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.65,'path.simplify':False})
fig,axs=plt.subplots(2,2,figsize=(5.72,3.79),sharex=True,sharey='row')
for j,(name,data) in enumerate([('11.4',X),('24',Y)]):
    z=dict(speed=name)
    for i,(tag,u) in enumerate([('U',np.linalg.norm(data[:,:2],axis=1)),('Aa',np.linalg.norm(data[:,2:],axis=1))]):
        ax=axs[i,j];ax.plot(t,u,color=['#245777','#a04527'][j],linewidth=.5)
        ax.set_xlim(-1,280);ax.set_xticks([0,70,140,210,280]);ax.tick_params(length=2.5,direction='in',labelsize=8)
        ax.set_ylim((0,2.52) if not i else (0,1.55))
        ax.grid(axis='y',color='#d6dce0',lw=.45)
        if not j:ax.set_ylabel([r'$U_\mathrm{h}$ / m',r'$a_\mathrm{abs,h}$ / $(\mathrm{m}\,\mathrm{s}^{-2})$'][i])
        if not i:ax.set_title(r'$\overline{V}='+name+r'\ \mathrm{m/s}$',fontsize=10,pad=4)
        if i:ax.set_xlabel(r'$t$ / s',labelpad=2)
        peak=int(u.argmax());z[tag]=float(u[peak]);z[tag+'_t']=t[peak]
        ax.scatter(t[peak],u[peak],s=18,marker='o',facecolor='white',edgecolor='black',lw=.8,zorder=4)
    table.append(z)
fig.subplots_adjust(left=.113,right=.981,bottom=.126,top=.914,wspace=.134,hspace=.146)
fig.savefig(out/'windhist13.png',dpi=450);plt.close(fig)
write(out/'windhist13.csv',table)
(out/'phase13_sources.json').write_text(json.dumps(hashes,indent=2))
print(table)
