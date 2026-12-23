"""Draw the checked 42 common-window paired comparisons. No interpolation of peaks."""
from pathlib import Path
import hashlib,json,csv,sys,os
import numpy as np
def plot(path,out):
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    out.mkdir(exist_ok=True,parents=True)
    with (path/'pairs.csv').open(encoding='utf-8-sig') as f:
        rows=[r for r in csv.DictReader(f) if r['window']=='common']
    pairs={(float(r['speed_mps']),r['turbulence'],r['eq']):r for r in rows}
    eq=['EQ%02d'%i for i in range(1,8)]
    assert len(rows)==len(pairs)==42 and all(int(r['samples'])==16000 for r in rows)
    mpl.rcParams.update({'font.size':8.6,'mathtext.fontset':'stix','axes.linewidth':.65,'axes.spines.top':False,
                         'axes.spines.right':False,'svg.fonttype':'path','svg.hashsalt':'BF8','font.family':'DejaVu Serif'})
    fig,ax=plt.subplots(3,2,figsize=(5.72,4.92),sharex=True,sharey='row')
    fig.subplots_adjust(top=.87,bottom=.083,left=.137,right=.987,hspace=.19,wspace=.095)
    points=[]
    for j,(key,title) in enumerate([('U_m',r'$\delta U$ / %'),('A_ms2',r'$\delta a$ / %'),('tendon_delta_MPa',r'$\delta(\Delta\sigma)$ / %')]):
        low,high=0,0
        for i,turb in enumerate(['NTM','1ETM']):
            a=ax[j,i]
            a.set_axisbelow(True)
            a.yaxis.grid(True,color='#e0e3e6',lw=.55)
            a.axhline(0,c='#373d45',lw=.85)
            if not i:a.set_ylabel(title,fontsize=9,labelpad=2)
            if not j:a.set_title(turb,pad=4,fontsize=9.2)
            a.tick_params(length=2.5,width=.55,pad=2,labelsize=8)
            a.set_xticks(np.arange(7),[k[2:] for k in eq])
            if j==2:a.set_xlabel('EQ',fontsize=8.5,labelpad=2)
            for s,offset,color,hatch in [(9.343881,-.19,'#235c84',None),(19.20214,.19,'#c67438','////')]:
                diff=[]
                for e in eq:
                    ref=float(pairs[11.4,turb,e][key]);v=float(pairs[s,turb,e][key])
                    val=100*(v/ref-1)
                    diff.append(val)
                    points.append(dict(metric=key,turbulence=turb,eq=e,speed_mps=s,rated=ref,absolute=v,diff_pct=val))
                low,high=min(low,min(diff)),max(high,max(diff))
                a.bar(np.arange(7)+offset,diff,.34,color=color,label=f'{s:.3f} m/s',hatch=hatch,edgecolor='white',lw=.23,zorder=3)
            a.set_xlim(-.54,6.54)
        span=max(high-low,.1)
        ax[j,0].set_ylim(low-.07*span,high+.07*span)
        ax[j,0].yaxis.set_major_locator(MaxNLocator(nbins=4,min_n_ticks=3,steps=[1,2,2.5,5,10]))
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.56,1.006),ncol=2,frameon=False,fontsize=9)
    fig.savefig(out/'paired.png',dpi=440,metadata={'Software':'BF8 42 paired responses'})
    fig.savefig(out/'paired.svg',metadata={'Date':None})
    plt.close(fig)
    assert len(points)==84
    with (out/'points.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(points[0]));w.writeheader();w.writerows(points)
    return points
if __name__=='__main__':plot(*map(Path,sys.argv[1:]))
