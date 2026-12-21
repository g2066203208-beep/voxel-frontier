"""Validate H120 peak reduction and draw the three-panel Fig. 4-16.
    python -B profile_chart.py FE21_DIRECTORY
Reads only model metadata and previously extracted CSVs. No Abaqus calls.
"""
from pathlib import Path as P
import csv
import json
import hashlib
import math
import sys
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator, FuncFormatter, NullLocator
from matplotlib.lines import Line2D

HERE=P(__file__).resolve().parent
DATA=HERE/'data'
PNG=HERE.parent/'paper/fig/profile35.png'
CASES=('W11','D11-W11','D11')
SEGMENTS=['CSEG_%02d-1'%i for i in range(1,32)]+['SSEG_%02d-1'%i for i in range(1,5)]
DPI=450

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def verify(base):
    audit=json.loads((DATA/'profile_check.json').read_bytes())
    assert audit['verified'] and audit['fields_per_case']==250 and audit['model']=='IR120'
    assert json.loads((base/'H120/model.json').read_bytes())['sha256']==audit['input_sha256']
    assert audit['peaks_sha256']==sha(DATA/'profile_peaks.csv')
    assert audit['frame_sha256']==sha(DATA/'profile_frames.csv')
    peak=rows(DATA/'profile_peaks.csv')
    frames=rows(DATA/'profile_frames.csv')
    assert len(peak)==105 and len(frames)==26250
    by={}
    for x in frames:
        by.setdefault((x['case'],x['segment']),[]).append(x)
    report={}
    for part in SEGMENTS:
        concrete=part.startswith('C')
        group=[by[c,part] for c in CASES]
        keys=['U1_m','U3_m']+(['dN_MN','dM1_MNm','dM3_MNm'] if concrete else [])
        for key in keys:
            u,e,d=(np.asarray([float(x[key]) for x in seq]) for seq in group)
            error=float(np.max(np.abs(u+e-d)))
            report[key]=max(report.get(key,0.),error)
    assert max(report.values())<1.e-8
    expected=np.r_[np.arange(30.,279.),278.995]
    for p in peak:
        seq=by[p['case'],p['segment']]
        assert np.array_equal([float(x['time_s']) for x in seq],expected)
        assert len({x['top_m'] for x in seq})==1
        assert float(p['top_m'])==float(seq[0]['top_m'])
        tests=[('U13_m','U_time_s',lambda r:math.hypot(float(r['U1_m']),float(r['U3_m']))),
               ('dS22_abs_MPa','dS22_time_s',lambda r:abs(float(r['signed_dS22_MPa'])))]
        if p['segment'].startswith('C'):
            assert float(p['cut_m'])==float(seq[0]['cut_m'])
            tests.append(('dM_MNm','dM_time_s',lambda r:math.hypot(float(r['dM1_MNm']),float(r['dM3_MNm']))))
        else:
            assert p['dM_MNm']==p['cut_m']==''
        for name,time,calc in tests:
            v=np.array([calc(row) for row in seq])
            assert np.isfinite(v).all() and abs(float(p[name])-v.max())<1.e-8
            hit=int(np.flatnonzero(expected==float(p[time]))[0])
            assert abs(v[hit]-v.max())<1.e-8
    return peak,report

def get_arrays(peak):
    indexed={(x['case'],x['segment']):x for x in peak}
    assert len(indexed)==105
    spec=[('U13_m','top_m',35,r'$U_{\mathrm{h}}$ / m'),
          ('dM_MNm','cut_m',31,r'$\Delta M_{\mathrm{h}}$ / (MN$\cdot$m)'),
          ('dS22_abs_MPa','top_m',35,r'$|\Delta\sigma_{22}|$ / MPa')]
    panels=[]
    for attr,height,count,label in spec:
        curves={}
        for case in CASES:
            seq=[indexed[case,part] for part in SEGMENTS[:count]]
            x=np.array([float(v[attr]) for v in seq])
            y=np.array([float(v[height]) for v in seq])
            assert np.all(x>0) and np.all(np.diff(y)>0)
            if count==35:assert list(y[-5:])==[112.,123.5,135.,146.5,158.]
            else:assert abs(y[0]-.455)<1.e-5 and abs(y[-1]-109.55)<1.e-5
            curves[case]=(x,y)
        panels.append((attr,label,curves))
    return panels

