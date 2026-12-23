"""Nine-scenario seismic load preparation, direct spectral verification and BF8 screening.
All source time histories must be verified. No Abaqus or OpenFAST invoked.
"""
from pathlib import Path as P
import csv, hashlib, io, json, math, re, sys, zipfile
import numpy as np
from scipy.signal import lfilter
from scipy.spatial import ConvexHull
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
DT=.005
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def readcsv(raw):
    a=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
    assert a.ndim==2 and a.shape[1]>=3 and np.isfinite(a).all()
    assert np.max(abs(a[:,0]-np.arange(len(a))*DT))<1e-8
    return a[:,1:3]
def direction(a):
    if a%90==0:return {0:(0,1),90:(1,0),180:(0,-1),270:(-1,0)}[a%360]
    t=math.radians(a);return math.sin(t),math.cos(t)
def amp(raw,name):
    m=re.search(r'(?mi)^\*Amplitude,[^\n]*\bname\s*=\s*'+name+r'(?:,|\s*$)[^\n]*\n([^*]+)',raw.decode('ascii'))
    a=np.fromstring(','.join(x.strip().rstrip(',') for x in m[1].strip().splitlines()),sep=',').reshape(-1,2)
    assert np.max(abs(a[:,0]-np.arange(len(a))*DT))<1e-8
    return a[:,1]
def sources(method,cur,spec):
    v7=method/'public/thesis-studio/seismic-archive/v7'
    r45=method/'public/thesis-studio/inp-archive/R45_EQ_RESEARCH_CANDIDATE'
    manifest=js(v7/'manifest.json');summary=js(v7/'summary.json')
    assert sha(v7/'summary.json')==manifest['summary.json']['sha256']
    receipt={r['id']:r for r in js(r45/'receipt.json')['records']}
    raw={};proof={}
    for r in summary['selected']:
        k=r['id'];name=k+'_'+r['station'];zp=v7/(name+'.zip');rp=receipt[k]
        assert sha(zp)==manifest[zp.name]['sha256']==rp['zip_sha256']
        with zipfile.ZipFile(zp) as z:
            assert z.testzip() is None
            m={P(n).name:z.read(n) for n in z.namelist() if not n.endswith('/')}
        for fn,h in r['files'].items():assert digest(m[fn])==h
        ori=readcsv(m['original_horizontal_SI.csv'])
        sc=readcsv(m['scaled_reference_SI.csv'])
        assert ori.shape==sc.shape==(rp['npts'],2)
        assert np.max(abs(sc-ori*rp['scale_from_source']))<1e-7
        e1,n1=direction(rp['azimuth_deg'][0]);e2,n2=direction(rp['azimuth_deg'][1])
        R=np.array([[e1,-n1],[e2,-n2]])
        assert np.max(abs(R.T@R-np.eye(2)))<1e-12
        a=ori@R
        af=r45/(name+'_amplitudes.inc')
        assert sha(af)==rp['amplitude_sha256']
        xz=np.column_stack([amp(af.read_bytes(),n) for n in ('EQ_X_EAST_SI','EQ_Z_MINUS_NORTH_SI')])/rp['scale_from_source']
        err=float(np.max(abs(a-xz)))
        assert err<2e-8,(k,err)
        raw[k]=a
        proof[k]={'source_zip_sha256':sha(zp),'R45_amplitude_sha256':sha(af),'original_member_sha256':digest(m['original_horizontal_SI.csv']),'max_abs_delta_vs_inverse_R45_mps2':err,'scope':'original processed SI record restored from V7; no claim byte-identical K4 deck'}
    assert len(raw)==7
    for key in ('TCU068','TCU075'):
        folder=cur/'selected-waveforms'/key
        rec=js(folder/'SOURCE.json');a=[]
        for axis in ('E','N'):
            p=folder/(key+'_'+axis+'.txt')
            assert sha(p)==next(q['sha256'] for q in rec['files'] if q['name']==p.name)
            q=np.loadtxt(p,delimiter=',',skiprows=1)
            assert len(q)==19000 and np.max(abs(q[:,0]-np.arange(len(q))*DT))<1e-8
            a.append(q[:,1]/100*(1 if axis=='E' else -1))
        raw[key]=np.column_stack(a);proof[key]={'source_manifest_sha256':sha(folder/'SOURCE.json'),'files':rec['files'],'scope':'original corrected CWB, east to X and negative north to Z'}
    folder=cur/'selected-waveforms/GeoNet_I6F'
    for r in js(folder/'SOURCE.json')['records']:
        k=r['record'];p=folder/(k+'_east_south.csv')
        assert sha(p)==r['converted_east_south_sha256']
        assert sha(folder/(k+'.V2A'))==r['source_sha256']
        raw[k]=readcsv(p.read_bytes());assert len(raw[k])==r['npts']
        proof[k]={'raw_v2a_sha256':r['source_sha256'],'east_south_sha256':sha(p),'fmin_Hz':r['fmin'],'fmax_Hz':r['fmax'],'scope':'archived converted engineering motion'}
    assert len(raw)==14 and all(np.isfinite(a).all() for a in raw.values())
    for row in csvrows(spec/'records.csv'):
        a=raw[row['eq']]
        expected=np.array([float(row['PGAx_m_s2']),float(row['PGAz_m_s2'])])
        assert np.max(abs(abs(a).max(0)-expected))<2e-8
    return raw,proof

