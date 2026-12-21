"""Each wind paired to its own synchronized combination, for the original construction."""
from pathlib import Path as P
import hashlib,csv,json
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
here=P(__file__).resolve().parent
root=here.parent
out=here/'fig'
S={};H={};paths={}
def read(file):
    p=root/file;paths[file]=hashlib.sha256(p.read_bytes()).hexdigest()
    return list(csv.DictReader(p.open(encoding='utf8')))
for g in 'AB':
    for r in read('results'+g+'/peaks.csv'):
        if r['mm']=='100':H[r['case']]=r
    for r in read('sections/'+g+'_transfer.csv'):
        if r['thickness_mm']=='100':S[r['case']]=r
codes=['09','15','19','24']
speeds=[9.344,15,19.202,24]
metrics=[(H,'U_m',r'$U_{\mathrm{h}}$ / m'),(H,'Aa_m_s2',r'$a_{\mathrm{abs,h}}$ / $(\mathrm{m}\,\mathrm{s}^{-2})$'),(S,'CT_M_max_MNm',r'$M_{\mathrm{CT}}$ / (MN$\cdot$m)'),(H,'plate_MPa',r'$\sigma_{\mathrm{v,max}}$ / MPa')]
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.linewidth':.65,'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,'svg.hashsalt':'R4-4wind'})
fig,axs=plt.subplots(2,2,figsize=(5.73,4.05))
fig.subplots_adjust(left=.126,right=.974,bottom=.15,top=.913,hspace=.3,wspace=.352)
rec=[]
for a,(obj,name,unit) in zip(axs.flat,metrics):
    w,c=[np.array([float(obj[case+code][name])for code in codes])for case in 'WC']
    for j in range(len(w)):
        rec.append(dict(speed_mps=speeds[j],quantity=name,W=w[j],C=c[j],change_percent=100*(c[j]/w[j]-1)))
    delta=np.ptp(np.r_[w,c]);lo=min(min(w),min(c))-.14*delta;hi=max(max(w),max(c))+.16*delta
    a.set_ylim(lo,hi);a.set_xlim(7.8,25.55)
    a.set_xticks(speeds,['9.344','15','19.202','24'])
    a.yaxis.set_major_locator(MaxNLocator(nbins=4))
    a.tick_params(axis='both',labelsize=8,direction='in',length=2.8,width=.7)
    a.set_ylabel(unit,labelpad=2.0)
    a.grid(axis='y',color='#dadada',lw=.45)
    a.vlines(speeds,w,c,lw=1.05,color='#79838f')
    p=a.scatter(speeds,w,s=32,marker='o',facecolor='white',edgecolor='#144f77',lw=1.25,label=r'$W$',zorder=5)
    q=a.scatter(speeds,c,s=14,marker='D',facecolor='#a94426',edgecolor='none',label=r'$W+E$',zorder=6)
for a in axs[-1]:a.set_xlabel(r'$\overline{V}$ / $(\mathrm{m}\,\mathrm{s}^{-1})$',labelpad=2)
fig.legend([p,q],['$W$','$W+E$'],loc='upper center',frameon=False,ncol=2,handletextpad=.15,borderpad=0,columnspacing=1.5)
for fmt in ['png','svg']:fig.savefig(out/('four_winds.'+fmt),dpi=450,metadata={'Date':None}if fmt=='svg'else{})
plt.close(fig)
with (out/'four_winds.csv').open('w',encoding='utf8',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=list(rec[0]));writer.writeheader();writer.writerows(rec)
(out/'four_winds.json').write_text(json.dumps(paths,indent=2),encoding='utf8')
