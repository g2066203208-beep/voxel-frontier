"""Plot numerical results only. Viewer plates remain unchanged."""
import os,sys,csv,hashlib,json
from pathlib import Path as P
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator
out=P(__file__).resolve().parent/'fig';out.mkdir(exist_ok=True)
root=out.parents[1]
source=root/'sections/A_frames.csv'
def table(path):
    with path.open(encoding='utf8') as f:return list(csv.DictReader(f))
data=table(source)
c=[r for r in data if r['case']=='C09' and 108<=float(r['t_s'])<=149]
assert len(c)==42
x=np.array([float(r['t_s'])for r in c])
def col(k):return np.array([float(r[k])for r in c])
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.linewidth':.65,'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,'svg.hashsalt':'R4-CT'})
fig,axs=plt.subplots(3,1,figsize=(5.7,4.15),sharex=True)
fig.subplots_adjust(left=.152,right=.975,bottom=.115,top=.90,hspace=.155)
props=[('sCT_M_MNm',r'$M_{\mathrm{CT}}$ / (MN$\cdot$m)','#245984',131),('sCT_Q_MN',r'$Q_{\mathrm{CT}}$ / MN','#207965',None),('plate_MPa',r'$\sigma_{\mathrm{v,max}}$ / MPa','#a44822',126)]
for ax,(q,label,color,peak) in zip(axs,props):
    y=col(q)
    if peak is not None:assert x[np.argmax(y)]==peak
    for t in (126,131):
        ax.axvline(t,color='#555',lw=.6,dashes=(4,3))
        idx=int(t-x[0])
        ax.scatter(t,y[idx],s=19,edgecolor=color,facecolor=color if t==peak else 'white',lw=.98,zorder=4)
    ax.plot(x,y,'-',lw=1.18,color=color,marker='o',ms=1.8)
    ax.set_ylabel(label,labelpad=4)
    ax.set_xlim(108,149);ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.set_ylim(y.min()-.065*np.ptp(y),y.max()+.15*np.ptp(y));ax.grid(axis='y',color='#dddddd',lw=.4)
    ax.tick_params(labelsize=8,length=2.5)
    ax.set_axisbelow(True)
for t,align in [(126,'right'),(131,'left')]:
    axs[0].text(t,1.08,str(t)+' s',ha=align,transform=axs[0].get_xaxis_transform(),fontsize=8)
axs[-1].set_xticks(np.arange(110,150,5));axs[-1].set_xlabel(r'$t$ / s',labelpad=2)
for fmt in ['png','svg']:fig.savefig(out/('joint_time.'+fmt),dpi=450,metadata=({'Date':None} if fmt=='svg' else {}))
plt.close(fig)
(out/'source.json').write_text(json.dumps(dict(source='sections/A_frames.csv',sha256=hashlib.sha256(source.read_bytes()).hexdigest(),case='C09',mm=100,seconds=[108,149],rows=len(c)),indent=2))
