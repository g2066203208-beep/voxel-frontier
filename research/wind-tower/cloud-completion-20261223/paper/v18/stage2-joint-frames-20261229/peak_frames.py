"""Read preserved Abaqus histories. No ODB writes. Maxima within each component and saved frame."""
from pathlib import Path as P
import csv,json,hashlib,math
import numpy as np
H=P(__file__).resolve().parent;OP=H.parent/'operating_20261226'
def save(n,rows):
    with (H/n).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
keys={'steel_MPa':('SSEG_01','VM_max_MPa'),'C31_t_MPa':('CSEG_31','S1_max_MPa'),'C31_c_abs_MPa':('CSEG_31','S3_min_MPa'),'inner_MPa':('FLANGE_R_LT_2P35','VM_max_MPa'),'outer_MPa':('FLANGE_R_GE_2P35','VM_max_MPa')}
sources={};full=[];events=[];locations=[]
for load,name in [('W','W_114'),('E','E_D05'),('WE','WE_114_D05')]:
    d=OP/name
    def rows(f):
        p=d/(f+'.csv')
        sources[str(p.relative_to(OP).as_posix())]=hashlib.sha256(p.read_bytes()).hexdigest()
        with p.open(encoding='utf-8-sig') as s: yield from csv.DictReader(s)
    grid={}
    def put(r,k,v):
        i=int(r['frame']);t=float(r['t_s'])
        a=grid.setdefault(i,dict(load=load,frame=i,job_t_s=t,common_t_s=t+(30 if load=='E' else 0)))
        assert abs(a['job_t_s']-t)<1e-5 and k not in a
        a[k]=float(v)
    for r in rows('region_stress_frames'):
        for k,(reg,var) in keys.items():
            if r['region']==reg:put(r,k,abs(float(r[var])) if k=='C31_c_abs_MPa' else r[var])
    geo=H.parent/'NEW21_I8R_R05_A100/geometry/geometry.npz'
    sources['geometry/geometry.npz']=hashlib.sha256(geo.read_bytes()).hexdigest()
    masks=np.load(geo)['FLANGE_IP_RADIUS'].reshape(-1)<2.35
    gs=d/'FLANGE_SOLID_G.npy'; ds=d/'FLANGE_SOLID_dS.npy'
    for q in (gs,ds):
        h=hashlib.sha256()
        with q.open('rb') as fp:
            for block in iter(lambda:fp.read(1048576),b''):h.update(block)
        sources[q.relative_to(OP).as_posix()]=h.hexdigest()
    g=np.load(gs).astype(float).reshape(-1,6)
    dyn=np.load(ds,mmap_mode='r')
    assert len(masks)==len(g)==6912*8
    for i,j in enumerate(dyn):
        a,b,c,u,v,w=((g+j.reshape(-1,6))/1e6).T
        vm=np.sqrt(.5*((a-b)**2+(a-c)**2+(b-c)**2)+3*(u*u+v*v+w*w))
        grid[i]['inner_MPa']=float(vm[masks].max());grid[i]['outer_MPa']=float(vm[~masks].max())
    for r in rows('ring_history'):
        if r['ring']=='R46_36_U':put(r,'top_U_m',math.hypot(float(r['U1_rel_m']),float(r['U3_rel_m'])))
    for r in rows('section_resultants'):
        if r['cut']=='CUT125':put(r,'M112_MNm',math.hypot(float(r['delta_Mx_Nm']),float(r['delta_Mz_Nm']))/1e6)
    for r in rows('PT_stress_frames'):put(r,'PT_MN',r['sum_axial_force_MN'])
    data=[grid[k] for k in range(len(grid))]
    cols=list(keys)+['PT_MN','top_U_m','M112_MNm']
    assert all(set(a)==set(cols+['load','frame','job_t_s','common_t_s']) for a in data)
    full+=data;peaks={k:max(data,key=lambda a:a[k]) for k in cols}
    check=0
    for r in rows('critical_stress_peaks'):
        for col,(reg,var) in keys.items():
            if r['region']==reg and r['metric']==var:
                p=peaks[col]
                assert int(r['frame'])==p['frame'] and abs(abs(float(r['value_MPa']))-p[col])<1e-5
                locations.append(dict(load=load,quantity=col,region=reg,element=r['element'],ip=r['ip'],t_s=p['common_t_s'],value_signed_MPa=r['value_MPa']))
                check+=1
    assert check==5
    watch=sorted(set([x['frame'] for x in peaks.values()]+[i['frame'] for i in data if i['common_t_s'] in [59.25,60.5,93.5]]))
    for i in watch:
        d0=data[i];pk=' '.join(k for k in cols if peaks[k]['frame']==i)
        events.append(dict(peak_fields=pk,**d0))
        if load=='WE':print(i,d0['common_t_s'],pk,[round(d0[k],5) for k in cols])
    print(load,len(data),[peaks[k]['common_t_s'] for k in cols])
save('history3.csv',full);save('coincident.csv',events);save('locations.csv',locations)
(H/'history_hashes.json').write_text(json.dumps(sources,indent=2,sort_keys=True))
