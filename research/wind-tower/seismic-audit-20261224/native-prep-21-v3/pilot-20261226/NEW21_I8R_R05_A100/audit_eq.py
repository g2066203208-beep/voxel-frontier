"""Check pilot outputs from files and native joint tensor readback, without modifying an ODB."""
from pathlib import Path as P
import numpy as np, csv, re, json, zipfile, hashlib
from wind_read import fsha,vm
assert __debug__
v=P('verified')
job=json.load(open('job.json'))
s=json.load(open(v/'summary.json'))
key=job['case_id']+'_'+job['model']
assert P.cwd().name==key=='NEW21_I8R_R05_A100'
assert s['source_deck_sha256']==job['deck_sha256']==fsha('run.inp')
assert not P('run.lck').exists() and P('run.odb').stat().st_size>0
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in P('run.sta').read_text()
assert 'Abaqus JOB run COMPLETED' in P('solve_console.log').read_text()
assert s['status']=='EXTRACTED' and s['missing_RF_frames']==s['missing_strain_frames']==0
assert (s['ring_count'],s['reference_cut_count'],s['region_count'],s['field_frames'],s['RNA']['samples'])==(72,143,37,601,30000)
assert len(s['initial']['modal_frequencies_Hz'])==30 and abs(s['field_last_s']-149.995)<1e-4
def load(f):
    return np.loadtxt(f,skiprows=1,delimiter=',')
ag=load('base_motion.csv')
rna=load(v/'RNA_reference.csv')
assert rna.shape==(30000,11) and np.isfinite(rna).all()
assert np.allclose(rna[:,0],ag[:,0],rtol=0,atol=1.6e-5)
g=np.column_stack([np.interp(rna[:,0],ag[:,0],ag[:,i]) for i in (1,2)])
assert np.allclose(g,rna[:,5:7],rtol=0,atol=2e-5)
assert np.allclose(rna[:,7:9],rna[:,3:5]+rna[:,5:7],rtol=1e-8,atol=5e-8)
assert np.allclose(rna[:,9],np.hypot(rna[:,1],rna[:,2]),rtol=1e-8)
assert np.allclose(rna[:,10],np.hypot(rna[:,7],rna[:,8]),rtol=1e-8)
assert abs(rna[:,9].max()-s['RNA']['U_peak_m'])<1e-6 and abs(rna[:,10].max()-s['RNA']['A_peak_mps2'])<1e-6
pt=load(v/'PT_stress_frames.csv')
assert pt.shape==(601,7) and np.isfinite(pt).all()
t=pt[:,1]
assert np.allclose(t,np.r_[np.arange(600)*.25,149.995],atol=2e-5,rtol=0)
counts={}
for name,m in dict(section_resultants=143,ring_history=72,joint_ring_differences=2,base_reactions=3,region_stress_frames=36,PT_stress_frames=1).items():
    with open(v/(name+'.csv'),newline='') as fh:
        h=csv.reader(fh); header=next(h); keys=set(); count=0
        for i,row in enumerate(h):
            k=int(row[0])
            assert len(row)==len(header) and k==i//m and abs(float(row[1])-t[k])<1e-6
            if not i%m: keys=set()
            if m>1: assert row[2] not in keys; keys.add(row[2])
            if name=='region_stress_frames' and row[2]=='FLANGE_SOLID': assert row[-1]==''
            assert all(np.isfinite(float(x)) for x in row[{'section_resultants':4,'PT_stress_frames':2}.get(name,3):] if x!='')
            count+=1
        assert count==601*m
        counts[name]=count
def peak(a,ts):
    i=int(np.argmax(a))
    return dict(value=float(a[i]),time_s=float(ts[i]))
with open(v/'base_reactions.csv') as f:
    base=list(csv.DictReader(f))
