"""Confirm restricted-domain counterexamples by rotating the physical inputs first.
Read the published modal matrices and native pulse outputs, without the angle search.
For the 5% SDOF oscillators, integrate the underdamped kernel by Gaussian quadrature.
"""
from restricted import *
from spectrum import readv34,readg,loadrec
import collections
def checks(data):
    missed=sorted([r for r in data if r['model']=='A90'and r['method']=='frequency' and r['missed']=='1'],key=lambda r:-float(r['peak_lo_pct']))
    if not missed:raise RuntimeError("no missed case")
    # Include the exact maximizer of the lower bound and all integer degrees in
    # its connected interval, not just a hand-picked point at a boundary.
    worst=missed[0];theta=float(worst['theta_peak']);m=interval_map()[worst['scenario']]
    l,r=next(np.rad2deg(u)for u in m if u[0]-1e-12<=np.deg2rad(theta)<=u[1]+1.e-12)
    chosen=collections.defaultdict(set)
    for entry in missed:chosen[entry['key']].add(float(entry['theta_peak']))
    chosen[worst['key']].update(float(i)for i in range(math.ceil(l),math.floor(r)+1))
    for key in chosen:chosen[key].update([0.,90.,180.,270.])
    return chosen,worst
def verify_spectra(chosen):
    spec,Ts=readv34()
    cfg=readg()
    grouped=collections.defaultdict(set)
    for key,theta in chosen.items():grouped['I'+key.split('_')[-1][:2]].update(theta)
    # This recurrence uses no expm, lfilter or support polygons from spectrum.py.
    w=2*np.pi/np.array([Ts[j]for j in sorted(Ts)])
    dt=.005;q=.05*w;z=np.sqrt(w**2-q**2)
    cs=np.exp(-q*dt)*np.cos(z*dt);sn=np.exp(-q*dt)*np.sin(z*dt)/z
    F=np.array([[cs+q*sn,sn],[-w*w*sn,cs-q*sn]])
    a,u=np.polynomial.legendre.leggauss(10)
    t=((a+1)*dt/2)[:,None];c=u[:,None]*dt/2
    sa=np.exp(-q*t)*np.sin(z*t)/z
    kernel=-np.stack((sa,np.exp(-q*t)*np.cos(z*t)-q*sa),axis=0)
    p=(c*t/dt*kernel).sum(1);b=(c*(1-t/dt)*kernel).sum(1)
    # For each channel obtain a causal two-pole response recurrence. Rotate
    # the original accelerations first. Avoid the numerical filter of spectrum.py.
    readings=[];res={}
    for sc,theta in sorted(grouped.items()):
        angles=sorted(theta)
        v=np.deg2rad(angles);R=np.stack([np.column_stack((np.cos(v),-np.sin(v))),np.column_stack((np.sin(v),np.cos(v)))],axis=1)
        pairs=sorted(k for k in cfg if 'I'+k[:2]==sc)
        targets=np.array([float(next(iter(spec[sc][j].values()))['target']) for j in sorted(Ts)])
        assert len(pairs)==7
        G=[loadrec(cfg[k]) for k in pairs]
        lengths=np.array([g.shape[1] for g in G])
        # Stack each time step. Use the active mask to truncate *each* record
        # at its own end (no free vibration is appended).
        raw=np.zeros((7,2,max(lengths)))
        for i,g in enumerate(G):raw[i,:,:lengths[i]]=g
        g=np.einsum('sij,rjn->nris',R,raw).reshape(len(raw[0,0]),-1,1)
        U=np.zeros((g.shape[1],len(Ts)));V=np.zeros_like(U);mx=np.zeros_like(U)
        for n in range(1,len(g)):
            U,V=(F[0,0]*U+F[0,1]*V+p[0]*g[n-1]+b[0]*g[n],
                 F[1,0]*U+F[1,1]*V+p[1]*g[n-1]+b[1]*g[n])
            nact=(lengths>n).repeat(2*len(angles))
            np.maximum(mx,abs(U),out=mx,where=nact[:,None])
        S=mx.reshape(7,2,len(angles),-1)*w**2
        means=S.mean(0);dev=(means/targets-1.)*100
        for j,t in enumerate(angles):
            high=np.max(abs(dev[:,j]));res[sc,t]=high
            for ax,letter in enumerate('XZ'):
                for m,mode in enumerate(sorted(Ts)):
                    readings.append(dict(scenario=sc,theta=t,axis=letter,mode=mode,T_s=Ts[mode],target=targets[m],
                        **{key[1:]:S[i,ax,j,m]for i,key in enumerate(pairs)},mean=means[ax,j,m],signed_pct=dev[ax,j,m],max_abs_pct=high))
            assert high<=20+1e-7,(sc,t,high)
        print('checked',sc,len(angles),'angles',flush=True)
    # Expand the two suite-dependent prefixes F01/D01 into the same local ranks.
    out=[]
    for r in readings:
        o={k:v for k,v in r.items() if k not in [r['scenario'][-1]+f'{i:02}' for i in range(1,8)]}
        o.update({'pair'+str(i):r[r['scenario'][-1]+f'{i:02}']for i in range(1,8)})
        out.append(o)
    save('recheck_spectra.csv',out)
    return res
