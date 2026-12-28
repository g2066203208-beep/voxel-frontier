from loadpath import *
def tr(k,s,pt):
    e=g[k+'_element_ids']-1;w=g[k+'_area'];r=g[k+'_r']
    j=g[k+'_pt_ids']-1;rp=g[k+'_pt_r'];d=g[k+'_pt_dir_area']
    f=s[e][:,[3,1,5]]*w[:,None]
    p=pt[j,None]*d
    a=np.r_[f.sum(0),np.cross(r,f).sum(0)]
    b=np.r_[p.sum(0),np.cross(rp,p).sum(0)]
    return np.array([a,b,a+b])
def stat(v,step):
    pt=v[step+'_'+T][:,0,0].astype(float)*1.e-6
    return [tr(k,v[step+'_'+cuts[k]['part']].astype(float).mean(1)*1.e-6,pt)for k in K]
def pack(model,case,t,k,values):
    o=dict(model=model,case=case,t_s=t,section=k,y_m=round(cuts[k]['height_m'],4))
    for j,key in enumerate(['solid','pt','net']):
        for i,name in enumerate(('N_MN','Mx_MNm','Mz_MNm')):o[key+'_'+name]=values[j,[1,3,5][i]]
    return o
def split(model,case,t,k,stress,pt):
    i,w,r,rad,inside=mapping[k]
    v=stress[i,0,1]
    P=pt.sum()*.00112
    h=np.column_stack((np.ones(len(w)),r[:,0],r[:,2]))
    # Same discrete area and first moments. Weighted residual has zero net N,Mx,Mz.
    beta=np.linalg.solve((h.T*w)@h,(h.T*w)@v)
    flat=h@beta;local=v-flat
    verify((w*local)@h,[0,0,0],1e-8)
    arm=rad-np.average(rad,weights=w)
    n=w@v
    peak=np.argmax(v)
    out=dict(model=model,case=case,t_s=t,section=k,y_m=round(cuts[k]['height_m'],3),
        N_inner_MN=w[inside]@v[inside],N_outer_MN=w[~inside]@v[~inside],N_concrete_MN=n,
        N_pt_MN=P,N_total_MN=n+P,Mx_concrete_MNm=-w@(r[:,2]*v),Mz_concrete_MNm=w@(r[:,0]*v),
        inner_mean_MPa=np.mean(v[inside]),outer_mean_MPa=np.mean(v[~inside]),
        n_outer_tension=int(sum(v[~inside]>0)),n_inner_tension=int(sum(v[inside]>0)),
        max_MPa=v[peak],peak_element=int(i[peak]+1),min_MPa=v.min(),
        fit_at_peak_MPa=flat[peak],max_fitted_MPa=flat.max(),
        rms_local_MPa=np.sqrt(w@local**2/w.sum()),area_mean_MPa=beta[0],
        radial_centroid_m=np.average(rad,weights=w),radial_stress_first_moment_MNm=w@(arm*v))
    if k=='CUT123':
        j=int(np.where(i==161)[0][0])
        out.update(E162_mean_MPa=beta[0],E162_linear_bend_MPa=flat[j]-beta[0],
                   E162_residual_MPa=local[j],E162_total_MPa=v[j])
    else:
        for name in ['E162_mean_MPa','E162_linear_bend_MPa','E162_residual_MPa','E162_total_MPa']:out[name]=''
    return out
def get(v,step):return v[step+'_'+C].astype(float)*1e-6,v[step+'_'+T][:,0,0].astype(float)*1e-6
pre,G=[stat(z3,j)for j in ('PT_BALANCE','Gravity')]
C0,P0=get(z3,'Gravity')
main=[];cuts3=[];all_arrays={};all_sections={};errors={}
for label,st in [('PT_BALANCE',pre),('Gravity',G)]:
    for k,u in zip(K,st):
        cuts3.append(pack('A100_3',label,'',k,u))
        if k in K[:4]:
            b=split('A100_3',label,'',k,*get(z3,label))
            verify(b['N_total_MN'],u[-1,1],1e-6);main.append(b)
