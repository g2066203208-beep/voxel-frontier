"""Inflow and wind drag on segments 32-36 at the tower centerline. Excludes all rotor loads and FE response.
Usage: python -B inflow.py previous_root new_root
"""
import csv,json,os,sys,shutil,struct
from pathlib import Path as P
HERE=P(__file__).resolve().parent;JOB=HERE.parents[1]
sys.path.insert(0,str(JOB/'tower'))
import tower as t
import numpy as np
def csvfile(name,rows):
    with (HERE/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def independent(g,z,v):
    force=np.zeros((len(v),2));moment=np.zeros_like(force)
    for _,h,D in g:
        width=h[-1]-h[0]
        n=int(round(width/.1));assert n>=1 and abs(n*.1-width)<1.e-6
        y=h[0]+(np.arange(n)+.5)*width/n
        idx=np.searchsorted(z,y)-1
        a=((y-z[idx])/(z[idx+1]-z[idx]))[None,:,None]
        area=np.interp(y,h,D)*width/n
        for k in range(0,len(v),500):
            r=slice(k,k+500)
            uv=v[r,idx,:]+a*(v[r,idx+1,:]-v[r,idx,:])
            q=.5*1.225*.5*area[None,:,None]*np.hypot(uv[:,:,0],uv[:,:,1])[:,:,None]*uv
            force[r]+=q.sum(axis=1)
            moment[r]+=((y-112)[None,:,None]*q).sum(axis=1)
    return force,moment
def obtain(folder,speed,recent):
    key='native-full-'+speed+'-NTM';w=folder/key
    wind=json.loads((w/'wind.json').read_bytes())
    inp=(w/'case.inp').read_text(encoding='utf8').splitlines()
    assert t.sha(w/'case.inp')==wind['input_sha256'] and key==wind['key']
    assert any(row.split()[:2]==['20261124','RandSeed1'] for row in inp)
    assert 'TurbSim terminated normally' in (w/'TurbSim.log').read_text(errors='replace')
    with (w/'case.bts').open('rb') as f:
        h=struct.unpack('<h4i6f6fi',f.read(70))
        assert abs(h[8]-float(speed))<1.e-5 and abs(h[9]-161.368806)<1.e-4
    if recent:
        for name in ('case.sum','wind.json','TurbSim.log'):
            shutil.copyfile(w/name,HERE/('NTM'+speed+'_'+name))
    g,lo,hi=t.geometry();g=g[31:]
    assert lo[31]==112 and hi[-1]==158 and len(g)==5
    sr=t.load_functions()
    z,v,dup=sr.read(w/'case.bts',wind['bts_sha256'])
    hub,step=t.hub(w/'case.bts',key)
    assert abs(v[:,40,:]-hub[:,:2]).max()<1.e-5
    idx=np.searchsorted(z,112)-1
    uv112=v[:,idx,:]+(112-z[idx])/(z[idx+1]-z[idx])*(v[:,idx+1,:]-v[:,idx,:])
    F,M,area=sr.integrate(g,z,v,5)
    f=F.sum(1);arm=(M-112*F).sum(1)
    f2,arm2=independent(g,z,v)
    errf=abs(f2-f).max()/abs(f).max();errm=abs(arm2-arm).max()/abs(arm).max()
    assert errf<.001 and errm<.001
    hist=np.column_stack([t.TIME,t.TIME-100,v[:,40,0],uv112[:,0],uv112[:,1],f[:,0],f[:,1],arm[:,0],-arm[:,1]])
    np.savetxt(HERE/('NTM'+speed+'_inflow.csv'),hist,delimiter=',',comments='',fmt='%.12g',
        header='source_s,relative_s,ux_hub_mps,ux112_mps,uy112_mps,Fz_N,Fx_N,Mx_Nm,Mz_Nm')
    rows=[]
    for j in [slice(0,12000),slice(600,5580)]:
        u=hist[j,2];a=hist[j,3];m=np.hypot(hist[j,7],hist[j,8]);imax=m.argmax()
        rows.append(dict(case=key,start_relative_s=hist[j,1][0],last_relative_s=hist[j,1][-1],samples=len(u),
            mean_hub_mps=u.mean(),std_hub_mps=u.std(ddof=1),TI_pct=100*u.std(ddof=1)/u.mean(),
            max_hub_mps=u.max(),points_greater_25=int((u>25).sum()),mean_112_mps=a.mean(),max_112_mps=a.max(),
            mean_upper_Fz_kN=hist[j,5].mean()/1e3,peak_upper_Fz_kN=hist[j,5].max()/1e3,
            mean_horizontal_M_kNm=m.mean()/1e3,peak_horizontal_M_kNm=m.max()/1e3,
            peak_M_relative_s=hist[j,1][imax]))
    qa=dict(case=key,field_sha256=wind['bts_sha256'],input_sha256=wind['input_sha256'],grid=list(h[:5]),reference_height_m=h[9],
        actual_Uref_mps=h[8],checksum_input_log=t.sha(w/'TurbSim.log'),area_m2=float(sum(area)),independent_force_rel=errf,
        independent_moment_rel=errm,first_centerline_below_m=z[idx],first_centerline_above_m=z[idx+1])
    return rows,qa
if __name__=='__main__':
    previous=P(sys.argv[1]);new=P(sys.argv[2])
    folder=previous/'analysis/tower/source/tower-drag'
    if folder.exists():
        t.ORIGINAL=folder/'calculate_tower_drag.py';t.GEOM=folder/'geometry.csv'
    allrows=[];proof=[]
    for u in ['9.343881','15','19.20214','24']:
        recent=u in ['15','24']
        rows,qa=obtain(new if recent else previous,u,recent)
        allrows.extend(rows);proof.append(qa);print(u,rows[0]['mean_hub_mps'],rows[0]['mean_upper_Fz_kN'],qa['independent_moment_rel'])
    csvfile('summary.csv',allrows)
    (HERE/'checks.json').write_text(json.dumps(dict(source_sha256=t.ORIGINAL_SHA,geom_sha256=t.GEOM_SHA,inputs=proof),
        indent=2,allow_nan=False)+'\n',encoding='utf8')