def graph(peak):
    mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':8.5,
        'axes.spines.top':False,'axes.spines.right':False,'axes.axisbelow':True,
        'mathtext.fontset':'stix','axes.linewidth':.65,'axes.labelsize':9.6,
        'axes.labelpad':3,'xtick.labelsize':8.,'ytick.labelsize':8.,
        'xtick.direction':'in','ytick.direction':'in','xtick.major.width':.65,
        'ytick.major.width':.65,'xtick.major.size':2.6,'ytick.major.size':2.6,
        'xtick.major.pad':3,'ytick.major.pad':3,'legend.frameon':False})
    fig,axs=plt.subplots(1,3,figsize=(14.5/2.54,9.65/2.54),dpi=DPI,sharey=True)
    fig.subplots_adjust(left=.116,right=.98,bottom=.154,top=.963,wspace=.162)
    styles=[dict(color='#174D78',marker='o',mfc='white',ls='-',lw=1.18),
            dict(color='#23695A',marker='s',mfc='white',ls=(0,(4.4,1.8,1.,1.8)),lw=1.07),
            dict(color='#A43A1F',marker='D',mfc='#A43A1F',ls=(0,(3.4,1.8)),lw=1.12)]
    panel_data=get_arrays(peak)
    for j,(ax,(attr,label,curves)) in enumerate(zip(axs,panel_data)):
        ax.set_ylim(-3.,162.)
        ax.set_yticks([0,30,60,90,112,135,158])
        ax.set_xlabel(label)
        if not j:ax.set_ylabel(r'$H$ / m')
        ax.grid(axis='y',color='#D7DDE1',lw=.4)
        ax.axhline(112,color='#526473',lw=.8,ls=(0,(3,2.3)),zorder=1)
        vals=np.concatenate([curves[k][0] for k in CASES])
        if j==2:
            # Concrete and steel have different scales. Preserve the true
            # ordinates and leave a gap at the material transition.
            xmin=vals.min()*.80
            xmax=vals.max()*1.18
            ax.set_xscale('log')
            ax.set_xlim(xmin,xmax)
            choices=np.array([q*10.**p for p in range(-4,5) for q in [1.,2.,5.]])
            choices=choices[(choices>=xmin)&(choices<=xmax)]
            nstep=max(1,int(np.ceil(len(choices)/4)))
            major=choices[::nstep]
            ax.set_xticks(major)
            ax.xaxis.set_minor_locator(NullLocator())
            ax.xaxis.set_major_formatter(FuncFormatter(lambda value,pos:'%g'%value))
        else:
            ax.set_xlim(-.025*vals.max(),1.08*vals.max())
            ax.xaxis.set_major_locator(MaxNLocator(nbins=4,steps=[1,2,2.5,5,10],min_n_ticks=3))
        for i,(case,sty) in enumerate(zip(CASES,styles)):
            x,y=curves[case]
            # Keep concrete and steel as separate traces for segment extrema.
            spans=[slice(0,31),slice(31,35)] if j==2 else [slice(None)]
            for sl in spans:
                xs,ys=x[sl],y[sl]
                step=[1,3,5][i]
                markers=list(range(step,len(xs),7)) if len(xs)>5 else list(range(len(xs)))
                if j==0:markers.append(len(xs)-1)
                line=ax.plot(xs,ys,**sty,markersize=3.4 if i<2 else 3.0,
                    markeredgewidth=.8 if i<2 else .55,markevery=sorted(set(markers)),
                    clip_on=False,zorder=2+i)[0]
                assert np.array_equal(line.get_xdata(),xs) and np.array_equal(line.get_ydata(),ys)
    handles=[Line2D([],[],**s,markersize=4,markeredgewidth=.9) for s in styles]
    legend=axs[1].legend(handles,['W11','D11 − W11','D11'],loc='upper center',
        bbox_to_anchor=(.50,.985),borderaxespad=0.,handlelength=1.65,
        handletextpad=.5,labelspacing=.65,fontsize=8.2,facecolor='white',frameon=True,
        edgecolor='white',framealpha=1.,fancybox=False)
    fig.canvas.draw()
    render=fig.canvas.get_renderer()
    assert legend.get_window_extent(render).y0>axs[1].transData.transform((0,112))[1]
    labels=list(legend.get_texts())
    for a in axs:
        labels+=[a.xaxis.label,a.yaxis.label,*a.get_yticklabels()]
        labels.extend(v for v in a.get_xticklabels()
                      if a.get_xlim()[0]<=v.get_position()[0]<=a.get_xlim()[1])
    seen=[]
    for text in labels:
        if not text.get_visible() or not text.get_text():continue
        b=text.get_window_extent(render)
        assert b.x0>=0 and b.x1<=fig.bbox.width and b.y0>=0 and b.y1<=fig.bbox.height,text.get_text()
        for name,other in seen:
            assert not b.overlaps(other),(name,text.get_text())
        seen.append((text.get_text(),b))
    return fig

def main(base):
    peak,err=verify(base)
    fig=graph(peak)
    fig.savefig(PNG,dpi=DPI,facecolor='white')
    plt.close(fig)
    desc=dict(figure='4-16',image_sha256=sha(PNG),source_sha256=sha(DATA/'profile_peaks.csv'),
              signed_closure_error=err,model='IR120',series=list(CASES),
              sampling='250 saved fields; peak times independent, no increment interpolation',
              segment_top='outer ring mean horizontal displacement; segment maximum axial increment assigned to top height',
              moment='bottom-layer mid-cut of each concrete segment; no tendon or shift to 112 m',
              stress_axis='logarithmic MPa; separate concrete and steel traces',
              width_cm=14.5,height_cm=9.65,dpi=DPI)
    (DATA/'profile_figure.json').write_text(json.dumps(desc,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print('Fig. 4-16',err,flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    main(P(sys.argv[1]).resolve())
