"""Create the manuscript plot only from the checked static wind loads."""
from pathlib import Path
import csv,math
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
p=Path(__file__).resolve().parent
def load(s):
    with (p/s).open(encoding='utf-8-sig') as f:return [q for q in csv.DictReader(f) if q['Cd']=='0.5']
a=load('azimuth.csv');b=load('actions.csv')
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9.2,'axes.linewidth':.65,
 'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,
 'legend.frameon':False,'legend.fontsize':8.4,'axes.labelpad':3,'svg.hashsalt':'turbine15','svg.fonttype':'path'})
colors=['#147566','#BA511D','#20557F']
fig,(ax,bx)=plt.subplots(1,2,figsize=(7.1,2.8),gridspec_kw={'width_ratios':[1.16,1]})
fig.subplots_adjust(left=.098,right=.98,bottom=.207,top=.84,wspace=.38)
for u in (ax,bx):
    u.set_axisbelow(True);u.grid(axis='y',lw=.45,color='#C8D2D8')
    u.tick_params(length=3,labelsize=8,pad=3)
    u.set_xlabel(r'$\gamma\ /\ (^\circ)$')
for v,c,sym in zip(('25','56','70'),colors,('s','^','o')):
    q=[t for t in a if t['speed_mps']==v]
    x=[float(z['yaw_deg']) for z in q]
    y=[float(z['maximum_MNm']) for z in q]
    lower=[float(z['minimum_MNm']) for z in q]
    ax.fill_between(x,lower,y,alpha=.14,color=c,lw=0)
    ax.plot(x,y,lw=1.1,c=c,ms=3.8,marker=sym,label=v+' m/s')
    ax.plot(x,lower,lw=.65,c=c,ls=':')
ax.legend(loc='upper left',borderaxespad=.12,handlelength=1.8,labelspacing=.3)
ax.set_ylim(0,156);ax.set_xlim(-32,32);ax.set_yticks(range(0,151,30))
ax.set_xticks([-30,-15,0,15,30]);ax.set_ylabel(r'$M_{\mathrm{H}}\ /\ (\mathrm{MN}\cdot\mathrm{m})$')
ax.set_title(r'(a)  $\theta=0^{\circ},\,30^{\circ},\,60^{\circ},\,90^{\circ}$',fontsize=9,pad=6)
q=[t for t in b if t['U_mps']=='70'and t['azimuth_deg']=='30']
x=[float(t['yaw_deg']) for t in q]
bx.axhline(0,c='#37475B',linewidth=.6)
for k,sym,cc,ls,label in [('Mx_MNm','s',colors[1],'--',r'$M_X$'),('Mz_MNm','o',colors[2],'-',r'$M_Z$')]:
    bx.plot(x,[float(t[k]) for t in q],lw=1.15,marker=sym,c=cc,ms=4,ls=ls,label=label)
bx.set_xticks(x);bx.set_xticklabels(['−15','−7.5','0','7.5','15'])
bx.set_ylim(-100,150);bx.set_yticks([-100,-50,0,50,100,150]);bx.set_ylabel(r'$M\ /\ (\mathrm{MN}\cdot\mathrm{m})$')
bx.set_title(r'(b)  $U=70\ \mathrm{m/s},\ \theta=30^{\circ}$',fontsize=9,pad=6)
bx.legend(loc='upper left',handlelength=2,ncol=1,borderaxespad=.06,labelspacing=.35)
fig.savefig(p/'parked.png',dpi=440,facecolor='white')
fig.savefig(p/'parked.svg',metadata={'Date':None})
