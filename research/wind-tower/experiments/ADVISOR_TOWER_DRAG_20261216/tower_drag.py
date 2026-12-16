"""Static-geometry tower drag from ORIGINAL high-wind BTS, no FE solver.
Use all 35 native tower segments; no extrapolation of missing BTS coverage.
Candidate nodal loads conserve the section force and first moment, not a validated FE run.
"""
from pathlib import Path
import csv, hashlib, json, re, struct
import numpy as np
root=Path.cwd(); out=root/'tower-drag';out.mkdir()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def key(line):
    return line.split(',')[0].strip().upper()
def param(line,p):
    m=re.search(r'(?i)(?:^|,)\s*'+re.escape(p)+r'\s*=\s*([^,]+)',line)
    return m[1].strip() if m else None
# Read native part meshes and actual assembly placement.
inp=next((root/'baseline').rglob('R57_EQ04.inp'))
parts={};insts={};part=None;inst=None;mode=None
for l in inp.open(encoding='utf8'):
    s=l.strip()
    if not s or s.startswith('**'):continue
    if s.startswith('*'):
        k=key(s);mode=None
        if k=='*PART':
            part=param(s,'name')
            if re.fullmatch(r'[CS]SEG_\d+',part,re.I) or ('FLANGE' in part.upper() and ('TRANS' in part.upper() or 'TRANSITION' in part.upper())):parts[part]={}
            print('PART_NAME',part,flush=True)
        elif k=='*END PART':part=None
        elif k=='*NODE' and part in parts:mode='node'
        elif k=='*INSTANCE':
            p=param(s,'part')
            if p in parts:
                inst=param(s,'name');insts[inst]={'part':p,'placement':[]};mode='instance'
            else:inst=None
        elif k=='*END INSTANCE':inst=None
    elif mode=='node':
        a=s.split(',');parts[part][int(a[0])]=list(map(float,a[1:4]))
    elif mode=='instance':
        insts[inst]['placement'].append(list(map(float,s.split(','))))
assert len(parts)>=35 and len(parts)==len(insts),(list(parts),list(insts))
segments=[]
for name,info in insts.items():
    p=info['part'];labels=np.array(list(parts[p]));xyz=np.array(list(parts[p].values()))
    placement=info['placement']
    if placement:
        assert len(placement)==1 and len(placement[0])==3,(name,placement)
        xyz+=placement[0]
    y=xyz[:,1];r=np.hypot(xyz[:,0],xyz[:,2]);lo,hi=float(y.min()),float(y.max())
    assert hi>lo
    low=np.abs(y-lo)<1e-5;high=np.abs(y-hi)<1e-5
    # Select exterior circumference nodes at each segment end.
    rl,rh=float(r[low].max()),float(r[high].max())
    outer_lo=low&(abs(r-rl)<1e-5);outer_hi=high&(abs(r-rh)<1e-5)
    assert outer_lo.sum()>=8 and outer_hi.sum()>=8
    assert np.max(np.abs(xyz[outer_lo][:,[0,2]].mean(0)))<1e-5
    assert np.max(np.abs(xyz[outer_hi][:,[0,2]].mean(0)))<1e-5
    segments.append(dict(instance=name,part=p,bottom_m=lo,top_m=hi,D_bottom=2*rl,D_top=2*rh,
        low_labels=labels[outer_lo].tolist(),high_labels=labels[outer_hi].tolist()))
