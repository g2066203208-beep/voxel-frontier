"""Native stored-time comparison. No new solution. Physical volume and trapezoidal time weights."""
from project_mesh import sets,parts,x,np,pd,P,json,op,rule,keys
import hashlib
assert __debug__
archive=[];out=[];at=[];quality=[]
grid=np.minimum(np.arange(421)*.25,104.995)
tw=np.diff(grid)/2;tw=np.r_[tw,0]+np.r_[0,tw]
assert np.isclose(tw.sum(),104.995)
table=pd.read_csv('projection_mesh.csv')
def analyse(band,code,tag,root,part,inds,w,plan,ip,count):
    f=root/(part+'_dS.npy')
    if not f.is_file():
        assert code=='L6S48C96' and part=='FLANGE_SOLID'
        f=P('c96_s22.npy')
        assert f.is_file()
    data=np.load(f,mmap_mode='r')
    if str(f) not in [q['file'] for q in archive]:
        with f.open('rb') as st:dig=hashlib.file_digest(st,'sha256').hexdigest()
        archive.append(dict(file=str(f),size=f.stat().st_size,sha256=dig))
    if f.name=='c96_s22.npy':
        assert data.shape==(421,count,ip,1)
        assert archive[-1]['sha256']==json.loads(P('c96_s22.json').read_text())['sha256']
    else:
        assert data.shape==((421 if tag=='E' else 541),count,ip,6)
    series=data[-421:]; w=w/w.sum()
    H=np.column_stack((np.ones_like(w),plan))
    L=np.linalg.solve(H.T@(w[:,None]*H),H.T*w)
    outer=np.linalg.norm(plan,axis=1)>=2.35
    Q=[];U=[];D=[];B=[];N=[];xs=[]
    for i in range(0,421,12):
        vals=series[i:i+12].take(inds,axis=1)[:,:,:,0 if f.name=="c96_s22.npy" else 1].astype(float).reshape(-1,len(w))/1e6
        fit=(vals@L.T)@H.T
        dev=vals-fit
        mu=vals@w
        Q.extend(dev**2@w)
        U.extend(((vals-mu[:,None])**2)@w)
        D.extend(((fit-mu[:,None])**2)@w)
        B.extend((dev*dev)@(w*outer))
        N.extend(mu)
        xs.append(abs(dev@(H*w[:,None])).max())
    q,u,d,b=[np.array(y) for y in [Q,U,D,B]]
    orth=max(xs);balance=np.max(abs(q+d-u))/max(1.e-8,u.max())
    assert orth<1.e-8 and balance<1.e-10
    if tag=='WE':
        for j in keys:
            s=table[(table.mesh==code)&(table.band==band)&(table.t_s==j*.25)].iloc[0]
            assert abs(s.resid_pct-100*q[j-120]/u[j-120])<1.e-6
    qsum=q@tw;usum=u@tw
    assert usum>0
    row=dict(mesh=code,action=tag,zone=band,ips=len(w),seconds=tw.sum(),spatial_RMS_MPa=np.sqrt(usum/tw.sum()),residual_RMS_MPa=np.sqrt(qsum/tw.sum()),resid_pct=100*qsum/usum,
             axial_peak_residual_RMS_MPa=np.sqrt(q.max()),peak_s=30.+grid[q.argmax()],orth_err=orth,closure_err=balance)
    if part=='FLANGE_SOLID':
        row.update(outer_volume_pct=100*w[outer].sum(),outer_residual_sq_pct=100*(b@tw)/qsum)
    out.append(row)
    if code=='L3S24C48' and tag=='WE':
        for j,v in enumerate(grid):at.append(dict(zone=band,t_s=30.+v,mean_MPa=N[j],residual_MPa=np.sqrt(q[j]),affine_MPa=np.sqrt(d[j]),spread_MPa=np.sqrt(u[j])))
for code,place in sets:
    if place:
        root=P('..')/place
        hist=dict(np.load(root/'critical.npz'));ini=dict(np.load(root/'initial.npz'))
    for j,p in enumerate(parts):
        node=x[p+'_xyz_m'];el=x[p+'_connectivity']
        if j==0 and 'C96' in code:node,el=hist['C31_nodes'],hist['C31_conn']
        if j==1 and place:node,el=ini['plate_xyz'],ini['plate_conn']
        if j==2 and 'S48' in code:node,el=ini['steel_nodes'],ini['steel_conn']
        geom=node[el-1].astype(float)
        N,D,gp=rule(j==0)
        coords=np.einsum('qi,eij->eqj',N,geom)
        wt=gp*np.linalg.det(np.einsum('qik,eij->eqkj',D,geom));assert wt.min()>0
        h=coords[:,:,1].mean(1)
        bands=[('C31b',110.6,111.3),('C31t',111.3,112.0)] if j==0 else [('S01',112.1,114.875)] if j==2 else [('FL1',112.,112.+.1/3),('FL2',112.+.1/3,112.+.2/3),('FL3',112.+.2/3,112.1)]
        for name,a,b in bands:
            ix=np.flatnonzero((h>a)&(h<b));z=coords[ix][:,:,[0,2]].reshape(-1,2)
            for action,src in ([('WE',root)] if place else [('E',op/'E_D05'),('W',op/'W_114'),('WE',op/'WE_114_D05')]):
                analyse(name,code,action,src,p,ix,wt[ix].ravel(),z,len(N),len(geom))
df=pd.DataFrame(out)
assert len(df)==36 and len(archive)==18
df.to_csv('projection_window.csv',index=False,lineterminator='\n',float_format='%.11g')
pd.DataFrame(at).to_csv('projection_window_we.csv',index=False,lineterminator='\n',float_format='%.11g')
P('projection_window_sources.json').write_text(json.dumps(archive,indent=2)+'\n')
print(df.pivot(index='zone',columns=['mesh','action'],values='resid_pct').round(3).to_string())
print(df[df.zone=='FL3'].iloc[:,[0,1,6,7,-2,-1]].round(3).to_string(index=False))