angle=np.deg2rad(np.arange(180))
directions=np.array([np.cos(angle),np.sin(angle)])
def psa(a,t):
    if t==0:y=a
    else:
        w=2*np.pi/t;wd=w*np.sqrt(1-.05**2);p=-w*.05+1j*wd;z=p*DT
        b=DT*(np.expm1(z)-z)/(z*z);c=np.expm1(z)/p-b
        g=np.pad(a,((0,round(2*t/DT)),(0,0)))
        y=-lfilter([1],[1,-np.exp(z)],c*g[:-1]+b*g[1:],axis=0).imag*(w*w/wd)
    h=y[ConvexHull(y).vertices]
    q=abs(h@directions).max(axis=0)
    return np.array([q[0],q[90],np.median(q)])
def amps(name,a):
    # Each row is one time-value pair. No g multiplication or additional direction reversal.
    return ('*Amplitude, name='+name+', time=STEP TIME\n'+''.join(f'{i*DT:.3f}, {v:.16e}\n' for i,v in enumerate(a))).encode('ascii')
def target(t,sc):
    alpha={6:[.04,.12,.28],7:[.08,.23,.50],8:[.16,.45,.90]}[int(sc[1])]['FDR'.index(sc[2])]
    tg=.4 if sc[2]=='R' else .35
    q=np.minimum(t,6.)
    f=np.where(q<.1,.45+5.5*q,np.where(q<=tg,1.,np.where(q<=5*tg,(tg/np.maximum(q,.1))**.9,5**(-.9)-.02*(q-5*tg))))
    return 9.81*alpha*f*(6/np.maximum(t,6))**2
