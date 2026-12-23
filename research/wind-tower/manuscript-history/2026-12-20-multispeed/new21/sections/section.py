"""Positive-Y cuts at two heights, transported to (0,112,0) m. No Abaqus runtime."""
from pathlib import Path as P
import csv,sys,json,re,hashlib
import numpy as np
OUT=P(__file__).resolve().parent
O=np.array([0.,112.,0.])
NODES=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
IP=NODES[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
NAMES=['Fx_MN','Fy_MN','Fz_MN','Mx_MNm','My_MNm','Mz_MNm']
def mag(v):return float(np.max(np.abs(v)))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def table(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def parse(s,part,t,count):
    txt=s.split('*Part, name='+part+'\n')[1].split('*End Part')[0]
    assert txt.count('*Element,')==1 and '*Element, type='+t+'\n' in txt
    def values(head,n):
        a=np.fromstring(txt.split(head+'\n')[1].split('*')[0].replace(',',' '),sep=' ').reshape(-1,n)
        assert np.array_equal(a[:,0],np.arange(1,len(a)+1))
        return a[:,1:]
    x=values('*Node',4)
    tr=s.split('*Instance, name='+part+'-1, part='+part+'\n')[1].split('*End Instance')[0]
    if tr.strip():
        vec=np.fromstring(tr,sep=',')
        assert len(vec)==3
        x+=vec
    elem=values('*Element, type='+t,3 if t=='T3D2' else 9)
    assert len(elem)==count and np.all(elem==elem.astype(int)) and elem.min()>=1
    return x[elem.astype(int)-1]
def shape(p):
    return np.prod(1+p[:,None,:]*NODES[None,:,:],axis=2)/8
def jac(X,p):
    # Columns tangent to eta and zeta, with xi fixed at the chosen cut.
    a,b,c=NODES.T; u,v,w=p.T[:,:,None]
    dv=b*(1+a*u)*(1+c*w)/8;dw=c*(1+a*u)*(1+b*v)/8
    normal=np.cross(dv@X,dw@X)
    assert np.min(normal[:,:,1])>0 and mag(normal[:,:,[0,2]])<1e-12
    return normal[:,:,1]
def summary(x,a):
    center=np.average(x,axis=0,weights=a)
    assert np.ptp(x[:,1])<1e-7 and mag(center[[0,2]])<2e-6
    second=(x[:,[0,2]]*a[:,None]).T @ x[:,[0,2]]
    assert abs(second[0,0]/second[1,1]-1)<1e-6 and abs(second[0,1]/second[0,0])<1e-6
    return dict(points=len(a),area_m2=float(a.sum()),centroid_m=center.tolist(),
                min_weight_m2=float(a.min()),max_weight_m2=float(a.max()),second_moments_XZ_m4=second.tolist())
def solid(X,steel):
    # All loaded solid elements have natural coordinate xi along the axis.
    lo,hi=X[:,[0,3,7,4]],X[:,[1,2,6,5]]
    assert mag(np.ptp(lo[:,:,1],axis=1))<1e-8 and mag(np.ptp(hi[:,:,1],axis=1))<1e-8
    assert np.all(lo[:,0,1]<hi[:,0,1])
    mid=.5*(lo+hi)
    h=mid[:,0,1]
    sel=np.where(abs(h-(min(h) if steel else max(h)))<1e-7)[0]
    assert len(sel)==(24 if steel else 96)
    # R uses 1x1 at the middle of each face projection. I uses 2x2 in plane.
    ids=np.array([0,2,4,6]) if steel else np.array([0])
    p=IP[ids] if steel else np.zeros((1,3))
    x=(shape(p)@X[sel]).reshape(-1,3)
    w=jac(X[sel],p)*(1 if steel else 4)
    q=(1+p[0,0])/2
    polygon=(1-q)*lo[sel]+q*hi[sel]
    xx,zz=polygon[:,:,0],polygon[:,:,2]
    area=.5*abs(np.sum(xx*np.roll(zz,-1,1)-zz*np.roll(xx,-1,1),axis=1))
    residual=mag(w.sum(axis=1)-area)
    assert residual<1e-12
    idx=(sel[:,None]*(8 if steel else 1)+ids).ravel()
    data=summary(x,w.ravel())
    data.update(elements=len(sel),local_ips=(ids+1).tolist(),element_area_error_m2=residual,
        lower_face_m=float(lo[sel[0],0,1]),upper_face_m=float(hi[sel[0],0,1]))
    assert abs(data['centroid_m'][1]-(112.1+2.775*q if steel else 111.65))<1e-6
    return (x,w.ravel(),idx),data
def geometry(path):
    with path.open(encoding='ascii') as fh:
        s=fh.read(4300000)
    assert '*End Assembly' in s
    concrete,c=solid(parse(s,'CSEG_31','C3D8R',384),False)
    steel,a=solid(parse(s,'SSEG_01','C3D8I',96),True)
    tend=parse(s,'PT_36X15P2','T3D2',36)
    area=float(s.split('*Part, name=PT_36X15P2\n')[1].split('*Solid Section,')[1].splitlines()[1].strip(', '))
    assert area==.00112
    v=tend[:,1]-tend[:,0]
    u=v/np.linalg.norm(v,axis=1)[:,None]
    h=c['centroid_m'][1]; f=(h-tend[:,0,1])/v[:,1]
    assert min(f)>0 and max(f)<1 and np.min(u[:,1])>0
    x=tend[:,0]+v*f[:,None]
    t=summary(x,np.full(len(x),area))
    t.update(leg_area_m2=area,max_direction_XZ=mag(u[:,[0,2]]),top_y_m=[float(np.min(tend[:,1,1])),float(np.max(tend[:,1,1]))])
    return {'C':concrete,'S':steel,'T':(x,area,u)},dict(C=c,S=a,T=t)
def integrate(section,fields):
    out={}
    for k,(x,area,extra) in section.items():
        stress=fields[k]
        assert np.isfinite(stress).all() and stress.shape[1:]=={'C':(384,6),'S':(768,6),'T':(36,1)}[k]
        if k=='T':forces=stress*area*extra
        else:forces=stress[:,extra][:,:,[3,1,5]]*area[None,:,None] # S12,S22,S23
        resultant=forces.sum(1)
        moment=np.cross(x-O,forces).sum(1)
        # Recheck translation using a reference on the cut axis.
        ref=np.array([0.,x[0,1],0.])
        alt=np.cross(x-ref,forces).sum(1)+np.cross(ref-O,resultant)
        assert mag(moment-alt)<1e-9
        out[k]=np.c_[resultant,moment]
    out['CT']=out['C']+out['T']
    return out
def manufactured(section,geo):
    # A constant traction field, followed by pure axial gradients -z and +x.
    # Directions and axial sign are checked against the integral identities.
    fields={k:np.zeros((3,n,w)) for k,n,w in [('C',384,6),('S',768,6),('T',36,1)]}
    for k in 'CS':
        x,a,i=section[k]
        fields[k][0,:,:]=[11,3,13,2,17,4]
        fields[k][1,i,1]=-x[:,2]
        fields[k][2,i,1]= x[:,0]
    fields['T'][0,:,0]=3.
    res=integrate(section,fields)
    errors={}
    for k in 'CS':
        g=geo[k];d=g['centroid_m'][1]-112
        expect=np.array([2,3,4,4*d,0,-2*d])*g['area_m2']
        ix,iz=np.diag(g['second_moments_XZ_m4'])
        errors[k]=mag(res[k]-np.array([expect,[0,0,0,iz,0,0],[0,0,0,0,0,ix]]))
    errors['T']=mag(res['T'][0]-[0,36*.00112*3,0,0,0,0])
    assert max(errors.values())<1e-6
    return errors
def stats(a):
    return np.hypot(a[:,0],a[:,2]),np.hypot(a[:,3],a[:,5])
def run(base,label):
    verify=label=='K05'
    folder=base/'FE21'
    src=folder/'verify' if verify else folder/label/'post'
    deck=base/'pt52/K05/run.inp' if verify else src.parent/'run.inp'
    npz=src/'section_fields.npz'
    section,geo=geometry(deck)
    info=json.loads((src/'initial.json').read_bytes())
    if not verify:
        assert (src/'finished.json').is_file()
        assert sha(deck)==json.loads((src.parent/'model.json').read_bytes())['sha256']
        order=json.loads((src/'order.json').read_bytes())
        assert len(order)>=3 and all(r['names']==['S11','S22','S33','S12','S13','S23'] for r in order.values())
    meta=dict(geometry=geo,deck_sha256=sha(deck),npz_sha256=sha(npz),steps={})
    meta['manufactured_residuals']=manufactured(section,geo)
    if not verify:meta['order']=order
    records=[];presummary=[];signed={}
    with np.load(npz,allow_pickle=False) as data:
        g={k:data['g_'+k][None,:,:] for k in 'CST'}
        initial=integrate(section,g)
        assert abs(float(initial['T'][0,1])-info['PT_MN'])<1e-6
        assert abs(float(initial['T'][0,1])-(49.00802 if label.endswith('120') else 48.90070))<.002
        meta['initial_MN_MNm']={k:v[0].tolist() for k,v in initial.items()}
        tags=[k[:-2] for k in data.files if k.endswith('_t')]
        if verify:assert tags==['R4_EQ05_ONLY']
        else:assert tags==[x['name'] for x in json.loads((src.parent/'model.json').read_bytes())['cases']]
        for tag in tags:
            t=data[tag+'_t'];st={k:data[tag+'_'+k] for k in 'CST'}
            assert np.all(np.diff(t)>0) and t[0]==0 and max(mag(v[0]) for v in st.values())<1e-5
            assert all(len(v)==len(t) for v in st.values())
            delta=integrate(section,st)
            total=integrate(section,{k:g[k]+st[k] for k in st})
            drift=max(mag(total[k]-delta[k]-initial[k]) for k in total)
            assert drift<1e-9
            with (src/(tag+'_frames.csv')).open('r',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            assert len(rows)==len(t) and mag(t-[float(r['t_s']) for r in rows])<1e-8
            assert mag(total['T'][:,1]-[float(r['pt_force_MN']) for r in rows])<1e-6
            plate=np.array([float(r['plate_MPa']) for r in rows])
            if verify:
                # Archived 2026-12-18-native-i9/data/K05.json. MPa, s.
                assert abs(max(plate)-323.77493586332724)<1e-7 and t[plate.argmax()]==20.
                steel=g['S']+st['S']; e=steel[20];a,b,c,u,v,w=e.T
                vm=np.sqrt(((a-b)**2+(a-c)**2+(b-c)**2)/2+3*(u*u+v*v+w*w))
                assert abs(max(vm)-51.38590728482845)<1e-7
                meta['historical_steel_peak_at_20_s_MPa']=float(max(vm))
            off=0 if verify or tag.startswith('E') else 30
            use=np.flatnonzero(t>=off)
            phase=t[use]-off
            assert len(use)==(86 if verify else 250) and mag(phase[:-1]-np.arange(len(use)-1))<1e-5
            assert abs(phase[-1]-(84.995 if verify else 248.995))<3e-5
            meta['steps'][tag]=dict(frames=len(t),used=len(use),peak_addition_error=drift)
            signed[tag]={k:v[use] for k,v in delta.items()}
            fields={}
            for key,arr in [('d',delta),('s',total)]:
                for k,v in arr.items():
                    for col,colname in enumerate(NAMES):fields[key+k+'_'+colname]=v[:,col]
                    q,m=stats(v)
                    fields[key+k+'_Q_MN']=q;fields[key+k+'_M_MNm']=m
            for j in use:
                records.append(dict(case=tag,t_s=round(float(t[j]),3),phase_s=round(float(t[j])-off,3),
                   plate_MPa=round(float(plate[j]),8),**{k:'%.10g'%z[j] for k,z in fields.items()}))
            for control in ['plate','dCT_M_MNm','dS_M_MNm','sCT_M_MNm','sS_M_MNm']:
                j=use[(plate if control=='plate' else fields[control])[use].argmax()]
                presummary.append(dict(case=tag,control=control,t_s=round(float(t[j]),3),plate_MPa=round(float(plate[j]),6),
                    **{k:round(float(z[j]),7) for k,z in fields.items() if k.split('_')[1] in ('Q','M','Fy')}))
    meta['signed_superposition']={}
    if 'E07' in signed:
        for case,arr in signed.items():
            if not case.startswith('C'):continue
            paired=signed['W'+case[1:]]
            residual={}
            for k,v in arr.items():
                ref=signed['E07'][k]
                e=v-paired[k]-ref
                residual[k]=dict(max_abs_MN_MNm=np.max(abs(e),axis=0).tolist(),
                    relative_Q=mag(e[:,[0,2]])/mag(ref[:,[0,2]]) if mag(ref[:,[0,2]])>0 else None,
                    relative_M=mag(e[:,[3,5]])/mag(ref[:,[3,5]]) if mag(ref[:,[3,5]])>0 else None)
            meta['signed_superposition'][case]=residual
    table(OUT/(label+'_frames.csv'),records)
    table(OUT/(label+'_controls.csv'),presummary)
    (OUT/(label+'_check.json')).write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(label,meta['initial_MN_MNm'],meta['steps'])
if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    for name in sys.argv[2:]:
        assert name in ('K05','A','A120','B','B100','B120','A100')
        run(P(sys.argv[1]),name)
