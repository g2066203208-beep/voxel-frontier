"""Chapter 4. Read only the published rated/results series. No Abaqus or network.
Use Python 3, Matplotlib, NumPy and Pillow. All four points in a column in
Fig. 4-18 are separate metrics with independently determined peak times.
"""
from pathlib import Path
import csv
import hashlib
import json
import math
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.transforms import ScaledTranslation
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DATA = HERE.parent/'rated'/'results'
FIG = HERE/'fig'
WIDTH, DPI = 14.5/2.54, 450
BLUE, RED = '#174D78', '#A43A1F'
GRID = '#D4D9DD'
MM = ('100','120')
HORIZ = r'$\overline{V}$ / $(\mathrm{m}\,\mathrm{s}^{-1})$'
ABS = r'$a_{\mathrm{abs,h}}$ / $(\mathrm{m}\,\mathrm{s}^{-2})$'
CASES = ('W11','E07','F11','C11')
QUAKE = dict(W11='none', E07='I7R', F11='I7F', C11='I7R')
STEPS = {'W11':'signed_combination','F11':'F11_step','C11':'C11_step'}
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9.1,
    'mathtext.fontset':'stix','axes.linewidth':.65,'axes.spines.top':False,
    'axes.spines.right':False,'axes.axisbelow':True,'axes.labelpad':2,
    'axes.labelsize':9.3,'xtick.labelsize':8,'ytick.labelsize':8,
    'xtick.direction':'in','ytick.direction':'in','xtick.major.width':.65,
    'ytick.major.width':.65,'xtick.major.size':2.6,'ytick.major.size':2.6,
    'xtick.major.pad':3,'ytick.major.pad':3,'legend.frameon':False,
    'legend.fontsize':9.2,'savefig.facecolor':'white'})

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(name, record):
    path = DATA/name
    record['rated/results/'+name] = sha(path)
    if name.endswith('.json'):
        return json.loads(path.read_bytes())
    with path.open(encoding='utf-8-sig',newline='') as fp:
        return list(csv.DictReader(fp))

def indexed(rows, key):
    out = {key(row):row for row in rows}
    assert len(out)==len(rows)
    return out

def check_base(src):
    audit = read('checks.json',src)
    for mm in MM:
        assert all(audit[mm]['checks'].values()) and audit[mm]['checks']['no_dynamic_gravity']
        assert not audit[mm]['legacy_equivalence']['included_in_new_wind_series']
    return indexed(read('peaks.csv',src),lambda x:(x['mm'],x['case']))

