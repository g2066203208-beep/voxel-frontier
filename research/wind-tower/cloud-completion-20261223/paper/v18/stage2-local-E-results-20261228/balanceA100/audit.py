"""Fixed-point and layer-wise checks. No model update or solver call."""
from compare import *
import zipfile
u=np.load(src('strain_and_displacements.npz'))
for part in ['FLANGE_SOLID','SSEG_01','CSEG_31']:src(op/'WE_114_D05'/(part+'_G.npy'))
src(op/'read_operating.py')
assert 'material=C65' in deck.split('*Part, name=CSEG_31\n')[1].split('*End Part')[0]
assert '*Density\n2400.,\n*Elastic\n 3.65e+10, 0.2' in deck.split('*Material, name=C65\n')[1][:180]
assert '*Step, name=PT_BALANCE, nlgeom=NO' in deck
fit=[];head=[];check={}
for st in ('PT_BALANCE','Gravity'):
    def field(f,n):
        h=st+'_'+f+'_'+C+'-1'
        assert np.array_equal(u[h+'_ids'][:,0],np.arange(1,n+1))
        return u[h].astype(float)
    U=field('U',720)*1000;E=field('E',384)[:,1]*1e6
    s=z3[st+'_'+C][:,0,:].astype(float)*1e-6
    test=(s[:,1]-.2*(s[:,0]+s[:,2]))/36500*1.e6
    check[st+'_max_E22_gap_microstrain']=verify(test,E,.001)
    for k in K[:4]:
        ids,w,r,rad,inside=mapping[k]
        for j,l in enumerate(ids):
            fit.append(dict(step=st,cut=k,element=int(l+1),side='in' if inside[j] else 'out',area_m2=w[j],
                S22_MPa=s[l,1],E22_microstrain=E[l],E22_recalc_microstrain=test[l],difference_microstrain=E[l]-test[l]))
    for y in sorted(set(x[:,1])):
        j=np.where(np.abs(x[:,1]-y)<1.e-6)[0]
        assert len(j)==144
        radius=np.linalg.norm(x[j][:,[0,2]],axis=1)
        i=np.argsort(radius).reshape(3,48)
        radii=radius[i].mean(1)
        layers=U[j[i],1].mean(1)
        alpha=(radii[1]-radii[0])/(radii[2]-radii[0])
        mid=layers[1]-np.interp(radii[1],radii[[0,2]],layers[[0,2]])
        head.append(dict(step=st,y_m=round(y,3),r_inner_m=radii[0],r_middle_m=radii[1],r_outer_m=radii[2],
            U2_inner_mm=layers[0],U2_middle_mm=layers[1],U2_outer_mm=layers[2],middle_fraction=alpha,nonlinear_profile_mm=mid))
save('wall_displacement',head);save('strain_check',fit)
check.update(geometry3=geo3,geometry6=geo6,odb_sha256=receipt['odb_sha256'],
             max_section_difference_MN_or_MNm=errors,peak_S22_increment_gap_MPa=float(np.max(abs(extra[:,:,:,1]))),
             max_moment_superposition_ratio=float(max(a['relative']for a in add)))
check['pt_net_at_C31_kN']=pre[3][-1,1]*1000
check['flange_net_over_pt']=max(abs(a[-1,1])for a in pre[4:7])/pre[3][1,1]
check['C31_interval_weight_kN']=volume*2.4*9.81
check['delta_from_sections_kN']=1000*((G[3][-1,1]-pre[3][-1,1])-(G[0][-1,1]-pre[0][-1,1]))
check['relative_weight_gap']=check['delta_from_sections_kN']/check['C31_interval_weight_kN']-1
results=[]
for job in cases:
    a=axes[job];o=dict(job=job)
    for st,abbr in [('PT_BALANCE','pt'),('Gravity','g'),(237,'we')]:
        m=matrix[job,st,'CUT123']
        for k in ('N_inner_MN','N_outer_MN','N_pt_MN','N_total_MN','E162_mean_MPa','E162_linear_bend_MPa','E162_residual_MPa','E162_total_MPa'):
            o[abbr+'_'+k]=m[k]
    o['dynamic_S22_MPa']=o['we_E162_total_MPa']-o['g_E162_total_MPa']
    o['principal_MPa']=float(a['principal_max_MPa'])
    results.append(o)
save('decomposition',results)
changes=[]
for name,lo,hi in [('PT','P99','P101'),('ES01','ES01_99','ES01_101'),('EC31','EC31_99','EC31_101')]:
    a,b=[next(y for y in results if y['job']==q)for q in [lo,hi]]
    for var,v in list(results[0].items())[1:]:
        changes.append(dict(parameter=name,response=var,minus=a[var],original=v,plus=b[var],delta_minus=a[var]-v,
            delta_plus=b[var]-v,sensitivity=(b[var]-a[var])/(.02*v) if abs(v)>.001 and not var.endswith('N_total_MN') else ''))
save('differences',changes)
for h in rows(home.parent/'summary/selected.csv'):
    if h['metric']=='C31_tension_MPa':
        m=next(y for y in changes if y['parameter']==h['parameter'] and y['response']=='principal_MPa')
        verify(m['sensitivity'],float(h['signed_center']),1e-7)
with open('checks.json','w')as f:json.dump(check,f,indent=2)
print('U2',[(h['step'],round(h['nonlinear_profile_mm'],4))for h in head])
print('checks',check)
print([(a['response'],round(a['delta_plus'],7))for a in changes if a['parameter']=='PT' and not a['response'].startswith(('pt_','g_'))])
save('sources',[dict(file=str(k.relative_to(pilot)).replace(os.sep,'/'),bytes=k.stat().st_size,sha256=v)for k,v in sources.items()])
with zipfile.ZipFile('detail.zip','w',zipfile.ZIP_DEFLATED,compresslevel=8) as f:
    for a in ['A100_series.csv','strain_check.csv','seven_states.csv']:f.write(a)