series=[]; t=np.minimum(30.+np.arange(421)*.25,134.995)
for code,name in [('W','W_114'),('E','E_D05'),('WE','WE_114_D05')]:
    f=op/name
    st=0 if code=='E' else 120
    d=np.load(src(f/(C+'_dS.npy')),mmap_mode='r')[st:].astype(float)*1.e-6
    ext=np.load(src(f/'extra.npz'));dp=ext['increment_MPa'][st:].astype(float)
    verify(ext['base_MPa'].reshape(-1),P0,1e-7)
    verify(ext['time_s'][st:]+(30 if code=='E' else 0),t,1.e-5)
    section=np.full((421,len(K),3,6),np.nan)
    for row in rows(f/'section_resultants.csv'):
        j=int(row['frame'])-st
        if j<0 or row['cut'] not in K:continue
        kc=K.index(row['cut'])
        v=np.array([[float(row[part+'_'+x])*1e-6 for x in ['Fx_N','Fy_N','Fz_N','Mx_Nm','My_Nm','Mz_Nm']]for part in ['solid','PT','sum']])
        section[j,kc]=v
    assert np.isfinite(section).all()
    verify(section[:,:,0,:]+section[:,:,1,:],section[:,:,2,:],1e-6)
    err=0
    for j,tj in enumerate(t):
        s=C0+d[j];p=P0+dp[j]
        for k in K[:4]:
            kk=K.index(k)
            force=tr(k,s[:,0,:],p)
            err=max(err,verify(force,section[j,kk],0.0001))
            if k=='CUT123' or tj in (59.25,93.5):
                b=split('A100_3',code,tj,k,s,p)
                if k=='CUT123':series.append(b)
                if tj in (59.25,93.5):main.append(b)
        if tj in (59.25,93.5):
            for k,u in zip(K,section[j]):cuts3.append(pack('A100_3',code,tj,k,u))
    all_arrays[code]=d
    all_sections[code]=section-np.asarray(G)[None]
    errors[code]=err
print('cross-check',errors)
add=[]
for i,k in enumerate(K):
    c=all_sections['WE'][:,i,2][:,[3,5]]
    difference=c-all_sections['W'][:,i,2][:,[3,5]]-all_sections['E'][:,i,2][:,[3,5]]
    gap=np.linalg.norm(difference,axis=1).max()
    add.append(dict(cut=k,maximum_M_MNm=np.linalg.norm(c,axis=1).max(),peak_vector_residual_MNm=gap,relative=gap/np.linalg.norm(c,axis=1).max()))
extra=all_arrays['WE']-all_arrays['W']-all_arrays['E']
z=np.load(src(six/'C48/initial.npz'))
cases={'P100':six/'C48','P99':ptf/'P99','P101':ptf/'P101'}
for name in ['ES01_99','ES01_101','EC31_99','EC31_101']:cases[name]=home.parent/name/'out'
axes={a['job']:a for a in rows(home.parent/'C31_axis.csv')}
s6=[];matrix={}
for name,folder in cases.items():
    h=np.load(src(folder/'initial.npz'))
    if name=='P100':
        d=np.load(src(folder/(C+'_dS.npy')),mmap_mode='r');dp=np.load(src(folder/(T+'_dS.npy')),mmap_mode='r')
    else:
        with np.load(src(folder/'local.npz')) as a:d=a[C+'_dS'];dp=a[T+'_dS']
    baseline,pbase=get(h,'Gravity')
    for st in ('PT_BALANCE','Gravity',237,374):
        if isinstance(st,str):sig,pp=get(h,st);label=st;tj=''
        else:sig=baseline+d[st].astype(float)*1e-6;pp=pbase+dp[st,:,0,0].astype(float)*1e-6;label='WE';tj=st*.25
        for k in K[:4]:
            z=split(name,label,tj,k,sig,pp);s6.append(z)
            matrix[name,st,k]=z
            if k=='CUT123' and st==237:verify(z['E162_total_MPa'],float(axes[name]['total_S22_MPa']),1e-6)
save('A100_sections',cuts3);save('A100_layers',main);save('A100_series',series);save('superposition',add);save('seven_states',s6)
print('max vectors',max(a['relative']for a in add),'S22 peak err MPa',np.max(abs(extra[:,:,:,1])))
for a in main:
    if a['section']=='CUT123':print(a['case'],a['t_s'],[round(a[j],4)for j in ('N_inner_MN','N_outer_MN','N_pt_MN','N_total_MN','E162_mean_MPa','E162_linear_bend_MPa','E162_residual_MPa','E162_total_MPa')])
