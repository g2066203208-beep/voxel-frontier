"""Generate Chapter 5 plots from archived frame data. No model changes, no solver calls.

Run with a local FE21 folder as the only argument to re-extract the integration
points from gravity.npz and *_points.npz. With no argument reuse j13_fields.csv.
Inputs A/A120 are the W09, E07, C09 jobs. R/R120 provide the two rated steps.
No historical W/W100 or C/C100 response is used in these figures.
"""
from pathlib import Path as P
import hashlib, sys, csv, json
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator

folder = P(__file__).resolve().parent
n = folder.parent
dest = folder/'fig'
R = n/'rated/results'
neutral, blue, red, teal = '#364352', '#235C89', '#AC481C', '#0E745E'

def table(src):
    with src.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def mises(v):
    x, y, z, a, b, c = v
    return np.sqrt(((x-y)**2+(y-z)**2+(x-z)**2)/2.+3.*(a*a+b*b+c*c))

def extract(fe):
    """Use global XYZ (Y vertical), stresses in MPa. Each path comprises three layers."""
    paths = []
    for tag, mm in [('A','100'),('A120','120')]:
        p = fe/tag/'post'
        gravity = p/'gravity.npz'
        g_hash = hashlib.sha256(gravity.read_bytes()).hexdigest()
        assert g_hash == {'100':'3dcea0a110080648387442bdf4e31d15df8ad87cdc45110c4ae016fc032c433d',
                          '120':'2c3158a04e23b1ba34c0b8dbb14f4fda10a7faabe6fba09265db286f3f9c5491'}[mm]
        with np.load(gravity) as data:
            X = data['xyz']; S = data['FLANGE_SOLID-1']
        assert X.shape == (55296,3) and S.shape == (55296,6)
        def value(i, ds, use, ref, file_sha):
            x,y,z = X[i]
            r = np.hypot(x,z)
            a,b = x/r,z/r
            q = S[i]+ds
            xx,yy,zz,xy,xz,yz = q
            rad = xx*a*a + 2*a*b*xz + zz*b*b
            tang = xx*b*b - 2*a*b*xz + zz*a*a
            row = dict(mm=mm,case=use,location=ref,element=i//8+1,ip=i%8+1,
                       x_m=x,y_m=y,z_m=z,r_m=r,azimuth_deg=np.rad2deg(np.arctan2(z,x))%360,
                       gravity_vm=mises(S[i]),delta_vm=mises(ds),total_vm=mises(q),
                       radial_MPa=rad,hoop_MPa=tang,axial_MPa=yy,radial_shear_MPa=a*xy+b*yz,
                       vertical_shear_resultant_MPa=np.hypot(xy,yz))
            for name, vector in [('g_',S[i]),('d_',ds)]:
                row.update({name+'S'+key+'_MPa':v for key,v in zip(('11','22','33','12','13','23'),vector)})
            row.update(gravity_sha256=g_hash,points_sha256=file_sha)
            paths.append(row)
        if mm == '100':
            for el,ip in [(4974,8),(6082,6),(6564,8)]:
                for layer in (el-4608,el-2304,el):
                    for gauss in (ip-4,ip):
                        value((layer-1)*8+gauss-1, np.zeros(6), 'Gravity', str(el), '')
        for case, sec in [('W09',262),('E07',97),('C09',126),('F11',57),('C11',126)]:
            stem = p if not case.endswith('11') else fe/('R'+tag[1:])/'post'
            z = stem/(case+'_points.npz')
            sha = hashlib.sha256(z.read_bytes()).hexdigest()
            with np.load(z) as data:
                a = data['top']
            point, = a[np.isclose(a[:,0],sec)]
            i = int(point[1])
            assert np.allclose(S[i],point[2:8],rtol=1.e-9,atol=1.e-9)
            value(i,point[8:],case,sec,sha)
            f = R/(mm+'_'+case+'_frames.csv') if case.endswith('11') else n/'resultsA'/(mm+'_'+case+'_fields.csv')
            peak = max(table(f)[0 if case=='E07' else 30:],key=lambda r:float(r['plate_MPa']))
            assert peak['plate_site']==str(i//8+1)+'/IP'+str(i%8+1)
            assert abs(paths[-1]['total_vm']-float(peak['plate_MPa'])) < 1.e-7
            assert float(peak['t_s'])==sec
    with (dest/'j13_fields.csv').open('w',encoding='utf8',newline='') as out:
        w = csv.DictWriter(out,list(paths[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(paths)

def vector(rows,key):
    return np.asarray([float(r[key]) for r in rows])

def finish(fig,name):
    fig.savefig(dest/('j13_'+name+'.png'),dpi=400,facecolor='white',
                metadata={'Description':'Plotted by paper/jointfig13.py. Source data in resultsA, rated/results and paper/fig/j13_fields.csv.'})
    plt.close(fig)

def axes_style(ax):
    ax.grid(axis='y',color='#d4dbe1',lw=.45)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8,length=2.6,pad=2.8)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))

def build():
    mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.linewidth':.65,
                         'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,
                         'legend.frameon':False,'legend.fontsize':8.5,'axes.labelpad':3})
    source = table(dest/'j13_fields.csv')
    cases = ['W09','E07','C09']
    times = np.r_[np.arange(249),248.995]
    d = {}
    for case in cases:
        rows = table(n/'resultsA'/('100_'+case+'_fields.csv'))[0 if case=='E07' else 30:]
        phase = vector(rows,'t_s')-(0 if case=='E07' else 30)
        assert len(rows)==250 and abs(phase-times).max()<1.e-4
        d[case] = rows

    # 5-1. Same definition of total Mises stress on the two sides. Separate axes.
    fig,axes = plt.subplots(2,1,figsize=(5.65,3.42),sharex=True)
    fig.subplots_adjust(left=.131,right=.967,bottom=.137,top=.875,hspace=.165)
    for ax,key,label in zip(axes,['plate_MPa','s01_vm_MPa'],['F','S']):
        axes_style(ax)
        for case,color,ls in zip(cases,[blue,teal,red],['--',':','-']):
            y = vector(d[case],key)
            ax.plot(times,y,color=color,ls=ls,lw=.94 if ls!=':' else 1.25,label=case)
            j = int(np.argmax(y))
            ax.scatter(times[j],y[j],s=13,marker='o',facecolor='white',edgecolor=color,lw=.9,zorder=5)
        ax.set_ylabel(r'$\sigma_{\mathrm{v,'+label+r'}}$ / MPa')
        ax.set_ylim((308,371) if key=='plate_MPa' else (0,169))
        ax.set_xlim(0,250)
    axes[0].legend(loc='lower center',bbox_to_anchor=(.5,1.035),ncol=3,borderaxespad=0,handlelength=2.8)
    axes[-1].set_xlabel(r'$\tau$ / s')
    finish(fig,'pair')

    # 5-2. Physical radii of the controlling integration points, no interpolation.
    fig,axes=plt.subplots(3,1,figsize=(5.65,3.44),sharex=True,sharey=True)
    fig.subplots_adjust(left=.134,right=.967,bottom=.141,top=.962,hspace=.18)
    for ax,case,color in zip(axes,cases,[blue,teal,red]):
        axes_style(ax)
        rr = vector(d[case],'plate_r_m')
        ax.axhspan(1.7,1.8,color='#e7eff5',zorder=0)
        ax.axhline(1.985,color='#747b84',lw=.75,ls='--')
        ax.scatter(times,rr,color=color,s=6,linewidths=0)
        ax.text(.99,.94,case,va='top',ha='right',transform=ax.transAxes,color=color,
                bbox=dict(facecolor='white',edgecolor='none',alpha=.86,pad=1.25))
        ax.set_xlim(0,250);ax.set_ylim(1.65,2.27);ax.set_yticks([1.75,1.985,2.12],['1.750','1.985','2.120'])
    axes[1].set_ylabel(r'$r$ / m')
    axes[-1].set_xlabel(r'$\tau$ / s')
    finish(fig,'radius')

    # 5-3. Inequality (5-5) on synchronized maxima of the disturbance fields.
    w,e,c=[vector(d[case],'disturbance_vm_MPa') for case in cases]
    lower,upper=np.abs(w-e),w+e
    assert max(np.max(lower-c),np.max(c-upper))<1.e-5
    fig,ax=plt.subplots(figsize=(5.65,2.80))
    fig.subplots_adjust(left=.126,right=.964,bottom=.181,top=.838)
    axes_style(ax)
    ax.fill_between(times,lower,upper,color='#e5eff5',linewidth=0)
    ax.plot(times,upper,color=blue,ls='-',lw=.8,label=r'$m_\mathrm{W}+m_\mathrm{E}$')
    ax.plot(times,lower,color=teal,ls='--',lw=.9,label=r'$|m_\mathrm{W}-m_\mathrm{E}|$')
    ax.plot(times,c,color=red,lw=1.1,label=r'$m_\mathrm{WE}$')
    ax.set_xlim(78,122);ax.set_ylim(0,215)
    ax.set_xticks(np.arange(80,121,5));ax.set_yticks([0,50,100,150,200])
    ax.axvline(96,ls=':',color=neutral,lw=.8)
    for q,z in zip([upper,lower,c],[blue,teal,red]):
        ax.scatter([96],[q[96]],s=15,fc='white',ec=z,lw=.9,zorder=4)
    ax.set_xlabel(r'$\tau$ / s');ax.set_ylabel(r'$m$ / MPa')
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=3,borderaxespad=0)
    finish(fig,'bound')

    # 5-4. Keep the actual Gauss samples. Lines merely join neighboring integration points.
    fig,axes=plt.subplots(1,3,figsize=(5.65,2.95),sharey=True)
    fig.subplots_adjust(left=.128,right=.974,bottom=.203,top=.749,wspace=.245)
    for ax,ref in zip(axes,['4974','6082','6564']):
        rows=[r for r in source if r['case']=='Gravity' and r['location']==ref and r['mm']=='100']
        depth=(vector(rows,'y_m')-112.05)/.1
        assert len(rows)==6 and np.all(np.diff(depth)>0) and max(abs(np.diff(vector(rows,'r_m'))))<1.e-5
        axes_style(ax)
        ax.axvline(0,ls=':',lw=.7,color='#939ba5')
        for name,tex,clr,pt in zip(['radial_MPa','axial_MPa','radial_shear_MPa'],
                                   [r'$\sigma_{rr}$',r'$\sigma_{yy}$',r'$\tau_{ry}$'],
                                   [red,blue,teal],['o','s','^']):
            ax.plot(vector(rows,name),depth,marker=pt,ms=3.35,mfc='white',mew=.9,color=clr,lw=.95,label=tex)
        ax.set_title(ref,pad=4,fontsize=9)
        ax.set_ylim(-.50,.50);ax.set_yticks([-.5,-.25,0,.25,.5])
        ax.set_xlim({'4974':(-190,48),'6082':(-264,347),'6564':(-40,80)}[ref])
        ax.set_xticks({'4974':[-150,-75,0],'6082':[-200,0,200],'6564':[-30,0,30,60]}[ref])
    axes[0].set_ylabel(r'$\zeta/t$')
    axes[1].legend(loc='lower center',bbox_to_anchor=(.50,1.14),ncol=3,borderaxespad=0)
    fig.text(.55,.038,r'$\sigma,\ \tau$ / MPa',ha='center',fontsize=9)
    finish(fig,'paths')

    # 5-11. Histories of flange and outer-band maxima. The ordinate is the signed
    # time index from the reference earthquake onset, including the last fractional frame.
    rows=table(R/'frames.csv')
    fig,axes=plt.subplots(3,2,figsize=(5.68,4.26),sharex=True,sharey='col')
    fig.subplots_adjust(left=.145,right=.973,bottom=.115,top=.821,hspace=.14,wspace=.19)
    for j,case in enumerate(('W11','E07','C11')):
        for k,key in enumerate(('plate_MPa','outer_MPa')):
            ax=axes[j,k]
            axes_style(ax)
            for mm,clr,ls in [('100',blue,'-'),('120',red,'--')]:
                samples=[r for r in rows if r['mm']==mm and r['case']==case]
                assert len(samples)==250 and abs(vector(samples,'phase_s')-times).max()<1.e-4
                v=vector(samples,key)
                ax.plot(times,v,color=clr,ls=ls,lw=.85,label='100 mm' if mm=='100' else 'IR120')
                idx=np.argmax(v)
                ax.scatter([times[idx]],[v[idx]],s=15,fc='white',ec=clr,lw=.88,zorder=6)
            ax.set_xlim(0,250);ax.set_xticks([0,50,100,150,200,250])
            ax.set_ylim((282,375) if k==0 else (70,190))
            ax.set_yticks([290,315,340,365] if k==0 else [80,110,140,170])
            if k==0:ax.set_ylabel(case)
            if j==0:ax.set_title([r'$\sigma_{\mathrm{v,F}}$ / MPa',r'$\sigma_{\mathrm{v,O}}$ / MPa'][k],fontsize=9,pad=4)
            if j==2:ax.set_xlabel(r'$\tau$ / s')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=2,handlelength=3.1,bbox_to_anchor=(.54,.986))
    finish(fig,'history')

if __name__=='__main__':
    if len(sys.argv)==2:extract(P(sys.argv[1]).resolve())
    build()
