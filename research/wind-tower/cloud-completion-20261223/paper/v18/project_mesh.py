"""Confront axial spread at identical physical bands and at Gauss points on four existing meshes.
The geometric weight check is a volume integration of stored unaveraged stress, separate from the reference cuts.
"""
from pathlib import Path as P
import numpy as np, pandas as pd, hashlib, json
from project_axial import fit,sha,x,op
corners=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def rule(reduced):
    pt=np.zeros((1,3)) if reduced else corners[[0,1,3,2,4,5,7,6]]/np.sqrt(3.)
    a=1.+pt[:,None,:]*corners[None,:,:]
    N=a.prod(axis=2)/8
    D=np.stack([np.delete(a,j,axis=2).prod(axis=2)*corners[None,:,j]/8 for j in range(3)],axis=2)
    assert np.max(abs(D.sum(axis=1)))<1.e-12
    return N,D,8./len(pt)
sets=[('L3S24C48',None),('L6S24C48','mesh_20261226/L6'),('L6S48C48','stage1_synthesis_20261226/C48'),('L6S48C96','stage2_identification_20261226/C96')]
parts=['CSEG_31','FLANGE_SOLID','SSEG_01']
keys=[237,240,242,374]
result=[];hfile={};details=[]
for code,place in sets:
    if place:
        root=P('..')/place
        hist=dict(np.load(root/'critical.npz'));init=dict(np.load(root/'initial.npz'))
        for file in ['critical.npz','initial.npz']:
            hfile[place+'/'+file]=sha(root/file)
    for j,p in enumerate(parts):
        n=x[p+'_xyz_m'];e=x[p+'_connectivity']
        assert np.array_equal(x[p+'_elements'],np.arange(1,len(e)+1))
        assert np.array_equal(x[p+'_node_ids'],np.arange(1,len(n)+1))
        if place and j==1:n,e=init['plate_xyz'],init['plate_conn']
        if place and j==2 and 'S48' in code:n,e=init['steel_nodes'],init['steel_conn']
        if place and j==0 and 'C96' in code:n,e=hist['C31_nodes'],hist['C31_conn']
        pts=n[e-1].astype(float)
        N,D,weight=rule(j==0)
        coords=np.einsum('qi,eij->eqj',N,pts)
        jac=np.linalg.det(np.einsum('qik,eij->eqkj',D,pts))*weight
        assert jac.min()>0 and len(pts)==len(jac)
        yc=coords[:,:,1].mean(axis=1)
        bands=[('C31b',110.6,111.3),('C31t',111.3,112.0)] if j==0 else [('S01',112.1,114.875)] if j==2 else [('FL1',112.,112.+.1/3),('FL2',112.+.1/3,112.+.2/3),('FL3',112.+.2/3,112.1)]
        for band,a,b in bands:
            ix=np.where((yc>a)&(yc<b))[0]
            assert len(ix)>0 and abs(pts[ix,:,1].min()-a)<1e-5 and abs(pts[ix,:,1].max()-b)<1e-5
            w=jac[ix].ravel();xy=coords[ix][:,:,[0,2]].reshape(-1,2)
            H=np.column_stack((np.ones_like(w),xy))
            for i in keys:
                S=hist[p+'_'+str(i)+'_dS_Pa'] if place else x[p+'_WE_'+str(i)+'_S_Pa']
                assert S.shape[:2]==coords.shape[:2]
                y=S[ix,:,1].ravel().astype(float)/1e6
                info,s=fit(w,H,y)
                result.append(dict(mesh=code,part=p,band=band,t_s=i*.25,ip_count=len(y),volume_m3=w.sum(),**info))
                if i==237 and code in ('L3S24C48','L6S48C96'):
                    iang=np.degrees(np.arctan2(xy[:,1],xy[:,0]))%360
                    r=np.hypot(xy[:,0],xy[:,1])
                    for cut,labels in [('all',np.ones(len(w),bool)),('inner',r<2.35),('outer',r>=2.35)]:
                        if j!=1 and cut!='all':continue
                        mask=labels
                        w2=w[mask];ex=(y-s)[mask]
                        details.append(dict(mesh=code,band=band,region=cut,volume_m3=w2.sum(),S22_rms_residual_MPa=np.sqrt(w2@(ex*ex)/w2.sum()),fraction_residual_sq=(w2@(ex*ex))/(w@((y-s)**2)),fraction_volume=w2.sum()/w.sum()))
df=pd.DataFrame(result)
assert len(df)==96
df.to_csv('projection_mesh.csv',index=False,lineterminator='\n',float_format='%.11g')
pd.DataFrame(details).to_csv('projection_radial.csv',index=False,lineterminator='\n',float_format='%.11g')
P('mesh_projection_sources.json').write_text(json.dumps(hfile,indent=2)+'\n')
print(df.loc[df.t_s==59.25].pivot(index='band',columns='mesh',values='resid_pct').round(3).to_string())
print(pd.DataFrame(details).query('region=="outer"').round(3).to_string(index=False))
