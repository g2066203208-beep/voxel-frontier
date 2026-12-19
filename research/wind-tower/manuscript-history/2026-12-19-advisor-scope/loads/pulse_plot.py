"""Rebuild Figure 3-32 from pinned records. Does not distribute acceleration series."""
from pathlib import Path
import sys, hashlib, io, json
from urllib.request import urlopen
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from scipy.integrate import cumulative_trapezoid
urls=[
  "https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/ef91754b329de13b8899a74f62d65623f63bf9cd/research/wind-tower/experiments/T079/seismic-evidence-20261124/record-pool/geonet-dslc/682ed668_20100903_163541_DSLC_V2A.csv",
  "https://raw.githubusercontent.com/ArtetaResearchGroup/RC-Fiap/f6b1593ddd95c4b19079d8ab90a5a5c7f207ceeb/CSS_Gmotions/Hazard_Level_1/gmotions/RSN1176_KOCAELI_YPT060.AT2",
  "https://raw.githubusercontent.com/ArtetaResearchGroup/RC-Fiap/f6b1593ddd95c4b19079d8ab90a5a5c7f207ceeb/CSS_Gmotions/Hazard_Level_1/gmotions/RSN1176_KOCAELI_YPT150.AT2"
]
here=Path(__file__).resolve().parent
source={}
def read(key):
    url=urls[key]
    b=(Path(sys.argv[1])/url.rsplit('/',1)[-1]).read_bytes() if len(sys.argv)>1 else urlopen(url,timeout=30).read()
    source[url]=hashlib.sha256(b).hexdigest()
    return io.BytesIO(b)
dslc=np.loadtxt(read(0),delimiter=',',skiprows=5)
assert len(dslc)==7386 and np.allclose(np.diff(dslc[:,0]),.02)
v1=dslc[:,[4,5]]*.001
a1=dslc[:,[1,2]]*.001
a2=np.stack([np.loadtxt(read(i),skiprows=4).ravel() for i in (1,2)],axis=1)*9.80665
assert len(a2)==7000
v2=cumulative_trapezoid(a2,dx=.005,axis=0,initial=0.)
pga=np.concatenate([np.abs(a).max(axis=0) for a in [a1,a2]])
pgv=np.concatenate([np.abs(a).max(axis=0) for a in [v1,v2]])
assert np.allclose(pga,[2.3528,2.4837,2.22369515277,3.155828022585],rtol=1e-9)
assert np.allclose(pgv,[.65998,.39111,.69693484129,.71864610054],rtol=1e-9)
font=FontProperties(family=['Times New Roman','SimSun'],size=11)
plt.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':10.5,'axes.linewidth':.8,
    'axes.unicode_minus':True,'axes.spines.top':False,'axes.spines.right':False,'xtick.direction':'in','ytick.direction':'in',
    'path.simplify':False})
fig,axs=plt.subplots(2,1,figsize=(6.12,3.84))
fig.subplots_adjust(left=.136,bottom=.135,right=.963,top=.907,hspace=.635)
for i,(ax,x,v,label,names) in enumerate(zip(axs,[dslc[:,0]-dslc[0,0],np.arange(len(v2))*.005],[v1,v2],
        ['(a)  Darfield, DSLC','(b)  Kocaeli, Yarimca'],[('N63°E','N27°W'),('060°','150°')])):
    ax.axhline(0,color='#c5ccd4',lw=.65)
    ax.grid(axis='y',color='#d2d9dd',linewidth=.45,linestyle=':')
    for j,(color,ls) in enumerate([('#174d73','-'),('#b74713','--')]):
        ax.plot(x,v[:,j],linewidth=.78,ls=ls,color=color,label=names[j])
    ax.text(0,1.07,label,transform=ax.transAxes,ha='left',va='bottom',fontsize=11)
    ax.legend(loc='lower right',bbox_to_anchor=(1.01,1.007),frameon=False,ncol=2,handlelength=2,columnspacing=1.15,borderaxespad=0.)
    ax.set_xlim(0,[150,35][i]);ax.set_ylim(-.8,.8);ax.set_yticks([-.8,-.4,0,.4,.8])
    ax.set_xticks(np.arange(0,[151,36][i],[15,5][i]))
    ax.set_ylabel('速度 / (m·s⁻¹)',fontproperties=font,labelpad=3)
    ax.set_xlabel('时间 / s',fontproperties=font,labelpad=0.)
fig.savefig(here/'pulse_velocity.png',dpi=390,facecolor='white')
receipt=dict(input_sha256=source,order=['N63E','N27W','060','150'],PGA_ms2=pga.tolist(),PGV_ms=pgv.tolist(),
             DSLC='V2A provider velocities from mm/s; t0 shifted by +5 s',
             Yarimca='AT2 acceleration * 9.80665, initial v=0, trapezoidal integration for comparison only',
             figure_sha256=hashlib.sha256((here/'pulse_velocity.png').read_bytes()).hexdigest())
(here/'pulse_checks.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('PGA',pga,'PGV',pgv)
