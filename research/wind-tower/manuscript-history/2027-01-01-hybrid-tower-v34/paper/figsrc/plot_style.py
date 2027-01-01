"""Style and figure export for a 146 mm text width. Set THESIS_FONT to a local SC font if needed."""
from pathlib import Path
import os,sys,hashlib,re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager as fm, ticker as mt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle,FancyArrowPatch,Circle,Polygon,Wedge
from matplotlib.collections import LineCollection,PolyCollection
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm, ListedColormap, BoundaryNorm
from matplotlib.transforms import blended_transform_factory
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'paper'
D=P/'data'
SCI=ROOT if (ROOT/'inputs').is_dir() else ROOT/'research'
RES=SCI/'results'; INP=SCI/'inputs'
T=ROOT/'checks'/'figs'; G=ROOT/'source'/'figures';V=ROOT/'source'/'vector'
for path in (T,G,V):path.mkdir(parents=True,exist_ok=True)
font_file=os.environ.get('THESIS_FONT')
if font_file:
    fm.fontManager.addfont(font_file)
    SC=fm.FontProperties(fname=font_file).get_name()
else:
    path=Path('/usr/share/fonts/opentype/noto')
    SC='Noto Sans CJK SC'
    if path.exists():
        from fontTools.ttLib import TTFont
        for wt in ('Regular','Bold'):
            file=T/f'SC_{wt}.otf'
            if not file.is_file():
                font=TTFont(path/f'NotoSansCJK-{wt}.ttc',fontNumber=2)
                font.save(file)
            fm.fontManager.addfont(str(file))
    fm.findfont(SC,fallback_to_default=False)
ink='#162A3B';blue='#195688';teal='#007D76';rust='#B94718';gold='#D39033';plum='#77507B'
sky='#D7EAF7';sea='#DBF0EC';sand='#F9E3D5';grey='#546477';pale='#E2E8ED';white='#FFFFFF'
palette=[blue,rust,teal,plum,gold,grey]
styles=['-',(0,(5,2)),(0,(2,1.5)),(0,(5,1.5,1,1.5)),(0,(1,1.5))]
matplotlib.rcParams.update({
 'svg.fonttype':'path','svg.hashsalt':'joint-v32','font.family':[SC,'DejaVu Sans'],'font.size':9.2,
 'axes.linewidth':.65,'text.color':ink,'axes.edgecolor':ink,'axes.labelcolor':ink,'axes.labelsize':9.2,
 'axes.titlesize':9.5,'axes.titleweight':'medium','axes.titlepad':6.5,'axes.spines.top':False,'axes.spines.right':False,
 'axes.axisbelow':True,'axes.unicode_minus':True,'axes.formatter.use_mathtext':True,
 'mathtext.fontset':'stix','figure.facecolor':'white','savefig.facecolor':'white','lines.solid_capstyle':'round',
 'xtick.color':ink,'ytick.color':ink,'xtick.major.width':.65,'ytick.major.width':.65,'xtick.major.size':3,
 'ytick.major.size':3,'xtick.labelsize':8.25,'ytick.labelsize':8.25,'xtick.major.pad':3,'ytick.major.pad':3,
 'axes.labelpad':3.5,'lines.linewidth':1.45,'lines.markersize':4,'grid.linewidth':.55,'grid.color':pale,
 'legend.frameon':False,'legend.fontsize':8.3,'legend.handlelength':2.1,'legend.handletextpad':.55,
 'legend.columnspacing':1.4,'legend.borderpad':.28,'legend.labelspacing':.3,'figure.dpi':140,'savefig.dpi':360})
def data(name):return pd.read_csv(D/(name+'.csv'))
def result(name):return pd.read_csv(RES/(name+'.csv'))
def fig(h=82,width=146):return plt.figure(figsize=(width/25.4,h/25.4))
def layout(nrow,ncol,h=83,width=146,left=.105,right=.983,top=.905,bottom=.17,wspace=.37,hspace=.65,**kwargs):
    f,axs=plt.subplots(nrow,ncol,figsize=(width/25.4,h/25.4),**kwargs)
    f.subplots_adjust(left=left,right=right,top=top,bottom=bottom,wspace=wspace,hspace=hspace)
    return f,axs
def grid(ax,which='y'):
    ax.grid(True,axis=which,color=pale,linewidth=.6)
def tag(ax,x,y,t,c=ink,ha='left',va='top',size=8.5,box=False,**kwargs):
    return ax.text(x,y,t,transform=ax.transAxes,color=c,ha=ha,va=va,fontsize=size,bbox=dict(fc=white,ec='none',alpha=.9,pad=1)if box else None,**kwargs)
def line(ax,x,y,i=0,label=None,**kw):
    opt=dict(color=palette[i],ls=styles[i%5],lw=1.32)
    opt.update(kw)
    return ax.plot(x,y,label=label,**opt)[0]
def legend(f,handles,labels,ncol,y=.995,x=.5,**kw):
    return f.legend(handles,labels,loc='upper center',ncol=ncol,bbox_to_anchor=(x,y),**kw)
def sub(ax,name,loc='center',**kw):
    return ax.set_title(name,loc=loc,**kw)
def call(ax,txt,xy,xytext,c=ink,ha='left',va='center',**kw):
    opts=dict(fontsize=8.25,color=c,ha=ha,va=va,arrowprops=dict(arrowstyle='-',color=c,lw=.7,shrinkA=2.2,shrinkB=2.3),
              bbox=dict(boxstyle='square,pad=.08',fc=white,ec='none',alpha=.95))
    opts.update(kw)
    return ax.annotate(txt,xy,xytext,**opts)
def save(f,name):
    # Fixed physical size keeps all source files, manuscript figures and proofs comparable.
    f.canvas.draw()
    renderer=f.canvas.get_renderer()
    bounds=f.get_tightbbox(renderer).bounds
    x,y,w,h=bounds
    if min(x,y)<-.01 or x+w>f.get_figwidth()+.01 or y+h>f.get_figheight()+.01:
        print('Inspect edges',name,[round(v*25.4,2)for v in [x,y,f.get_figwidth()-x-w,f.get_figheight()-y-h]],flush=True)
    f.savefig(G/(name+'.png'),dpi=360,metadata={'Software':'Matplotlib'})
    f.savefig(V/(name+'.svg'),metadata={'Date':None,'Creator':'Matplotlib'})
    q=Image.open(G/(name+'.png')).convert('RGB');q.thumbnail((880,990))
    q.save(T/(name+'.png'))
    print(name,q.size,flush=True)
    plt.close(f)
def run(names,ns):
    wanted=sys.argv[1:] or names
    for n in wanted:
        if n in names:ns['plot_'+n]()