def main():
    out,method,current,specrepo=map(P,sys.argv[1:5])
    out.mkdir(parents=True,exist_ok=True)
    cur=current/'research/wind-tower/seismic-audit-20261222'
    spec=specrepo/'research/wind-tower/manuscript-history/2026-12-18-followup/spec'
    raw,proof=sources(method,cur,spec)
    table=csvrows(cur/'NINE_SCENARIOS_INPUTS.csv');sel=js(cur/'NINE_SCENARIOS_SELECTION.json')
    periods=np.array(sel['modal_periods_s']);assert len(periods)==10
    ref=csvrows(spec/'raw_spectra.csv')
    oldgrid=np.array(sorted({float(r['T_s']) for r in ref}))
    assert len(oldgrid)==83
    refdict={(r['eq'],float(r['T_s'])):np.array([float(r[k]) for k in ('PSA_X','PSA_Z','RotD50')]) for r in ref}
    specrows=[];spectra={}
    for key,a in raw.items():
        old=key.startswith('EQ')
        ts=np.unique(np.r_[oldgrid,periods]) if old else periods
        vals={float(t):psa(a,float(t)) for t in ts}
        spectra[key]=np.array([vals[float(t)] for t in periods])[:,2]
        if old:
            e=max(float(np.max(abs(vals[float(t)]-refdict[key,float(t)]))) for t in oldgrid)
            # Source V7 decimal rounding is not byte-identical to later K4 amplitude serialization.
            assert e<2e-7,(key,e)
            proof[key]['max_abs_diff_vs_83_K4_reference_spectra_mps2']=e
        for t in periods:
            v=vals[float(t)];specrows.append(dict(record=key,T_s=t,PSA_X_mps2=v[0],PSA_Z_mps2=v[1],RotD50_mps2=v[2]))
        print('verified spectra',key,proof[key].get('max_abs_diff_vs_83_K4_reference_spectra_mps2'),flush=True)
    write(out/'exact_modal_spectra.csv',specrows)
    grouped={sc:[r for r in table if r['scenario']==sc] for sc in sorted(sel['scenarios'])}
    assert len(table)==63 and all(len(v)==7 and len({r['event'] for r in v})==7 for v in grouped.values())
    members=[];scstats=[]
    for sc,rows in grouped.items():
        tar=target(periods,sc)
        s=sel['scenarios'][sc]
        assert np.max(abs(tar-np.array(s['target_mps2'])))<1e-10
        stack=[];p=out/(sc+'_seven_base_motions.zip')
        with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for row in rows:
                k=row['source_record_key'];factor=float(row['scale']);a=raw[k]*factor
                assert len(a)==int(row['npts']) and abs((len(a)-1)*DT-float(row['end_time_s']))<1e-8
                expected=np.array([float(row['adjusted_PGA_X_mps2']),float(row['adjusted_PGA_Z_mps2'])])
                pga=abs(a).max(0);assert np.max(abs(pga-expected))<2e-7,(sc,k,pga,expected)
                assert abs(factor-float(s['scales'][k]))<1e-12
                name=f"{sc}_{row['record_id']}"
                b=amps('PE_X',a[:,0])+amps('PE_Z',a[:,1])
                z.writestr(name+'.inc',b)
                # Verify parse-back from actual emitted amplitude data, not just in-memory scaling.
                v=np.column_stack([amp(b,n) for n in ('PE_X','PE_Z')])
                assert np.max(abs(v-a))<2e-14
                members.append(dict(scenario=sc,record_id=row['record_id'],source_record_key=k,event=row['event'],npts=len(a),dt_s=DT,end_time_s=(len(a)-1)*DT,scale=factor,PGA_X_mps2=float(pga[0]),PGA_Z_mps2=float(pga[1]),archive=p.name,member=name+'.inc',member_sha256=digest(b),orientation='X east, Z south; SI; STEP TIME'))
                stack.append(spectra[k]*factor)
        with zipfile.ZipFile(p) as z:assert z.testzip() is None and len(z.namelist())==7
        mean=np.mean(stack,axis=0);rat=100*mean/tar
        maxerr=float(np.max(abs(rat-100)))
        scstats.append(dict(scenario=sc,ten_period_max_abs_pct=maxerr,pass_20pct=maxerr<=20+1e-8,previous_max_pct=s['max_abs_pct'],ratios_pct=rat.tolist(),target_mps2=tar.tolist(),actual_mean_mps2=mean.tolist(),archive_sha256=sha(p)))
        print(sc,'max deviation',maxerr,'pass',maxerr<=20,flush=True)
    write(out/'63_input_manifest.csv',members)
    save(out/'exact_spectrum_summary.json',{'periods_s':periods.tolist(),'groups':scstats,'source_proof':proof,'scope':'direct 5% RotD50 with 2-period free decay; original frozen factors; representative target and ten periods, not design approval or new native structural solve'})
    # Independently replay the original BF8 matrix assembly and two integration algorithms.
    project=method/'research/wind-tower'
    sys.path.insert(0,str(project/'manuscript-history/2026-12-20-multispeed'))
    from bf8_pair import BF8,ROM,peaks,wind_data
    rom=project/'simplified-study/2026-12-03'
    for rel,h in ROM.items():assert sha(rom/rel)==h,(rel,sha(rom/rel),h)
    model=BF8(rom/'inputs')
    responses={};replay=[]
    for key,a in raw.items():
        f=-model.gamma@a.T
        y=model.solve(f,a);yi=model.solve(f,a,independent=True)
        err=float(np.max(abs(y-yi)/np.maximum(1,np.max(abs(y),axis=0))))
        assert err<1e-7,(key,err)
        responses[key]=y;replay.append(dict(record=key,relative_max_direct_vs_independent=err))
    windbase=current/'research/wind-tower/etm-transfer-20261223';wrep=js(windbase/'verified_reports.json')
    winds={}
    for r in wrep:
        speed=r['speed_mps'];p=windbase/f'raw_transfer_{speed}_mps.zip'
        assert sha(p)==r['raw_archive_sha256']
        with zipfile.ZipFile(p) as z:
            expected=r['transfer']['loads_sha256'];data=None
            for fn in z.namelist():
                if fn.endswith('.npz'):
                    b=z.read(fn)
                    if digest(b)==expected:data=b;break
            assert data is not None,(speed,'150-channel load digest not found')
        with np.load(io.BytesIO(data),allow_pickle=False) as q:
            values=wind_data(model.names,q['time_s'],q['values'],q['names'])
        w=model.solve(model.wind_force(values))
        winds[speed]=w
    # Fixed 30 s onset, compare common earthquake window; combined signed linear response.
    result=[];combo=[]
    for row in members:
        key=row['source_record_key'];scale=row['scale'];y=responses[key]*scale
        v,t,s=peaks(y)
        d=dict(scenario=row['scenario'],record_id=row['record_id'],source_record_key=key,scale=scale,top_displacement_peak_m=v[0],top_absolute_acceleration_peak_mps2=v[1],max_tendon_tensile_increment_MPa=v[2],peak_displacement_event_s=t[0]*DT,peak_acceleration_event_s=t[1]*DT,peak_tendon_event_s=t[2]*DT,controlling_tendon=s)
        result.append(d)
        for speed,w in winds.items():
            w=w[6000:6000+len(y)]
            assert len(w)==len(y)
            c=w+y
            vw,_,_=peaks(w);vc,tc,ss=peaks(c)
            combo.append(dict(scenario=row['scenario'],record_id=row['record_id'],speed_mps=speed,turbulence='1ETM',onset_s=30.,window_s=(len(y)-1)*DT,wind_top_U_peak_m=vw[0],pure_EQ_top_U_peak_m=v[0],combined_top_U_peak_m=vc[0],wind_top_A_peak_mps2=vw[1],pure_EQ_top_A_peak_mps2=v[1],combined_top_A_peak_mps2=vc[1],wind_max_PT_increment_MPa=vw[2],pure_EQ_max_PT_increment_MPa=v[2],combined_max_PT_increment_MPa=vc[2],combined_peak_U_time_s=30+tc[0]*DT,combined_peak_A_time_s=30+tc[1]*DT,combined_peak_PT_time_s=30+tc[2]*DT,controlling_tendon=ss))
    assert len(result)==63 and len(combo)==126
    write(out/'BF8_63_pure_earthquake.csv',result);write(out/'BF8_126_ETM_combined_screen.csv',combo);write(out/'BF8_independent_algorithm_check.csv',replay)
    groups=[]
    for sc in sorted(grouped):
        rows=[r for r in result if r['scenario']==sc]
        z=dict(scenario=sc)
        for k in ('top_displacement_peak_m','top_absolute_acceleration_peak_mps2','max_tendon_tensile_increment_MPa'):
            z[k+'_mean']=float(np.mean([r[k] for r in rows]));top=max(rows,key=lambda r:r[k]);z[k+'_max']=top[k];z[k+'_controller']=top['record_id']
        groups.append(z)
    write(out/'BF8_nine_scenarios_summary.csv',groups)
    fig,axes=plt.subplots(3,1,figsize=(10,9),layout='constrained')
    for ax,k,label in zip(axes,['top_displacement_peak_m','top_absolute_acceleration_peak_mps2','max_tendon_tensile_increment_MPa'],['Top relative displacement (m)','Top absolute acceleration (m/s²)','Tendon tensile stress increment (MPa)']):
        ax.bar([r['scenario'] for r in groups],[r[k+'_mean'] for r in groups],label='Seven-record mean')
        ax.plot([r['scenario'] for r in groups],[r[k+'_max'] for r in groups],'o-',label='Seven-record maximum')
        ax.set_ylabel(label);ax.grid(axis='y',alpha=.2);ax.legend()
    fig.suptitle('BF8 30-mode linear screening, 1% modal damping; not native Abaqus')
    fig.savefig(out/'BF8_nine_scenarios.png',dpi=180)
    fig,ax=plt.subplots(figsize=(10,5),layout='constrained')
    for r in scstats:ax.plot(periods,r['ratios_pct'],'o-',label=r['scenario'])
    ax.axhspan(80,120,alpha=.1);ax.axhline(100,color='k',lw=.5);ax.set_xscale('log');ax.set_xlabel('Modal period (s)');ax.set_ylabel('Seven-record mean / target (%)');ax.legend(ncol=3);ax.grid(alpha=.2)
    fig.savefig(out/'nine_exact_modal_spectra.png',dpi=180)
    save(out/'completion.json',{'input_candidates':63,'direct_spectrum_groups':len(scstats),'groups_passing_frozen_criterion':sum(r['pass_20pct'] for r in scstats),'BF8_pure_screens':63,'BF8_combined_screens':126,'BF8_structural_modal_damping':.01,'target_spectrum_damping':.05,'BF8_source_model_unchanged':True,'Abaqus_native_runs':0,'OpenFAST_new_runs':0,'scope':'Frozen 63 candidates and 126 new representative linear combinations with existing 15/24 ETM, not native FE, not local damage or collapse prediction. Only one selected native pilot previously authorized. Spectral selection checks and BF8 demands are separate.'})
if __name__=='__main__':main()
