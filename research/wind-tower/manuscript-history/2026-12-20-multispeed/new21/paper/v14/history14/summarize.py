"""Combine the two nested grids only at shared times, then plot."""
from pathlib import Path
import csv,json,numpy as np,hashlib
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
out=Path(__file__).resolve().parent
def read(name):
    with (out/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,rs):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
cases=['C09','C11','C15','C19','C24']
winds=['9.344','11.4','15','19.202','24']
d={}
for mm in (100,120):
    for r in read('field_'+str(mm)):
        d.setdefault((r['case'],int(r['onset_s']),mm),[]).append(r)
dense={(r['case'],float(r['onset_s']),int(r['mm'])):r for r in read('onset')}
assert len(dense)==4010
assert all(float(t['t_quake_s'])<=228 and 50<=float(t['t_wind_s'])<=258.95 for t in dense.values())
result=[];summ=[]
assert len(d)==210
for case,u in zip(cases,winds):
    for delay in range(30,51):
        row={'case':case,'wind_mps':u,'onset_s':delay}
        for mm in (100,120):
            key=case,delay,mm
            a=d[key]
            assert [int(q['quake_s']) for q in a]==list(range(229))
            assert all(int(q['wind_s'])==int(q['quake_s'])+delay for q in a)
            for region in ('plate','outer','selected'):
                peak=max(a,key=lambda q:float(q[region+'_MPa']))
                wind_window=[r for r in a if 50<=int(r['wind_s'])<=258]
                assert len(wind_window)==209
                assert max(float(r[region+'_MPa'])for r in wind_window)==float(peak[region+'_MPa'])
                row[region+str(mm)]=float(peak[region+'_MPa'])
                row[region+'_t'+str(mm)]=int(peak['wind_s'])
                row[region+'_ip'+str(mm)]=peak[region+'_site']
            s=str(mm)
            row['probe005_'+s]=float(dense[key]['peak_MPa'])
            row['space_gap_MPa_'+s]=row['plate'+s]-row['selected'+s]
            row['time_gap_MPa_'+s]=row['probe005_'+s]-row['selected'+s]
            assert min(row['space_gap_MPa_'+s],row['time_gap_MPa_'+s])>=-1e-6
        row['drop_pct']=100*(1.-row['plate120']/row['plate100'])
        row['edge_gain_pct']=100*(row['outer120']/row['outer100']-1.)
        row['delta_ratio']=row['plate120']/295-row['plate100']/315
        row['delta_ratio_probe1']=row['selected120']/295-row['selected100']/315
        row['delta_ratio_probe005']=row['probe005_120']/295-row['probe005_100']/315
        result.append(row)
    z=result[-21:]
    for s in ('100','120'):
        key='plate'+s
        mx=max(z,key=lambda q:q[key]);mn=min(z,key=lambda q:q[key])
        summ.append(dict(case=case,mm=s,baseline=z[0][key],minimum=mn[key],maximum=mx[key],
                         min_onset=mn['onset_s'],max_onset=mx['onset_s'],max_t=mx['plate_t'+s],site=mx['plate_ip'+s],
                         upper_vs_base_pct=100*(mx[key]/z[0][key]-1),
                         max_space_gap=max(q['space_gap_MPa_'+s] for q in z),
                         max_time_gap=max(q['time_gap_MPa_'+s] for q in z)))
save('paired_fields',result);save('field_summary',summ)
for k in ('drop_pct','edge_gain_pct','delta_ratio','delta_ratio_probe1','delta_ratio_probe005'):
    v=[r[k] for r in result]
    print(k,min(v),max(v),sum(x<0 for x in v))
for r in summ: print(r['case'],r['mm'],*[round(x,4) if isinstance(x,float) else x for x in list(r.values())[2:]])
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.linewidth':.65,
 'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,
 'legend.fontsize':8,'axes.labelpad':2.5,'svg.fonttype':'path','svg.hashsalt':'joint14'})
blue='#204E7C';amber='#BC511E';green='#006D60'
fig,(ax,bx)=plt.subplots(1,2,figsize=(6.95,2.57),gridspec_kw={'width_ratios':[.96,1.26]})
fig.subplots_adjust(left=.097,right=.98,bottom=.207,top=.855,wspace=.35)
for a in (ax,bx):
    a.set_axisbelow(True);a.grid(axis='y',lw=.45,color='#C8D2D8')
    a.tick_params(length=3,labelsize=8,pad=3)
for i in range(5):
    q=summ[2*i]
    ax.vlines(i,q['minimum'],q['maximum'],color=blue,lw=1.8)
    ax.plot([i,i],[q['minimum'],q['maximum']],'_',ms=9,color=blue,mew=1.2)
    ax.plot(i,q['baseline'],'o',ms=4.8,color=amber,zorder=4,label=r'$t_0=30\ \mathrm{s}$' if not i else None)
ax.set_xticks(range(5),winds);ax.set_xlim(-.45,4.45);ax.legend(loc='lower left',bbox_to_anchor=(.015,-.04),handletextpad=.15)
ax.set_xlabel(r'$U\ /\ (\mathrm{m}\cdot\mathrm{s}^{-1})$')
ax.set_ylim(342,372);ax.set_yticks(range(345,371,5))
ax.set_ylabel(r'$\sigma_{\mathrm{v,max}}\ /\ \mathrm{MPa}$')
ax.set_title(r'(a)  $N=55\,296,\quad\Delta t=1\ \mathrm{s}$',fontsize=9,pad=6)
c=[q for q in result if q['case']=='C24']
x=[q['onset_s'] for q in c]
bx.axhline(0,lw=.65,color='#333333',ls='--')
bx.plot(x,[1000*q['delta_ratio'] for q in c],'o-',lw=.9,ms=3.6,c=blue,label=r'$55\,296\ \mathrm{IP},\ 1\ \mathrm{s}$')
den=sorted((t,1000*(float(v['ratio'])-float(dense[case,t,100]['ratio'])))for (case,t,mm),v in dense.items()if mm==120 and case=='C24')
bx.plot(*zip(*den),c=amber,lw=.9,label=r'$48\ \mathrm{IP},\ 0.05\ \mathrm{s}$')
bx.set_xlabel(r'$t_0\ /\ \mathrm{s}$')
bx.set_ylabel(r'$10^3(\eta_{120}-\eta_{100})$')
bx.set_xticks([30,35,40,45,50]);bx.set_xlim(29.6,50.4)
bx.set_title(r'(b)  $U=24\ \mathrm{m/s}$',fontsize=9,pad=6)
lo,hi=bx.get_ylim();bx.set_ylim(lo-.1,hi+(hi-lo)*.19)
bx.legend(loc='upper center',ncol=2,handlelength=1.25,handletextpad=.3,borderaxespad=.22,columnspacing=.8)
fig.savefig(out/'timing.png',dpi=450,facecolor='white')
fig.savefig(out/'timing.svg',metadata={'Date':None})