def verify_layout(fig):
    """Check visible axes, titles, legends and tick labels at print scale."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    labels = []
    for ax in fig.axes:
        labels += [ax.xaxis.label, ax.yaxis.label, ax.title]
        labels += ax.get_xticklabels()+ax.get_yticklabels()+list(ax.texts)
    labels += [v for group in fig.legends for v in group.get_texts()]
    boxes = []
    for obj in labels:
        if not obj.get_visible() or not obj.get_text():
            continue
        b = obj.get_window_extent(renderer)
        assert b.x0>=0 and b.y0>=0 and b.x1<fig.bbox.width and b.y1<fig.bbox.height,obj.get_text()
        for other,s in boxes:
            assert not b.overlaps(other),(obj.get_text(),s)
        boxes.append((b,obj.get_text()))
    for leg in fig.legends:
        for a in fig.axes:
            assert not a.bbox.overlaps(leg.get_window_extent(renderer))
    return len(boxes)

def save(fig,stem,source,rows,info):
    labels = verify_layout(fig)
    img = FIG/(stem+'.png')
    tab = FIG/(stem+'.csv')
    fig.savefig(img,dpi=DPI,metadata={'Software':'Matplotlib'})
    plt.close(fig)
    with Image.open(img) as png:
        assert abs(png.width-WIDTH*DPI)<1
        assert png.getbbox() and min(png.convert('L').getextrema())<100
        size=list(png.size)
    with tab.open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    with tab.open('r',encoding='utf8',newline='') as fp:
        saved=list(csv.DictReader(fp))
        assert len(saved)==len(rows)
        for row,back in zip(rows,saved):
            assert all(str(value)==back[key] for key,value in row.items())
    assert all(sha(DATA/Path(k).name)==h for k,h in source.items())
    info.update(source_sha256=source,script_sha256=sha(Path(__file__)),png_sha256=sha(img),
        csv_sha256=sha(tab),width_cm=14.5,dpi=DPI,pixels=size,records=len(rows),checked_text_boxes=labels,
        rendered_text_within_page_and_disjoint=True)
    (FIG/(stem+'.json')).write_text(json.dumps(info,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(stem,len(rows),size)

def five_winds():
    source={}
    reference = check_base(source)
    allpeaks = read('five_speed.csv',source)
    peaks = indexed(allpeaks,lambda q:(q['mm'],q['case']))
    assert len(peaks)==20
    speeds = sorted({float(x['speed_mps']) for x in allpeaks})
    assert speeds==[9.343881,11.4,15.,19.20214,24.]
    codes = ['%02d'%int(s) for s in speeds]
    metrics = [
        ('U_m','U_t_s',r'$U_{\mathrm{h}}$ / m',(1.76,2.73),[1.8,2.0,2.2,2.4,2.6]),
        ('Aa_m_s2','Aa_t_s',ABS,(.46,2.31),[.5,1.,1.5,2.]),
        ('CT_M_max_MNm','CT_M_t_s',r'$M_{\mathrm{CT}}$ / (MN$\cdot$m)',(65,100),[70,80,90,100]),
        ('plate_MPa','plate_t_s',r'$\sigma_{\mathrm{v,max}}$ / MPa',(345,366.5),[345,350,355,360,365])]
    for mm in MM:
        for s,code in zip(speeds,codes):
            for typ in 'WC':
                case = typ+code
                row = peaks[mm,case]
                assert float(row['speed_mps'])==s
                assert row['eq']==('I7R' if typ=='C' else 'none')
                assert row['source']==('signed_combination' if case=='W11' else 'native_step')
                for col,tcol,*_ in metrics:
                    assert float(row[col])>0 and 30<=round(float(row[tcol]),3)<=278.995
                    if code=='11' and col!='CT_M_max_MNm':
                        assert float(row[col])==float(reference[mm,case][col])
    # Reintegrate the horizontal moment components and check the saved-frame
    # flange maximum for the extra two W11/C11 pairs (no interpolated times).
    sections=read('sections.csv',source)
    for mm in MM:
        for case in ('W11','C11'):
            points=[x for x in sections if x['mm']==mm and x['case']==case]
            assert len(points)==250
            moment=[math.hypot(float(x['C_Mx_MNm'])+float(x['T_Mx_MNm']),
                               float(x['C_Mz_MNm'])+float(x['T_Mz_MNm'])) for x in points]
            assert abs(max(moment)-float(peaks[mm,case]['CT_M_max_MNm']))<1.e-9
            assert max(float(x['plate_MPa']) for x in points)==float(peaks[mm,case]['plate_MPa'])
    fig,ax = plt.subplots(2,2,figsize=(WIDTH,4.05),dpi=DPI)
    fig.subplots_adjust(left=.124,right=.979,bottom=.143,top=.895,hspace=.315,wspace=.435)
    records=[]
    for a,(key,tk,unit,limits,ticks) in zip(ax.flat,metrics):
        y={}
        for kind in 'WC':
            y[kind]=np.array([float(peaks['100',kind+code][key]) for code in codes])
            assert min(y[kind])>limits[0] and max(y[kind])<limits[1]
        for j,(speed,code) in enumerate(zip(speeds,codes)):
            w,c=(peaks['100',typ+code] for typ in 'WC')
            records.append(dict(mm=100,speed_mps=speed,quantity=key,W_case=w['case'],C_case=c['case'],
                W=w[key],C=c[key],change_percent=100.*(float(c[key])/float(w[key])-1.),
                W_t_s=w[tk],C_t_s=c[tk],W_source=w['source'],C_source=c['source']))
        a.set_xlim(7.78,25.3)
        a.set_xticks(speeds,['9.344','11.4','15','19.202','24'])
        # Only the *labels* of the first pair move. Data coordinates and tick
        # marks retain the true spacing of 9.343881 and 11.4 m/s.
        for offset,label in zip((-3.6,2.9),a.get_xticklabels()[:2]):
            label.set_transform(label.get_transform()+ScaledTranslation(offset/72,0,fig.dpi_scale_trans))
        a.set_yticks(ticks)
        a.set_ylim(*limits)
        a.grid(axis='y',color=GRID,lw=.45)
        a.set_ylabel(unit)
        a.vlines(speeds,y['W'],y['C'],color='#7D8793',lw=1.15,zorder=2)
        p=a.scatter(speeds,y['W'],s=33,marker='o',facecolor='white',edgecolor=BLUE,lw=1.2,zorder=3)
        q=a.scatter(speeds,y['C'],s=13,marker='D',facecolor=RED,edgecolor='none',zorder=4)
        assert np.array_equal(p.get_offsets()[:,0],speeds)
        assert np.array_equal(q.get_offsets()[:,1],y['C'])
    for a in ax[1]:
        a.set_xlabel(HORIZ)
    fig.legend([p,q],[r'$W$',r'$C\;(W+E)$'],loc='upper center',bbox_to_anchor=(.54,.994),
               ncol=2,borderpad=0,handletextpad=.05,columnspacing=1.45)
    save(fig,'five_winds',source,records,dict(figure='4-18',wind='NTM',model_mm=100,
        time_interval_s=[30,278.995],rp_height_m=160,rp_dt_s=.005,
        section_and_plate_frames=250,combination='I7R EQ07 at step time 30 s',
        W11='linear reconstruction; no legacy dynamic GRAV contribution',
        display='paired peaks, not necessarily simultaneous; horizontal positions are unrounded'))

def profile():
    source={}
    peak = check_base(source)
    rows = read('height.csv',source)
    series = indexed(rows,lambda x:(x['mm'],x['case'],x['ring']))
    assert len(series)==72
    names = ['R46_%02d_U'%i for i in (1,8,16,24,31,33,35,36)]+['ASSEMBLY.1']
    err = []
    rp_residual=[]
    export=[]
    for mm in MM:
        g=read(mm+'_C11_geometry.json',source)
        assert g==read(mm+'_F11_geometry.json',source)
        assert [v['name'] for v in g]==names[:-1]
        for case in CASES:
            for j,name in enumerate(names):
                row=series[mm,case,name]
                role = 'reference' if j==8 else 'ring'
                expected=STEPS.get(case,'A_native' if role=='reference' else 'signed_combination')
                assert row['source']==expected and row['eq']==QUAKE[case] and int(row['samples'])==9961
                if role=='ring':
                    assert int(row['nodes'])==g[j]['points']
                    assert abs(float(row['height_m'])-g[j]['height_m'])<6.e-6
                else:
                    assert int(row['nodes'])==1 and float(row['height_m'])==160.
                    rp_residual.append(abs(float(row['Aa_m_s2'])-float(peak[mm,case]['Aa_RP_025_m_s2'])))
                assert abs(float(row['phase_s'])+(0 if case=='E07' else 30)-float(row['Aa_t_s']))<1.e-8
                x,z = [float(row['Arel'+q])+float(row['ag'+q]) for q in '13']
                err.extend([abs(x-float(row['Aa1'])),abs(z-float(row['Aa3'])),
                            abs(math.hypot(x,z)-float(row['Aa_m_s2']))])
                export.append(dict(**row,role=role,recalculated_abs_m_s2=math.hypot(x,z)))
    assert max(err)<1.e-12 and max(rp_residual)<1.e-12
    fig=plt.figure(figsize=(WIDTH,3.96),dpi=DPI)
    grid=fig.add_gridspec(2,2,left=.108,right=.98,bottom=.126,top=.866,
                         wspace=.222,hspace=.055,height_ratios=[1.,5.15])
    styles = {
        'W11':(BLUE,'o',6.1,'white','-',1.22),
        'E07':('#23695A','s',5.7,'white','-',1.15),
        'F11':('#985312','^',3.3,'#985312',(0,(3.8,2.2)),.96),
        'C11':(RED,'D',3.4,RED,(0,(4.6,2.1)),1.0)}
    handles=[]
    for j,mm in enumerate(MM):
        lo,hi = fig.add_subplot(grid[1,j]),fig.add_subplot(grid[0,j])
        for axis in (lo,hi):
            axis.set_xlim(-.11,3.61)
            axis.set_xticks(np.arange(0,3.51,.5))
            axis.grid(axis='x',color=GRID,lw=.38)
        lo.set_ylim(-4,152.)
        lo.set_yticks([0,30,60,90,112,130,145])
        lo.axhline(112,color='#5C6873',lw=.73,ls=(0,(3.3,2.8)),zorder=1)
        lo.set_xlabel(ABS)
        if j==0:
            lo.set_ylabel(r'$H$ / m')
        hi.set_ylim(156.7,161.45)
        hi.set_yticks([158,160])
        hi.tick_params(axis='x',bottom=False,labelbottom=False)
        hi.spines['bottom'].set_visible(False)
        hi.text(2.32,160,'RP',va='center',ha='left',fontsize=7.6,color='#414B56')
        hi.set_title('(a)  100 mm' if j==0 else '(b)  IR120',fontsize=8.8,pad=4)
        # The small upper axis magnifies the last ring and the independent RP.
        # No segment is drawn between the 158 m ring and the 160 m reference point.
        for axis,yy in ((lo,1.),(hi,0.)):
            axis.plot([0],[yy],marker=[(-1,-.55),(1,.55)],markersize=5.5,markeredgewidth=.75,
                      color='black',ls='none',transform=axis.transAxes,clip_on=False,zorder=10)
        for k,case in enumerate(CASES):
            selected=[series[mm,case,name] for name in names]
            x=np.array([float(v['Aa_m_s2']) for v in selected])
            y=np.array([float(v['height_m']) for v in selected])
            assert np.all(np.diff(y)>0) and list(y[-5:])==[112.,123.5,146.5,158.,160.]
            assert min(x)>=0 and max(x)<3.45
            color,marker,size,fill,style,lw=styles[case]
            spec=dict(color=color,marker=marker,markersize=size,markerfacecolor=fill,
                      markeredgecolor=color,markeredgewidth=1 if fill=='white' else .45)
            lo.plot(x[:7],y[:7],color=color,linestyle=style,lw=lw,zorder=2+k)
            for axis,sl in ((lo,slice(None,7)),(hi,slice(7,None))):
                dots=axis.plot(x[sl],y[sl],ls='none',zorder=6+k,**spec)[0]
                assert np.array_equal(dots.get_xdata(),x[sl]) and np.array_equal(dots.get_ydata(),y[sl])
            if j==0:
                handles.append(Line2D([],[],ls=style,lw=lw,**spec))
    fig.legend(handles,CASES,ncol=4,loc='upper center',bbox_to_anchor=(.535,1.002),
               borderpad=.05,handlelength=1.85,columnspacing=1.1,handletextpad=.52)
    save(fig,'ring_profile',source,export,dict(figure='4-19',axes='height (m) vs horizontal absolute acceleration (m/s^2)',
        panels_mm=[100,120],legend=QUAKE,ring_aggregation='mean relative components first; then add ground and take norm',
        rp_and_ring_nominal_dt_s=.025,samples=9961,event_window_s=[0,248.995],reference='RP = ASSEMBLY.1',
        upper_axis='expanded 158 m ring and 160 m reference, no line between these different locations',
        lower_axis='lines guide the eye between sampled levels; dashed horizontal line at 112 m',
        peak_vector_max_component_or_norm_error_ms2=max(err),rp_max_error_vs_peaks_same_sampling_ms2=max(rp_residual),
        validation_scope='rebuild vectors at exported peak times, not a second search through raw histories'))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert FIG.is_dir() and DATA.is_dir()
    five_winds()
    profile()

