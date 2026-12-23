"""Endpoint-aligned comparisons. Never combine scalar peaks as a load or a response."""
import numpy as np, hashlib,json,csv,sys,re
from pathlib import Path as P
root=P(__file__).resolve().parents[1]
def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0].keys()),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def dump(path,x):path.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf8')
def mises(s):
    a,b,c,u,v,w=np.moveaxis(s,-1,0)
    return np.sqrt(.5*((a-b)**2+(b-c)**2+(c-a)**2)+3*(u*u+v*v+w*w))
def site(i):return '%d/IP%d'%(i//8+1,i%8+1)
def maxpair(q,t):
    i=int(np.argmax(q));return float(q[i]),float(t[i])
def series(x):return list(csv.DictReader(x.open(encoding='utf8')))
def num(rows,k):return np.array([float(r[k])for r in rows])
def store(out,tag,phase,stresses):
    output=dict(thickness_mm=tag,phase_s=phase)
    for k,v in stresses.items():output[k]=v
    out.append(output)
def err(e,r):
    return dict(absolute=float(np.max(abs(e))),relative=float(np.max(abs(e))/np.max(abs(r))))
def compare(a,group):
    out=root/('results'+group);out.mkdir(exist_ok=True)
    acc=np.loadtxt(root/'seismic/I7R_EQ07.csv',delimiter=',',skiprows=1)
    assert len(acc)==49800
    spectra={};F={};R={};L={};A={};validation={}
    control=[];samples=[];modes=[];peaks=[];radial=[]
    cases=['E07','W19','C19','W09','C09'] if group=='A' else ['E07','W15','C15','W24','C24']
    for t in (100,120):
        wd=a/(group+('120' if t==120 else ''))
        rec=wd/'post'
        info=json.loads((rec/'initial.json').read_text())
        ref=[.14917,.14969,.52572,.57454] if t==100 else [.14916,.14967,.52572,.57451]
        assert max(abs(np.asarray(info['modes_Hz'][:4])-ref))<.00001
        assert abs(info['PT_MN']-(48.90069682 if t==100 else 49.00802114))<.0001
        assert abs(info['PEEQ']-(.00152137352 if t==100 else .00098129374))<1.e-7
        validation[str(t)]=info
        for i,hz in enumerate(info['modes_Hz']):modes.append(dict(thickness_mm=t,mode=i+1,Hz=hz,period_s=1/hz))
        s0=np.load(rec/'gravity.npz')['FLANGE_SOLID-1']
        for key in cases:
            iseq=key=='E07'
            src=a/('A'+('120' if t==120 else ''))/'post' if iseq else rec
            step=src/(key+'_reference.npz')
            z=np.load(step);time=z['t'];rel=z['rel']
            R[t,key]=rel
            off=0 if iseq else 6000
            assert len(time)==off+len(acc) and abs(time[-1]-(248.995+off*.005))<2e-5
            assert np.max(abs(time[off:]-off*.005-acc[:,0]))<2e-5
            acc_abs=rel[off:,2:].copy()
            if key[0]!='W':acc_abs+=acc[:,1:]
            us=np.linalg.norm(rel[off:,:2],axis=1)
            ac=np.linalg.norm(acc_abs,axis=1)
            recs=series(src/(key+'_frames.csv'))
            frame=np.round(num(recs,'t_s'),3);ix=frame>=off*.005
            phase=np.round(frame[ix]-off*.005,3)
            assert len(phase)==250 and np.allclose(phase,np.r_[np.arange(249),248.995],rtol=0,atol=.0001)
            frm=[r for r,m in zip(recs,ix)if m]
            F[t,key]=frm
            points=np.load(src/(key+'_points.npz'))
            table=points['top'][ix];tr=points['ds'][ix]
            assert np.max(abs(s0[table[:,1].astype(int)]-table[:,2:8]))<1.e-4
            vm=mises(table[:,2:8]+table[:,8:])
            assert np.max(abs(vm-num(frm,'plate_MPa')))<1e-6
            hy=np.load(src/(key+'_hist.npz'))
            assert np.array_equal(hy['ip_index'],points['probes'])
            assert np.max(abs(s0[hy['ip_index']]-hy['s0']))<1e-4
            hs=hy['ds'];L[t,key]=hs;tt=hy['t']
            assert np.max(abs(hs[:,0,:]))<1.e-4
            loc=np.rint(tt*200).astype(int)
            assert len(np.unique(loc))==len(loc) and len(tt)>4900
            sel=loc>=off
            iv=np.searchsorted(loc,np.rint(frame[ix]*200).astype(int))
            assert np.all(abs(tt[iv]-frame[ix])<.00002)
            history_error=float(np.max(abs(hs[:,iv].transpose(1,0,2)-tr)))
            assert history_error<.002,history_error
            vals=mises(hs[:,sel]+hy['s0'][:,None])
            A[t,key]=vals
            d=dict(mm=t,case=key,reference_samples=len(us),plate_fields=len(frm),selected_times=int(sel.sum()),matched_maxdiff_MPa=history_error)
            d['U_m'],d['U_t_s']=maxpair(us,time[off:]);d['Aa_m_s2'],d['Aa_t_s']=maxpair(ac,time[off:])
            for area in ['plate','anchor','outer','bore']:
                col=area+'_MPa'
                v=num(frm,col)
                i=int(v.argmax());d[col]=v[i];d[area+'_t_s']=frm[i]['t_s'];d[area+'_site']=frm[i][area+'_site'];d[area+'_r_m']=frm[i][area+'_r_m']
            for name in ['c31_Smax_MPa','s01_vm_MPa','pt_dS11_max_MPa']:d[name]=num(frm,name).max()
            d['c31_Smin_MPa']=num(frm,'c31_Smin_MPa').min()
            i,j=np.unravel_index(vals.argmax(),vals.shape)
            d['selected_MPa']=vals[i,j];d['selected_site']=site(hy['ip_index'][i]);d['selected_t_s']=tt[sel][j]
            d['plate_ratio']=d['plate_MPa']/(315. if t==100 else 295.)
            d['over_nominal_frames']=int(sum(vm>(315 if t==100 else 295)))
            peaks.append(d)
            for i,pr in enumerate(hy['ip_index']):
                row=dict(mm=t,case=key,site=site(pr),gravity_vm_MPa=float(mises(hy['s0'][i])),peak_vm_MPa=float(vals[i].max()),peak_t_s=float(tt[sel][vals[i].argmax()]),same_ip_field_max_MPa=float(mises(tr[:,i]+hy['s0'][i]).max()))
                samples.append(row)
            for i,row in enumerate(frm):
                control.append(dict(mm=t,case=key,phase_s=phase[i],t_s=frame[ix][i],site=site(int(table[i,1])),**{q+name:table[i,l*6+2+j]for l,q in enumerate(['gravity_','delta_'])for j,name in enumerate(['S11','S22','S33','S12','S13','S23'])},vm_MPa=vm[i]))
            save(out/('%d_%s_fields.csv'%(t,key)),recs)
        for code in [k[1:] for k in cases if k.startswith('C')]:
            u=R[t,'C'+code];v=R[t,'W'+code];q=R[t,'E07']
            first=6000
            assert len(u)==len(v)==len(q)+first
            val=dict(pre_U_m=float(abs(u[:first,:2]-v[:first,:2]).max()),pre_A_ms2=float(abs(u[:first,2:]-v[:first,2:]).max()))
            val['U']=err(u[first:,:2]-v[first:,:2]-q[:,:2],u[first:,:2])
            val['Arel']=err(u[first:,2:]-v[first:,2:]-q[:,2:],u[first:,2:])
            u=L[t,'C'+code];v=L[t,'W'+code];q=L[t,'E07']
            val['pre_S_MPa']=float(abs(u[:,:600]-v[:,:600]).max())
            val['S']=err(u[:,600:]-v[:,600:]-q,u[:,600:])
            validation[str(t)+'_'+code]=val
    pairs=[]
    for key in cases:
        x,y=[next(r for r in peaks if r['mm']==m and r['case']==key)for m in (100,120)]
        entry=dict(case=key,**{f:100*(y[f]/x[f]-1)for f in ['plate_MPa','anchor_MPa','outer_MPa','plate_ratio','selected_MPa','U_m','Aa_m_s2','s01_vm_MPa']})
        x,y=F[100,key],F[120,key]
        entry['plate_lower_n']=int(np.sum(num(y,'plate_MPa')<num(x,'plate_MPa')))
        entry['ratio_lower_n']=int(np.sum(num(y,'plate_MPa')/295<num(x,'plate_MPa')/315))
        pairs.append(entry)
    save(out/'peaks.csv',peaks);save(out/'change_pct.csv',pairs);save(out/'modal.csv',modes)
    save(out/'controlling_tensors.csv',control);save(out/'probes.csv',samples)
    dump(out/'checks.json',validation)
    for row in peaks:print(row['mm'],row['case'],*(round(float(row[k]),5)for k in ('U_m','Aa_m_s2','plate_MPa','plate_ratio','outer_MPa','selected_MPa')),row['plate_site'],row['selected_site'])
    print({k:v for k,v in validation.items() if '_' in k})
if __name__=='__main__':compare(P(sys.argv[1]),sys.argv[2])