b=np.array([[float(r['delta_'+x]) for x in ['Fx_N','Fy_N','Fz_N','Mx_Nm','My_Nm','Mz_Nm']] for r in base]).reshape(-1,3,6)
assert all(r['support_group']=='ALL' for r in base[2::3])
assert np.allclose(b[:,0]+b[:,1],b[:,2])
shear=peak(np.hypot(b[:,2,0],b[:,2,2])/1e6,t)
moment=peak(np.hypot(b[:,2,3],b[:,2,5])/1e6,t)
jdir=P('joint_v1')
joint=json.load(open(jdir/'receipt.json'))
assert joint['deck']==job['deck_sha256'] and len(joint['checks'])==5
for f,h in joint['files'].items(): assert fsha(jdir/f)==h
with np.load(v/'extra.npz',allow_pickle=False) as x, np.load(jdir/'joint.npz',allow_pickle=False) as y:
    assert x['total_kN'].shape==(601,36) and np.allclose(pt[:,-1],x['total_kN'].sum(1)/1000)
    assert np.allclose(x['time_s'],t)
    hist=x['history_raw_Pa']/1e6
    th=x['stress_time_s']
    assert hist.shape==(48,len(th),6) and np.isfinite(hist).all()
    assert len(th)==3001 and np.allclose(th,np.r_[np.arange(3000)*.05,149.995],rtol=0,atol=2e-5)
    assert list(x['components'])==['S11','S22','S33','S12','S13','S23']
    loc=[tuple(map(int,re.search(r'FLANGE_SOLID-1\.(\d+).*?Point (\d+)',str(name),re.I).groups())) for name in x['history_region']]
    assert len(set(loc))==48
    el={int(e):i for i,e in enumerate(y['FLANGE_SOLID_element'])}
    ii=np.array([el[e] for e,_ in loc]);jj=np.array([ip-1 for _,ip in loc])
    assert np.all((jj>=0)&(jj<8))
    idx=np.array([np.argmin(abs(th-tm)) for tm in t])
    assert np.max(abs(th[idx]-t))<1e-5 and len(set(idx))==len(t)
    grav=y['FLANGE_SOLID_gravity_S_MPa'][ii,jj]
    delta=y['FLANGE_SOLID_delta_S_MPa'][:,ii,jj]
    delta_hist=hist[:,idx[y['frame']],:].transpose(1,0,2)
    err=float(abs(delta_hist-delta).max())
    assert np.allclose(delta_hist,delta,rtol=1e-5,atol=1e-4),err
    val=vm(grav[:,None,:]+hist)
    fine=val.max(1);coarse=val[:,idx].max(1)
    gap=100*(fine-coarse)/fine
    out=[]
    for k,(e,ip) in enumerate(loc):
        out.append([e,ip,*grav[k].tolist(),fine[k],th[val[k].argmax()],coarse[k],t[val[k,idx].argmax()],gap[k]])
    with open('plate_sampling.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['element','ip',*['gravity_'+a+'_MPa' for a in x['components']],'VM_005s_MPa','time_005s_s','VM_025s_MPa','time_025s_s','gap_pct']);w.writerows(out)
    samp=dict(history_frames=len(th),selected_IP=48,shared_frames=len(idx),max_abs_tensor_difference_MPa_at_joint_events=err,
              total_VM_peak_MPa_at_0p05s=peak(val.max(0),th),total_VM_peak_MPa_at_0p25s=peak(val[:,idx].max(0),t),
              selected_48_envelope_gap_pct=float(100*(fine.max()-coarse.max())/fine.max()),worst_individual_gap_pct=float(gap.max()),
              worst_individual_element_ip=loc[int(gap.argmax())],limit='Same 48 points, full frequency compared with shared field instants only. Not a bound on other points or on continuous-time peaks.')
info=dict(case=key,analysis='single linear modal research pilot, not code approval',input_sha256=job['source_input_sha256'],
          inp_sha256=job['deck_sha256'],odb_sha256=fsha('run.odb'),odb_retained=True,solver='Abaqus 2025',time_s=job['duration_s'],
          field_frames=len(t),counts=counts,rna=s['RNA'],sampled_base_horizontal_delta_shear_MN=shear,sampled_base_horizontal_delta_moment_MNm=moment,
          flange_sampling=samp,critical_fields=joint['checks'],joint_file_sha256=fsha(key+'_joint.zip'),note='Stress = gravity tensor + modal increment once. No linear exceedance interpreted as cracking, yielding, or contact opening.')
P('pilot_results.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')
print(json.dumps(info,indent=2))

