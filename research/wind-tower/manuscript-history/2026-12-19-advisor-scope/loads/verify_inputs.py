"""Check fixed-commit CSV and JSON load evidence without rerunning any solver."""
import csv, io, json, hashlib, math, sys
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.stats import genextreme, gumbel_r
ref='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
pin={
 "public/thesis-studio/primary-data/era5-wind-bins.csv": "1bae743b385d4f24c8b5af3e0b445aae30d40c6f",
 "public/thesis-studio/figure-audit/R53/annual_maxima.csv": "6dba9a1120f4b79dd72d8851bcdc93a92a304eb5",
 "public/thesis-studio/wind-figures/wind36-review/openfast-36.csv": "891e7b099b506822dcc3dbaaad07bf52e7fab159",
 "public/thesis-studio/wind-figures/historical-control/statistics.csv": "acba3e31c175b750ea7b2067b183a2f64092e24f",
 "public/thesis-studio/primary-data/wind-36-envelopes.csv": "c4bfb8a8d3f7d0d6ca652e3cd17fde539b0c8f59",
 "research/wind-tower/experiments/T061/openfast_36_resultants.csv": "9b7972cddb31f2cc8d2c18ad9623d543459d028a",
 "public/thesis-studio/wind-figures/native/native-full-11.4-1ETM/hub_uvw.csv": "30dc116f52a0eeb99d38969b12a1b9e7317df978",
 "public/thesis-studio/wind-figures/native/native-full-11.4-NTM/hub_uvw.csv": "5d11493d775d57c39721c86f2202bf70af3d76e7",
 "research/wind-tower/manuscript-history/2026-12-16-rna-full/distributed-1ETM/1ETM/receipt.json": "bcaa3809ef0b244e5937fe51b454ea42a39c0ecc",
 "research/wind-tower/manuscript-history/2026-12-16-rna-full/distributed-NTM/NTM/receipt.json": "74e25591940bfb6b4a8ac173d408a6a47a6f63ed",
 "research/wind-tower/manuscript-history/2026-12-16-shutdown-transient/highwind/result.json": "61c5844ffbaf1cdb05ddbb221439b6f88d739435",
 "research/wind-tower/manuscript-history/2026-12-16-shutdown-transient/rated/result.json": "9282fd49e8e32b4ee827ba9839eadfef0d3f2562",
 "public/thesis-studio/seismic-archive/v7/suite_spectrum.csv": "75460c052108d160410ad40872bb29ac663cdc44",
 "research/wind-tower/manuscript-history/2026-12-16-advisor-preparation/seismic-inp/receipt.json": "577f347c99e5fa7f73d3d1f16665f7bb8190285c",
 "research/wind-tower/manuscript-history/2026-12-16-advisor-preparation/seismic-fit/fit_cases.csv": "61dcbba713e75317463f6aec8eb895df24b7e7a3"
}
def load(p):
    if len(sys.argv)>1: body=(Path(sys.argv[1])/p).read_bytes()
    else: body=urlopen('https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+ref+'/'+p,timeout=45).read()
    assert hashlib.sha1(('blob %d\0'%len(body)).encode()+body).hexdigest()==pin[p], p
    return body
with ThreadPoolExecutor(3) as pool:
    raw=list(pool.map(load,pin))
sha={k:hashlib.sha256(b).hexdigest() for k,b in zip(pin,raw)}
def data(b):
    return b.decode('utf-8-sig')
def numbers(b):
    return list(csv.DictReader(io.StringIO(data(b))))
bins,annual,wind,ctrl,envelopes,resultants,etm,ntm=map(numbers,raw[:8])
tight,normal,stop22,stop11=map(json.loads,raw[8:12])
spectrum=numbers(raw[12])
receipt=json.loads(raw[13])
kc=numbers(raw[14])
# Table 3-24 and Figure 3-8
edges=[0,4,9,12,20,25,math.inf]
hours=[sum(int(r['hours']) for r in bins if lo<=float(r['bin_lower_mps'])<hi) for lo,hi in zip(edges,edges[1:])]
assert hours==[77180,95402,10311,1187,0,0]
assert [int(r['year']) for r in annual]==list(range(2005,2026))
y=np.array([float(r['u100']) for r in annual])
annual_returns={}
for dist,check in [(genextreme,[15.77,16.39,16.91,17.49,17.86]),(gumbel_r,[15.77,16.59,17.38,18.40,19.16])]:
    p=dist.fit(y)
    q=dist.ppf(1-1/np.array([5,10,20,50,100]),*p)
    assert np.round(q,2).tolist()==check
    annual_returns[dist.name]=q.tolist()
# TurbSim: one 600 s record of each class (full fields, not the 36-seed batch)
hub={}
for name,rows in [('1ETM',etm),('NTM',ntm)]:
    t=np.array([float(r['time_s']) for r in rows])
    assert len(rows)==12000 and np.allclose(t,100+.05*np.arange(12000),rtol=0,atol=1e-8)
    u=np.array([float(r['u_m_s']) for r in rows])
    hub[name]=dict(n=len(t),mean_ms=float(u.mean()),sample_sd_ms=float(u.std(ddof=1)))
# Tables 3-9, 3-20 and 3-25, signed low-speed shaft and tower channels.
def channels(file):
    ch={(r['case'],r['channel']):float(r['mean']) for r in file}
    assert len(ch)==len(file)
    return ch
c1,c2=map(channels,[wind,ctrl])
overlap=set(c1)&set(c2)
assert len(overlap)>0
max_mean_diff=max(abs(c1[k]-c2[k]) for k in overlap)
assert max_mean_diff<1e-5
mmax={r['case']:float(r['M_bend_max_kNm'])*.001 for r in resultants}
assert len(mmax)==len(envelopes)==36
peak_discrepancy=max(abs(float(r['Mres_max_kNm'])*.001-mmax[r['case']]) for r in envelopes)
assert peak_discrepancy<1e-3
groups={}
for U in ['U09p343881','U11p4','U19p202140']:
    for turbulence in ('NTM','ETM'):
        k=U+'_'+turbulence
        ids=[k+'_S%02d'%i for i in range(1,7)]
        v=[mmax[j] for j in ids]
        M=[math.hypot(c1[j,'TwrBsMxt'],c1[j,'TwrBsMyt'])*.001 for j in ids]
        def avg(x):
            return float(np.mean([c2[j,x] for j in ids]))
        groups[k]=dict(n=len(ids),M_peak_mean_MNm=float(np.mean(v)),M_peak_sd_MNm=float(np.std(v,ddof=1)),
                       M_mean_vector_norm_mean_MNm=float(np.mean(M)),M_mean_vector_norm_sd_MNm=float(np.std(M,ddof=1)),
                       RotThrust_MN=avg('RotThrust')*.001,RotSpeed_rpm=avg('RotSpeed'),BldPitch1_deg=avg('BldPitch1'),
                       GenPwr_MW=avg('GenPwr')*.001,RtAeroCt=avg('RtAeroCt'))
assert max(mmax,key=mmax.get)=='U09p343881_ETM_S06'
assert [round(g['M_peak_mean_MNm'],2) for g in groups.values()]==[271.73,310.51,290.48,322.56,219.17,254.73]
assert [round(g['M_mean_vector_norm_mean_MNm'],2) for g in groups.values()]==[177.43,167.19,193.46,174.31,108.31,104.97]
high={}
for r in [normal,tight]:
    assert r['samples']==12001 and r['total_amplitudes']==1062
    high[r['case']]=dict(source_sha256=r['source_native_sha256'],status=r['status'],external_max_Mx_MNm=r['total_moment']['max'][0]*1e-6)
for r in [stop11,stop22]:
    assert r['samples']==1601 and r['time_start']==100 and r['time_end']==180
    high[str(r['speed_m_s'])+' shutdown']=dict(outb_sha256=r['outb_sha256'],TwrBsMyt_kNm=r['stats']['TwrBsMyt_[kN-m]'])
# Check the legacy research target separately from the 9 representative-site spectra.
T=np.array([float(r['T_s']) for r in spectrum])
goal=np.array([float(r['target_m_s2']) for r in spectrum])
mean=np.array([float(r['mean_m_s2']) for r in spectrum])
target_err=float(np.max(abs(goal-.05*9.81*2.5*np.minimum(1,.35/T)*np.minimum(1,6.56/T))))
assert target_err<1e-8
assert not receipt['solver_invoked'] and len(receipt['records'])==18
fitted={(r['scenario'],r['record']):float(r['candidate_raw_scale']) for r in kc}
for r in receipt['records']:
    assert abs(r['candidate_raw_scale']-fitted[r['scenario'],r['earthquake']])<1e-9
result=dict(commit=ref,hours=hours,returns_5_10_20_50_100=annual_returns,hub=hub,n_shared_means=len(overlap),
            max_abs_diff_channel_means=max_mean_diff,peak_discrepancy_MNm=peak_discrepancy,OpenFAST=groups,
            highwind_and_shutdown=high,legacy_TD_6_56_max_abs_diff=target_err,legacy_T1_6_227_average= float(np.interp(6.227,T,mean)),
            candidate_inputs=len(receipt['records']),candidate_solver_invoked=False,source_sha256=sha)
Path(__file__).with_name('input_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print('Inputs checked', len(sha), 'shared channels', len(overlap),'maximum discrepancies',peak_discrepancy,max_mean_diff,target_err)
