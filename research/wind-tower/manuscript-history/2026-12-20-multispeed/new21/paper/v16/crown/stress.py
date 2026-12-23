"""Reconstruct the rated wind components and identify local stresses in the concrete top segment."""
from pathlib import Path
import numpy as np, csv, hashlib, json
here=Path(__file__).resolve().parent
n=here.parents[2]; data=here/'data'
def read(f):
    with f.open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def write(name,rows):
    with (here/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
meta=json.loads((data/'sources.json').read_bytes())
assert sha(data/'points.csv')==meta['coordinates']
pts=np.loadtxt(data/'points.csv',delimiter=',',skiprows=1)
assert pts.shape==(384,4) and np.all(pts[:,0]==np.arange(1,385))
x,y,z=pts[:,1:].T
angle=np.degrees(np.arctan2(z,x)).round(3)
radius=np.hypot(z,x)
idx=np.array([[0,3,4],[3,1,5],[4,5,2]])
def vm(q):
    a,b,c,u,v,w=np.moveaxis(q,-1,0)
    return np.sqrt(.5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(u*u+v*v+w*w))
def ab(x):return float(np.abs(x).max())
cases='W09 W11 W15 W19 W24 E07 C09 C11 C15 C19 C24 F11'.split()
log={}; winds=[];peak=[]; profiles=[];circ=[]; window=[]
for mm,end in [(100,''),(120,'120')]:
    values={}
    for g in 'ABR':
        desc=meta['models'][g+end]
        for fn,h in desc['retained'].items():
            assert sha(data/fn)==h
            c=fn.split('_')[-1].split('.')[0]
            with np.load(data/fn,allow_pickle=False) as f:
                obj={i:f[i].astype(float)*(1 if i=='t' else 1e-6) for i in f.files}
            assert c not in values
            values[c]=obj
    k=meta['models']['R'+end]['ratio']
    assert k==0.15483617069309716
    C,F,E=[values[i] for i in ('C11','F11','E07')]
    assert np.array_equal(C['t'],F['t']) and np.array_equal(C['t']-30,E['t'])
    W={'t':C['t']}; errors={};log[str(mm)]=errors
    for p in 'CST':
        b='g'+p
        assert np.array_equal(C[b],E[b]) and np.array_equal(C[b],F[b])
        W[b]=C[b]
        W[p]=(F[p]-k*C[p])/(1-k)
        errors['quake_check_'+p]=ab((C[p]-F[p])/(1-k)-E[p])
        errors['wind_check_'+p]=ab(W[p]-(C[p]-E[p]))
        assert max(errors.values())<1.2e-5
    values['W11']=W
    refmax=0.
    for c in cases:
        f=values[c];ts=f['t']
        assert len(ts)==250 and np.array_equal(ts-E['t'],np.full(250,0 if c=='E07' else 30.))
        G,D=f['gC'],f['C']
        assert np.array_equal(G,C['gC'])
        total=G+D
        vals=np.linalg.eigvalsh(total[:,:,idx])
        high=vals[:,:,2].max(axis=1);low=vals[:,:,0].min(axis=1)
        other={'c31_Smax_MPa':high,'c31_Smin_MPa':low}
        if 'S' in f:
            steel=vm(f['gS']+f['S'])
            tend=f['T'][:,:,0]
            other.update(s01_vm_MPa=steel.max(1),pt_dS11_max_MPa=tend.max(1),pt_dS11_min_MPa=tend.min(1))
        if c!='W11':
            folder='resultsA' if c in ('E07','W09','C09','W19','C19') else ('rated/results' if c in ('C11','F11') else 'resultsB')
            suff='frames.csv' if folder.startswith('rated') else 'fields.csv'
            existing=read(n/folder/f'{mm}_{c}_{suff}')[-250:]
            for key,arr in dict(t_s=ts,**other).items():
                err=ab(arr-np.array([float(row[key]) for row in existing]))
                assert err<1.e-7,(mm,c,key,err)
                refmax=max(refmax,err)
        else:
            for j,t in enumerate(ts):
                winds.append(dict(mm=mm,t_s=t,**{key:arr[j] for key,arr in other.items()},
                    c31_max_element=int(vals[j,:,2].argmax()+1),c31_min_element=int(vals[j,:,0].argmin()+1),
                    steel_element=int(steel[j].argmax()//8+1),steel_ip=int(steel[j].argmax()%8+1),
                    tendon_positive=int(tend[j].argmax()+1),tendon_negative=int(tend[j].argmin()+1)))
        j=int(high.argmax());i=int(vals[j,:,2].argmax())
        eig,U=np.linalg.eigh(total[j,i,idx])
        assert abs(eig[2]-high[j])<1e-10
        # Profile in the azimuthal sector of peak principal tension. Pair two Gauss points per elevation.
        inds=np.where(angle==angle[i])[0]
        assert len(inds)==8
        row=dict(mm=mm,case=c,origin='linear_separation' if c=='W11' else 'modal_step',t_s=ts[j],
            element=i+1,y_m=y[i],r_m=radius[i],angle_deg=angle[i],S1_MPa=eig[2],
            angle_to_axis_deg=np.degrees(np.arccos(abs(U[1,2]))),S22_initial_MPa=G[i,1],dS22_MPa=D[j,i,1],S22_MPa=total[j,i,1],
            S3_min_MPa=low.min(),S3_t_s=ts[low.argmin()])
        for h in sorted(set(np.round(y,3))):
            pair=inds[abs(y[inds]-h)<.0001]
            assert len(pair)==2
            inner,outer=pair[np.argsort(radius[pair])]
            rec=dict(mm=mm,case=c,t_s=ts[j],angle_deg=angle[i],y_m=h)
            for q,l in [('inner',inner),('outer',outer)]:
                rec[q+'_el']=int(l+1);rec[q+'_r_m']=radius[l]
                rec[q+'_initial_MPa']=G[l,1];rec[q+'_delta_MPa']=D[j,l,1];rec[q+'_total_MPa']=total[j,l,1]
            profiles.append(rec)
        assert outer==i
        row.update(inner_element=int(inner+1),inner_S22_initial_MPa=G[inner,1],inner_S22_MPa=total[j,inner,1],
                   opposite_frames=int(((total[:,inner,1]<0)&(total[:,outer,1]>0)).sum()))
        peak.append(row)
        if c=='C09':
            for ell in np.where(abs(y-111.65)<.001)[0]:
                circ.append(dict(mm=mm,t_s=ts[j],angle_deg=angle[ell],element=ell+1,side='outer' if radius[ell]>2.26 else 'inner',
                    S22_initial_MPa=G[ell,1],dS22_MPa=D[j,ell,1],S22_MPa=total[j,ell,1]))
        for jj,t in enumerate(ts):
            window.append(dict(mm=mm,case=c,t_s=t,peak_sector_deg=angle[i],inner_S22_MPa=total[jj,inner,1],outer_S22_MPa=total[jj,i,1],
                     max_S1_MPa=high[jj],min_S3_MPa=low[jj]))
    errors['previous_native_envelope_max_abs_MPa_or_s']=refmax
assert len(peak)==24 and len(winds)==500 and len(profiles)==96 and len(window)==6000
assert [(row['case'],row['element'],row['t_s']) for row in peak[:12]]==[(row['case'],row['element'],row['t_s']) for row in peak[12:]]
for name,rows in [('peak.csv',peak),('profile.csv',profiles),('circumference.csv',circ),('wind11.csv',winds),('window.csv',window)]:write(name,rows)
(here/'checks.json').write_text(json.dumps(log,indent=2,sort_keys=True)+'\n',encoding='utf8')
print(log)
