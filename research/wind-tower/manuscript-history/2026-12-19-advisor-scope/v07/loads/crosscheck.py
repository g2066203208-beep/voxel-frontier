"""Python 3.11+, run with repo root as argv[1]. Reads archived evidence; never runs solvers."""
from pathlib import Path as P
import hashlib,sys,statistics as st,csv,io,json,math,subprocess
from bisect import bisect_left
from urllib.request import urlopen
repo=P(sys.argv[1])
src=repo/'public/thesis-studio/editor-data/manuscript-advisor-v31.json'
root=repo/'research/wind-tower/manuscript-history/2026-12-19-advisor-scope'
def read(path):return json.loads(path.read_bytes())
def digest(data):return hashlib.sha256(data).hexdigest()
def tab(path):return list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig'))))
def old(path):
    rev='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
    with urlopen('https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+rev+'/'+path,timeout=30) as resp:b=resp.read()
    gitsha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert gitsha==subprocess.check_output(['git','-C',repo,'rev-parse','HEAD:'+path]).decode().strip()
    result['inputs'][path]=digest(b)
    return b.decode('utf-8-sig')
cs=read(src)['chapters']
blocks={b['id']:b for c in cs for b in c['blocks']}
result={'editor_sha256':digest(src.read_bytes()),'inputs':{}}
for path in ('modes/modal_evidence.json','modes/mode_points.csv','modes/shape_check.json','wind_readback/historical36.json','loads/input_checks.json','loads/I7_levels.csv'):
    result['inputs'][path]=digest((root/path).read_bytes())
inputs=read(root/'loads/input_checks.json')
obs=tab(root/'modes/mode_points.csv')
modes=read(root/'modes/modal_evidence.json')['R57']
coeff=read(root/'modes/shape_check.json')['power_2_through_6']['He2024_eq3.24']
for x in modes:
    i=x['mode']
    pts=[p for p in obs if int(p['mode'])==i and p['group']=='ring']
    assert len(pts)==35
    ux,uz=([float(a[k]) for a in pts] for k in ('Ux','Uz'))
    xx,zz=[sum(v*v for v in seq) for seq in (ux,uz)]
    x['major_axis']='X' if xx>zz else 'Z'
    x['axis_percent']=max(xx,zz)/(xx+zz)*100
    x['period_s']=1/x['freq']
    if i<=2:
        u=ux if xx>zz else uz
        w=[sum(c*(float(a['y_m'])/158)**j for j,c in enumerate(coeff,2)) for a in pts]
        x['MAC']=sum(a*b for a,b in zip(w,u))**2/(max(xx,zz)*sum(a*a for a in w))
        x['max_shape_diff']=max(abs(a/w[-1]-b/u[-1]) for a,b in zip(w,u))
    assert f"{x['freq']:.4f}"==blocks['ml18-table']['rows'][i][1]
    assert x['major_axis']==blocks['ml18-table']['rows'][i][2]
result['modal']=modes
stage='research/wind-tower/manuscript-history/2026-12-15-v31-stage2-research/'
js=old(stage+'recompute.mjs')
assert '(.13718/.1361)**2' in js
result['frequency_comparison']={str(f):{'error_pct':100*(f/.1361-1),'rayleigh_ratio':(f/.1361)**2,'intersection_1P_rpm':f*60} for f in (.13718,.15404,.15457)}
records=read(root/'wind_readback/historical36.json')['results']
result['wind']=[]
for i,u in enumerate(('U09p343881','U11p4','U19p202140')):
    g={}
    for t in ('NTM','ETM'):
        r=[a for a in records if a['case'].startswith(u+'_'+t+'_')]
        assert len(r)==6
        g[t]={}
        for j,k in enumerate(('Umax_m','Mmax_MNm')):
            v=[a[k] for a in r]
            g[t][k]=[st.mean(v),st.stdev(v)]
    for j,k in enumerate(('Umax_m','Mmax_MNm')):
        a,b=g['NTM'][k],g['ETM'][k]
        value=100*(b[0]/a[0]-1)
        g[k+'_increase_pct']=value
        row=blocks['b0521']['rows'][2*i+j+1]
        for item,cell in zip((a,b),row[2:4]):
            digits=4 if j==0 else 2
            assert ' ± '.join(f'{v:.{digits}f}' for v in item)==cell
        assert f'{value:.2f}'==row[4]
    result['wind'].append(g)
result['wind_reduction_pct']={t:{k:100*(1-inputs['OpenFAST']['U19p202140_'+t][k]/inputs['OpenFAST']['U11p4_'+t][k]) for k in ('RotThrust_MN','M_peak_mean_MNm')} for t in ('NTM','ETM')}
result['turbulence']={}
for k,sigma in {'NTM':.16*(.75*11.4+5.6),'1ETM':.32*(.072*(10/2+3)*(11.4/2-4)+10)}.items():
    x=inputs['hub'][k]
    result['turbulence'][k]=dict(target=sigma,TI=100*x['sample_sd_ms']/x['mean_ms'],sample_error_pct=100*(x['sample_sd_ms']/sigma-1))
levels=tab(root/'loads/I7_levels.csv')
result['I7']={}
for a in levels[::2]:
    t,tg,alpha=map(float,[a['T1_s'],a['Tg_s'],a['alpha_max']])
    target6=9.81*alpha*(5**(-.9)-.02*(6-5*tg))
    cd=target6*(6/t)**2
    assert abs(cd-float(a['T1_target_ms2']))<1e-12
    result['I7'][a['scenario']]=dict(T1=t,target6=target6,CD=cd,CV=target6*6/t)
spectra=list(csv.DictReader(io.StringIO(old(stage+'scaled-spectra.csv'))))
ts=[float(x['T_s']) for x in spectra]
def interp(t,y):
    j=bisect_left(ts,t)
    return y[j-1]+(y[j]-y[j-1])*(t-ts[j-1])/(ts[j]-ts[j-1])
def spec(t,td):return 2.5*.05*9.81*min(1,.35/t)*min(1,td/t)
av=[float(x['baseline_mean_m_s2']) for x in spectra]
result['table3_17']=[]
for t in [7.3937,6.2270,float(levels[0]['T1_s'])]:
    for td in (6.14,6.56,7.12):
        a=[spec(ti,td) for ti in ts]
        v=interp(t,a)
        result['table3_17'].append(dict(T=t,TD=td,Sa_interpolated=v,Sa_formula=spec(t,td),Sa_mean=interp(t,av),error_pct=100*(interp(t,av)/v-1),band_error_pct=max(abs(s/u-1)*100 for s,u,x in zip(av,a,ts) if x>=.2*t)))
result['table3_22']=[]
for m in modes:
    t=m['period_s']
    z=interp(t,[spec(x,6.56) for x in ts])
    vals=[t,z,interp(t,av),2*interp(t,av),4*interp(t,av)]
    assert [f'{v:.4f}' for v in vals]==blocks['s2-mode-spect-tab']['rows'][m['mode']][1:]
    result['table3_22'].append(dict(T=t,TD=6.56,Sa_interpolated=z,Sa_formula=spec(t,6.56),Sa_mean=interp(t,av)))
lambda_eq=[-math.log1p(-q)/50 for q in (.632,.1,.02)]
result['wind_bins']=[]
for count,row in zip(inputs['hours'],blocks['s3-prob-tab']['rows'][1:]):
    q=count/sum(inputs['hours'])
    p=[-100*math.expm1(-20*q*r) for r in lambda_eq]
    assert [f'{x:.4f}' for x in p]==row[3:]
    result['wind_bins'].append(dict(n=count,pct=100*q,joint_pct=p,exclusive_D_pct=-100*math.expm1(-20*q*(lambda_eq[1]-lambda_eq[2])),weight_D_pct=100*q*(lambda_eq[1]-lambda_eq[2])/lambda_eq[0]))
P(__file__).with_name('crosscheck.json').write_text(json.dumps(result,indent=2)+'\n')
print('ok')