segments.sort(key=lambda x:x['bottom_m'])
assert abs(segments[0]['bottom_m'])<1e-4 and abs(segments[-1]['top_m']-158)<1e-3
gaps=[{'lower':a['part'],'upper':b['part'],'gap_m':b['bottom_m']-a['top_m']} for a,b in zip(segments,segments[1:]) if abs(a['top_m']-b['bottom_m'])>.001]
assert all(g['gap_m']>=-.001 and g['gap_m']<=.101 for g in gaps),gaps
print('GEOMETRY_GAPS',gaps,flush=True)
(out/'geometry.json').write_text(json.dumps({'source_sha256':sha(inp),'axis':'Abaqus global Y','segments':segments,'unmodeled_geometry_gaps':gaps},indent=2))
print('GEOMETRY',[(s['part'],s['bottom_m'],s['top_m'],s['D_bottom'],s['D_top']) for s in segments],flush=True)
def bts_centerline(file):
    with file.open('rb') as f:
        bid,nz,ny,ntwr,nt=struct.unpack('<h4i',f.read(18))
        dz,dy,dt,uhub,zhub,zbottom=struct.unpack('<6f',f.read(24))
        scale=np.array(struct.unpack('<6f',f.read(24)))[::2]
        offset=None
        # BTS header stores (slope,offset) pairs for each velocity component.
        f.seek(42);pairs=np.array(struct.unpack('<6f',f.read(24))).reshape(3,2)
        scale,offset=pairs[:,0],pairs[:,1]
        nchar,=struct.unpack('<i',f.read(4));assert 0<=nchar<100000
        desc=f.read(nchar);pos=f.tell()
    assert bid in (7,8) and ny%2==1 and 0<dz<20 and nt>0 and ntwr>=0
    assert np.isfinite(pairs).all() and np.all(scale!=0)
    count=3*(ny*nz+ntwr);assert file.stat().st_size-pos==nt*count*2
    mm=np.memmap(file,mode='r',dtype='<i2',offset=pos,shape=(nt,count))
    # Fortran ordering (component, lateral index, vertical index).
    center=(np.arange(nz)*ny+ny//2)*3
    grid=mm[:,center[:,None]+np.arange(3)].astype(float)
    tower=mm[:,3*nz*ny:].reshape(nt,ntwr,3).astype(float)
    grid=(grid-offset)/scale;tower=(tower-offset)/scale
    z=zbottom+dz*np.arange(nz);zt=zbottom-dz*np.arange(ntwr)
    if ntwr:
        # zTwr[0] coincides with lowest full-field plane; check common sample.
        discrepancy=float(np.max(np.abs(grid[:,0,:]-tower[:,0,:])))
        assert discrepancy<.02,('tower plane mismatch',discrepancy)
    else:discrepancy=None
    zall=np.r_[zt[:0:-1],z];u=np.concatenate([tower[:,1:,:][:,::-1,:],grid],axis=1)
    assert np.all(np.diff(zall)>0) and np.isfinite(u).all()
    return dt,zall,u,dict(id=bid,nz=nz,ny=ny,ntwr=ntwr,nt=nt,dt=dt,zmin=float(zall[0]),zmax=float(zall[-1]),zbottom=zbottom,zhub=zhub,duplicate_plane_max_m_s=discrepancy)
def samples_at(z,u,target):
    if target<z[0]-1e-7 or target>z[-1]+1e-7:raise ValueError(('uncovered elevation',target,z[0],z[-1]))
    i=max(0,min(len(z)-2,int(np.searchsorted(z,target)-1)))
    p=(target-z[i])/(z[i+1]-z[i]);return (1-p)*u[:,i,:]+p*u[:,i+1,:]
# Retain project baseline coefficient for comparison; still model assumptions.
rho=1.225; cd=.5
rows=[];result={}
for kind,artifact in [('NTM',16880676252),('1ETM',16883310285)]:
    d=out/kind;d.mkdir();file=next((root/kind).rglob('*.bts'))
    dt,z,u,head=bts_centerline(file)
    print('BTS_HEADER',kind,head,flush=True)
    # TurbSim record time starts at zero. This is a prescribed stationary
    # centerline inflow at x=0, not a moving-tower relative wind solution.
    ti=np.arange(len(u))*dt
    mask=(ti>=100-1e-5)&(ti<=700+1e-5)
    # interpolate to exact OpenFAST retained times; no time extrapolation
    t=np.linspace(100,700,12001)
    assert ti[0]<=t[0] and ti[-1]>=t[-1]
    ii=np.clip(np.searchsorted(ti,t)-1,0,len(ti)-2);w=(t-ti[ii])/dt
    u=u[ii]*(1-w[:,None,None])+u[ii+1]*w[:,None,None]
    force=np.zeros((len(t),len(segments),2,2))
    actual=np.zeros((len(t),2));moment=np.zeros((len(t),2))
    covered=0.0
    for si,s in enumerate(segments):
        lo,hi=s['bottom_m'],s['top_m']
        a=max(lo,float(z[0]));b=min(hi,float(z[-1]))
        if b<=a:continue
        covered+=b-a
        # split at the native wind knots, 5-point Gauss integration.
        knots=np.r_[a,z[(z>a)&(z<b)],b]
        gx,gw=np.polynomial.legendre.leggauss(5)
        for left,right in zip(knots,knots[1:]):
            for xi,wi in zip(gx,gw):
                h=(left+right)/2+xi*(right-left)/2
                dh=wi*(right-left)/2
                ratio=(h-lo)/(hi-lo)
                D=s['D_bottom']+(s['D_top']-s['D_bottom'])*ratio
                uv=samples_at(z,u,h)[:,:2]
                p=.5*rho*cd*D*np.linalg.norm(uv,axis=1)[:,None]*uv
                f=p*dh
                actual+=f;moment+=h*f
                force[:,si,0,:]+=(1-ratio)*f
                force[:,si,1,:]+=ratio*f
    end_z=np.array([[s['bottom_m'],s['top_m']] for s in segments])
    rf=force.sum(axis=(1,2));rm=np.einsum('tsed,se->td',force,end_z)
    ef=float(np.max(np.abs(rf-actual)));em=float(np.max(np.abs(rm-moment)))
    assert ef<1e-7 and em<1e-5,(ef,em)
    # Data in OpenFAST horizontal X,Y axes. Do not sign-map to Abaqus until validated.
    np.savez_compressed(d/'end_ring_forces_wind_axes.npz',time_s=t,segment=[s['part'] for s in segments],end_height_m=end_z,force_N=force)
    np.savetxt(d/'tower_force_moment.csv.gz',np.column_stack([t,actual,moment]),delimiter=',',header='t_s,Fx_N,Fy_N,first_moment_x_Nm,first_moment_y_Nm',comments='')
    for i,s in enumerate(segments):
        f=force[:,i].sum(axis=1);length=s['top_m']-s['bottom_m']
        rows.append([kind,s['part'],s['bottom_m'],s['top_m'],f[:,0].mean()/length,f[:,0].std(ddof=1)/length,np.max(abs(f[:,0]))/length])
    stat=lambda x:dict(mean=float(x.mean()),std=float(x.std(ddof=1)),min=float(x.min()),max=float(x.max()),abs_peak=float(np.max(abs(x))))
    result[kind]={'artifact':artifact,'BTS_sha256':sha(file),'header':head,'rho':rho,'Cd':cd,'covered_height_m':covered,
        'force_x_N':stat(actual[:,0]),'first_moment_x_Nm':stat(moment[:,0]),'force_y_N':stat(actual[:,1]),'first_moment_y_Nm':stat(moment[:,1]),
        'ring_force_error_N':ef,'ring_first_moment_error_Nm':em,'geometry_gaps':gaps,'status':'FULL_HEIGHT_CANDIDATE' if covered>=157.99 else 'PARTIAL_HEIGHT_NO_EXTRAPOLATION',
        'scope':'stationary centerline wind, circular drag, no relative motion, no rotor/tower interference, no approved FE mapping'}
    print('TOWER_RESULT',kind,json.dumps(result[kind]),flush=True)
with (out/'segment_statistics.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['case','segment','bottom_m','top_m','mean_px_N_m','std_px_N_m','peak_abs_px_N_m']);w.writerows(rows)
(out/'receipt.json').write_text(json.dumps(result,indent=2))