def verify_times(chosen,worst,dev,tab):
    cfg=readg();model='A90'
    h=[np.load(model+'_extract/'+ax+'_GU.npy',mmap_mode='r') for ax in ('PX','PZ')]
    A=rows(here.parent.parent/'A90_modes.csv')
    mat=np.array([[float(r['M1']),float(r['M2'])]for r in A])
    index=[np.flatnonzero(mask)for mask in native.sets(model)]
    mnames=['ref90',*native.rules]
    ref={(r['key'],r['method']):r for r in tab if r['model']==model}
    peakrows=[];summary=[];lines=[]
    for key,w,a,b in native.loops(model,set(chosen),check=True):
        wind,shift,rec=key.split('_');start=int(shift);sc='I'+rec[:2]
        g=loadrec(cfg[rec])
        ws=np.load('AW90_extract/'+wind+'_GU.npy',mmap_mode='r')[:,start*200:start*200+g.shape[1]]
        Qw=np.load('AW_to_A.npy')@ws.astype(float)
        r=ref[key,'frequency'];errs=[]
        for t in sorted(chosen[key]):
            theta=math.radians(t);c=math.cos(theta);s=math.sin(theta)
            gr=np.array([[c,-s],[s,c]])@g
            assert np.max(abs(np.hypot(*gr)-np.hypot(*g)))<1e-11
            Qg=native.src.seismic(h,gr)
            q=Qg+Qw
            Y=np.array([mat[ix].T@q[ix]for ix in index])
            basis=w+a*c+b*s
            diff=np.max(abs(Y-basis))
            M=np.linalg.norm(Y,axis=1);I=M.argmax(1);peak=M.max(1)
            assert diff<1e-8 and np.all(np.linalg.norm(basis,axis=1).argmax(1)==I)
            gaps=(1-peak/peak[0])*100.
            if t in (0.,90.,180.,270.):errs.append(abs(gaps[1]))
            if abs(t-float(r['theta_peak']))<1e-8:
                assert abs(gaps[1]-float(r['signed_pct']))<1.e-8 and abs(gaps[1])>1.
                assert abs(start+I[0]*.005-float(r['t90_s']))<1.e-7 and abs(start+I[1]*.005-float(r['t39_s']))<1.e-7
            n=Y[0,:,I[0]]/peak[0]
            removed=np.setdiff1d(np.arange(90),index[1])
            wm=(mat[removed]@n)*Qw[removed,I[0]];gm=(mat[removed]@n)*Qg[removed,I[0]]
            direct=M[1,I[0]]-Y[1,:,I[0]]@n;time=peak[1]-M[1,I[0]]
            assert abs(wm.sum()+gm.sum()-direct-time-peak[0]+peak[1])<1.e-9
            peakrows.append(dict(key=key,theta=t,max_spectrum_pct=dev[sc,t],M90=peak[0],M39=peak[1],
              t90=start+I[0]*.005,t39=start+I[1]*.005,freq_abs_pct=abs(gaps[1]),mass_abs_pct=abs(gaps[2]),section_abs_pct=abs(gaps[3]),
              max_direct_difference_MNm=diff,wind_proj=wm.sum(),quake_proj=gm.sum(),
              direction_gap=direct,time_gap=time,signed_diff=peak[0]-peak[1]))
            if key==worst['key']and (abs(t-float(worst['theta_peak']))<1.e-8 or t==math.ceil(float(worst['theta_peak']))):
                for j in np.argsort(-abs(wm+gm)):
                    lines.append(dict(key=key,theta=t,mode=removed[j]+1,wind=wm[j],seismic=gm[j],total=wm[j]+gm[j]))
                if t==math.ceil(float(worst['theta_peak'])):
                    np.savez_compressed(here/'paired_moments.npz',direction=t,shift_s=start,dt=.005,method=mnames,MNm=Y)
        assert abs(max(errs)-float(r['four_peak_pct']))<1e-8 and max(errs)<=1
        print(key,len(chosen[key]),'direct inputs',flush=True)
    save('recheck_peaks.csv',peakrows);save('omitted_modes.csv',lines)
    print(len(peakrows),'direct, largest discrepancy',max(z['max_direct_difference_MNm']for z in peakrows))
def main():
    data=[z for m in native.models for z in rows(here/(m+'_valid.csv'))]
    chosen,worst=checks(data)
    print('largest miss',worst['key'],worst['theta_peak'],flush=True)
    dev=verify_spectra(chosen)
    verify_times(chosen,worst,dev,data)
if __name__=='__main__':main()
