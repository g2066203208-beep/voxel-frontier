"""Run with Python 3 and NumPy, passing the root of restored FE21 post directories.
Check every history against GitHub manifests. No solver or ODB modification.
"""
from pathlib import Path
import csv,json,hashlib,sys
import numpy as np
out=Path(__file__).resolve().parent
n=out.parents[2]
raw=Path(sys.argv[1])
read=lambda f:json.loads(f.read_bytes())
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def dump(name,arr):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(arr[0]),lineterminator='\n')
        w.writeheader();w.writerows(arr)
def site(i):return str(i//8+1)+'/IP'+str(i%8+1)
def scalar(v):
    a,b,c,d,e,f=np.moveaxis(v,-1,0)
    return np.sqrt(0.5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(d*d+e*e+f*f))
def dev(t):
    z=t.copy()
    z[...,:3]-=z[...,:3].mean(axis=-1,keepdims=True)
    z[...,:3]*=np.sqrt(1.5)
    z[...,3:]*=np.sqrt(3.)
    return z
def dot(u,v):return np.einsum('ijk,ijk->ij',u,v)
def path(group,mm):
    candidates=[raw/(group+('120' if mm==120 else ''))/'post',raw/(group+str(mm)),raw/(group+str(mm))/'post']
    return next(p for p in candidates if (p/'gravity.npz').exists())
def load(group,mm,f):
    file=path(group,mm)/f
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    key=group+str(mm)
    assert digest==read(n/'native'/key/'history.json')['contents_sha256'][f],(key,f)
    audit['files'][key+'/'+f]=digest
    with np.load(file,allow_pickle=False) as q:return {k:q[k] for k in q.files}
def hist(group,mm,case):
    h=load(group,mm,case+'_hist.npz')
    z=load(group,mm,case+'_points.npz')
    lead=0 if case=='E07' else 600
    tick=np.r_[np.arange(4980+lead)*.05,248.995+lead/20.]
    assert np.max(abs(h['t']-tick))<2e-5
    ix=np.r_[np.arange(0,len(tick)-1,20),len(tick)-1]
    assert np.array_equal(h['ip_index'],ids) and np.array_equal(z['probes'],ids)
    assert np.array_equal(h['s0'],initial)
    d=float(np.max(abs(h['ds'][:,ix].transpose(1,0,2)-z['ds'])))
    assert d<1e-5,(case,d)
    audit['history_field_difference_MPa'][str(mm)+case]=d
    return h['ds'][:,lead:,:]
rr=n/'rated/results'
base={(int(q['mm']),q['case']):q for q in rows(rr/'five_speed.csv')+rows(rr/'peaks.csv')}
audit=dict(files={},history_field_difference_MPa={},reconstruction=[],peak_check=[],direct_check_MPa=0.)
tech=[];runs=[];detail=[];screens=[];dense={}
winds={'09':9.343881,'11':11.4,'15':15.,'19':19.20214,'24':24.}
D=400
N=4980-D
def sampling(mm,case,s):
    # Compare identical IDs for all temporal resolutions. No uneven final step.
    value=scalar(s)
    i,j=np.unravel_index(value.argmax(),value.shape)
    ref=base[mm,case]
    shift=0 if case=='E07' else 30
    diff=abs(float(value[i,j])-float(ref['selected_MPa']))
    audit['peak_check'].append(dict(mm=mm,case=case,difference_MPa=diff))
    assert diff<1e-6 and site(ids[i])==ref['selected_site']
    assert abs(float(ref['selected_t_s'])-(shift+j/20))<2.e-5 and j<4980
    dense[mm,case]=float(value.max())
    for stride in (1,2,4,5,10,20):
        for off in range(stride):
            v=value[:,off:4980:stride]
            i,j=np.unravel_index(v.argmax(),v.shape)
            mx=float(v[i,j])
            tech.append(dict(mm=mm,case=case,dt_s=stride/20,start_offset_s=off/20,
                             samples=v.shape[1],peak_MPa=mx,peak_t_s=shift+(off+stride*j)/20,
                             site=site(ids[i]),lost_pct=100*(1-mx/dense[mm,case])))
for mm in (100,120):
    g=load('A',mm,'gravity.npz')
    ids=load('A',mm,'E07_hist.npz')['ip_index']
    assert np.array_equal(ids.reshape(-1,8)//8+1,np.repeat([[4849],[4992],[6082],[6114],[6546],[6756]],8,axis=1))
    assert len(set(ids))==48
    initial=g['FLANGE_SOLID-1'][ids]
    q=hist('A',mm,'E07')
    sampling(mm,'E07',initial[:,None]+q)
    e=dev(q[:,:N])
    esq=dot(e,e)
    for tag,v in winds.items():
        group={'09':'A','11':'R','15':'B','19':'A','24':'B'}[tag]
        c=hist(group,mm,'C'+tag)
        if tag=='11':
            k=read(n/'rated'/(str(mm)+'_model.json'))['ratio']
            f=hist(group,mm,'F11')
            w=(f-k*c)/(1-k)
        else:w=hist(group,mm,'W'+tag)
        u=initial[:,None]+w
        sampling(mm,'W'+tag,u)
        sampling(mm,'C'+tag,initial[:,None]+c)
        error=float(np.max(abs(w+q-c)))
        vmerror=float(np.max(abs(scalar(u+q)-scalar(initial[:,None]+c))))
        assert error<2e-5 and vmerror<4e-5,(mm,tag,error,vmerror)
        audit['reconstruction'].append(dict(mm=mm,wind_mps=v,component_MPa=error,vm_MPa=vmerror))
        b=dev(u)
        bsq=dot(b,b)
        for offset in range(D+1):
            # Relative earthquake time stays fixed. Move the matching wind slice.
            bw=b[:,offset:offset+N]
            sq=bsq[:,offset:offset+N]+esq+2*dot(bw,e)
            i,j=np.unravel_index(sq.argmax(),sq.shape)
            mx=float(np.sqrt(sq[i,j]))
            if offset%50==0:
                direct=scalar(u[:,offset:offset+N]+q[:,:N])
                err=float(np.max(abs(direct-np.sqrt(sq))))
                assert err<1e-8 and direct.argmax()==sq.argmax()
                audit['direct_check_MPa']=max(err,audit['direct_check_MPa'])
            cross=float(2*(bw[i,j]@e[i,j]))
            assert abs(mx-float(scalar(u[i,offset+j]+q[i,j])))<1e-9
            if offset==0:
                assert abs(mx-dense[mm,'C'+tag])<4e-5
            runs.append(dict(case='C'+tag,wind_mps=v,mm=mm,onset_s=30+offset/20,
                             peak_MPa=mx,site=site(ids[i]),t_wind_s=30+(offset+j)/20,
                             t_quake_s=j/20,base_wind_sq_MPa2=float(bsq[i,offset+j]),
                             quake_sq_MPa2=float(esq[i,j]),cross_MPa2=cross,
                             ratio=mx/(315. if mm==100 else 295.)))
        print(mm,tag,flush=True)
assert len(runs)==4010
for tag,v in winds.items():
    case='C'+tag
    lo,hi=([r for r in runs if r['case']==case and r['mm']==m] for m in (100,120))
    for x,y in zip(lo,hi):
        assert x['onset_s']==y['onset_s']
        detail.append(dict(case=case,wind_mps=v,onset_s=x['onset_s'],original_MPa=x['peak_MPa'],
                     IR120_MPa=y['peak_MPa'],decline_pct=100*(1-y['peak_MPa']/x['peak_MPa']),
                     ratio_change=y['ratio']-x['ratio'],original_site=x['site'],IR120_site=y['site']))
    for step in (20,10,5,2,1):
        dd=[r for r in detail if r['case']==case][::step]
        for mm,series in ((100,lo),(120,hi)):
            trial=series[::step]
            a=min(trial,key=lambda r:r['peak_MPa'])
            b=max(trial,key=lambda r:r['peak_MPa'])
            screens.append(dict(case=case,mm=mm,onset_spacing_s=step/20,offsets=len(trial),
                    baseline_MPa=trial[0]['peak_MPa'],min_MPa=a['peak_MPa'],min_onset_s=a['onset_s'],
                    max_MPa=b['peak_MPa'],max_onset_s=b['onset_s'],max_vs_base_pct=100*(b['peak_MPa']/trial[0]['peak_MPa']-1),
                    decline_min_pct=min(x['decline_pct'] for x in dd),decline_max_pct=max(x['decline_pct'] for x in dd),
                    ratio_change_min=min(x['ratio_change'] for x in dd),ratio_change_max=max(x['ratio_change'] for x in dd),
                    ratio_lower_count=sum(x['ratio_change']<0 for x in dd)))
dump('sampling',tech);dump('onset',runs);dump('paired',detail);dump('grid',screens)
(out/'history_checks.json').write_text(json.dumps(audit,indent=2)+'\n','utf8')
