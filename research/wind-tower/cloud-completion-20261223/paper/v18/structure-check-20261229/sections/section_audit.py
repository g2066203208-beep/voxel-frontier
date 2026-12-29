"""Audit A100 nominal rings, FE polygons, sensitivities and flange thickness hypothesis.
Python >=3.9, standard library. Input files are read only. No Abaqus call or external write.
Run python -B section_audit.py [path/to/NEW21_pilot_20261226].
"""
from pathlib import Path
from math import pi, sqrt, atan2, hypot, cos, sin, isclose
from collections import defaultdict
from hashlib import sha256
import csv, json, re, sys
OUT=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else OUT.parent
if not __debug__: raise RuntimeError("Validation needs assertions. Disable Python -O")
manifest={}
def read(name):
    raw=(ROOT/name).read_bytes()
    manifest[name]=dict(sha256=sha256(raw).hexdigest(),size=len(raw))
    return raw.decode('utf-8-sig')
def table(name):
    return list(csv.DictReader(read(name).splitlines()))
def emit(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        for row in rows:
            w.writerow({k:format(v,'.12g') if isinstance(v,float) else v for k,v in row.items()})
def near(a,b,ab=1e-7,rel=1e-7):
    assert isclose(a,b,abs_tol=ab,rel_tol=rel),(a,b)
def part(txt,key):
    src=txt.split('*Part, name='+key+'\n')[1].split('*End Part')[0]
    mat=src.split('*Solid Section, elset=SET_ALL, material=')[1].split('\n')[0]
    props=txt.split('*Material, name='+mat+'\n')[1].split('*Material,')[0]
    E=float(props.split('*Elastic\n')[1].split(',')[0])/1e9
    rho=float(props.split('*Density\n')[1].split(',')[0])
    move=txt.split('*Instance, name='+key+'-1, part='+key+'\n')[1].split('\n')[0]
    x0,y0,z0=map(float,move.split(','))
    assert x0==z0==0
    ring=defaultdict(lambda:defaultdict(list))
    for row in src.split('*Node\n')[1].split('*')[0].splitlines():
        label,x,y,z=map(float,row.split(','))
        # Every ray has an inner and outer node, and C31 has a midwall node.
        # Never infer thickness by subtracting extreme radii belonging to different rays.
        a=round(atan2(z,x)/(2*pi)*48)%48
        assert abs(x*sin(a*pi/24)-z*cos(a*pi/24))<1e-6
        ring[y+y0][a].append((hypot(x,z),x,z))
    for r in ring.values():
        assert len(r) in (24,48)
        for nodes in r.values():
            assert len(nodes)==(3 if key=='CSEG_31' else 2)
            nodes.sort()
    return ring,mat,E,rho
def face(r,k):
    return [r[a][k][1:] for a in sorted(r)]
def midpoint(a,b):
    return [((x+X)*.5,(z+Z)*.5) for (x,z),(X,Z) in zip(a,b)]
def poly(v):
    # Polygon formula: area, Ix, Iz. Returns origin values at the tower axis.
    A=Ix=Iz=0.
    for (x,z),(X,Z) in zip(v,v[1:]+v[:1]):
        cross=x*Z-X*z
        A+=cross/2
        Ix+=cross*(z*z+Z*Z+z*Z)/12
        Iz+=cross*(x*x+X*X+x*X)/12
    assert A>0
    return A,Ix,Iz
def exact(o,i):
    A,Ix,Iz=[a-b for a,b in zip(poly(o),poly(i))]
    near(Ix,Iz,1.e-5,1.e-5)
    D=2*max(hypot(*e) for e in o)
    return A,(Ix+Iz)*.5,(Ix+Iz)/D
def radii(v):
    rr=[hypot(*e) for e in v]
    corners=[r for r in rr if max(rr)-r<1e-5]
    assert len(corners) in (24,48)
    if len(corners)<len(v):
        for j,r in enumerate(rr):
            if max(rr)-r>=1e-5:
                k=midpoint([v[j-1]],[v[(j+1)%len(v)]])[0]
                assert hypot(v[j][0]-k[0],v[j][1]-k[1])<1.e-6
    return 2*sum(corners)/len(corners),len(corners)
def annulus(D,d):
    A=pi*(D*D-d*d)/4
    I=pi*(D**4-d**4)/64
    return A,I,2*I/D
def deriv(D,d,alpha):
    t=(D-d)*.5
    kA=2*t*(D*alpha-d*(alpha-2))/(D*D-d*d)
    kI=4*t*(D**3*alpha-d**3*(alpha-2))/(D**4-d**4)
    kW=kI-t*alpha/D
    ref=annulus(D,d)
    h=1.e-5
    plus=annulus(D+alpha*t*h,d+(alpha-2)*t*h)
    minus=annulus(D-alpha*t*h,d-(alpha-2)*t*h)
    for k,p,m,y in zip((kA,kI,kW),plus,minus,ref):
        near(k,(p-m)/(2*h*y),1.e-8,1.e-8)
    return kA,kI,kW
B='paper_v18_20261227/load_path/'
L='stage2_joint_20261227/localE_20261228/'
gb={ (r['part'],r['section']):r for r in table(B+'section_geometry.csv') }
ctrl={r['part']:r for r in table('stage2_transfer_20261229/events.csv') if r['case']=='WE' and r['selection']=='fixed_237'}
refdeck=json.loads(read(B+'sources.json'))
geometry=[]; derivs=[]; trial=[]; check=[]; paxis={}
for scheme,path in [('L3S24','operating_20261226/run.inp'),('L6S48','stage1_synthesis_20261226/run.inp')]:
    txt=read(path).replace('\r\n','\n')
    assert manifest[path]['sha256']==refdeck['../'+path]
    for key,cut in [('CSEG_31','CUT123'),('SSEG_01','CUT127')]:
        rings,mat,E,rho=part(txt,key)
        ys=sorted(rings,reverse=(key=='CSEG_31'))
        assert len(ys)==5
        y0,y1=ys[:2]
        O=face(rings[y0],-1); U=face(rings[y0],0)
        t0=.5*(radii(O)[0]-radii(U)[0])
        profiles=[]
        for y in ys:
            profiles.append((y,radii(face(rings[y],-1))[0],radii(face(rings[y],0))[0]))
        for section,y,o,i in [('edge',y0,O,U),(cut,(y0+y1)/2,midpoint(O,face(rings[y1],-1)),midpoint(U,face(rings[y1],0)))]:
            D,n=radii(o);d,nn=radii(i)
            assert n==nn==(48 if key=='CSEG_31' else 24)
            t=(D-d)/2
            f=(ys[-1]-y)/(ys[-1]-y0)
            A,I,W=annulus(D,d)
            Ap,Ip,Wp=exact(o,i)
            q=2*pi/n
            near(Ap/A,sin(q)/q,2e-6,2e-6)
            near(Ip/I,sin(q)/q*(2+cos(q))/3,2e-6,2e-6)
            for x,label in [(D,'outer_D_m'),(d,'inner_d_m'),(A,'area_m2'),(W,'W_m3')]:
                near(x,float(gb[key,section][label]),8e-6,1.e-5)
            geometry.append(dict(scheme=scheme,part=key,section=section,material=mat,height_m=y,rays=len(o),vertices=n,
                D_m=D,d_m=d,wall_mm=t*1000,E_GPa=E,rho_kg_m3=rho,A_circle_m2=A,I_circle_m4=I,W_circle_m3=W,
                A_polygon_m2=Ap,I_polygon_m4=Ip,W_polygon_m3=Wp,W_polygon_minus_circle_pct=100*(Wp/W-1)))
            for name,alpha in [('outer_fixed',0),('mean_fixed',1),('inner_fixed',2)]:
                kA,kI,kW=deriv(D,d,alpha)
                if alpha==0: near(kW,float(gb[key,section]['dlogW_dlogt_fixedD']),2e-6)
                derivs.append(dict(scheme=scheme,part=key,section=section,condition=name,kA=kA,kI=kI,kW=kW,
                    fixedMoment_local_stress_slope=-kW,linear_taper_weight=f,
                    kW_wrt_edge_t=kW*t0/t*f,fixedMoment_stress_slope_wrt_edge_t=-kW*t0/t*f))
            if section==cut and scheme=='L3S24':
                e=ctrl[key];N=abs(float(e['N_MN']));M=float(e['M_MNm']);sp=float(e['delta_S22_absmax_signed_MPa'])
                sc=N/A+M/W;sg=N/Ap+M/Wp
                near(sc,float(e['nominal_MPa']),3e-5,1.e-5)
                check.append(dict(part=key,section=section,frame_s=float(e['t_common_s']),absDeltaN_MN=N,deltaM_MNm=M,
                    signed_local_deltaS22_MPa=sp,nominal_circle_MPa=sc,nominal_polygon_MPa=sg,
                    abs_ratio_circle=abs(sp)/sc,abs_ratio_polygon=abs(sp)/sg,ip_element=e['element']))
        if scheme=='L6S48':
            def volume(delta,alpha):
                V=0
                def rings_at(y,D,d):
                    u=delta*(ys[-1]-y)/(ys[-1]-y0)
                    return D+u*alpha,d+u*(alpha-2)
                for row,nextrow in zip(profiles,profiles[1:]):
                    D,d=rings_at(*row);B1,b=rings_at(*nextrow)
                    V+=pi/12*abs(nextrow[0]-row[0])*(D*D+D*B1+B1*B1-d*d-d*b-b*b)
                return V
            D,d=profiles[0][1:]
            W=annulus(D,d)[2];Wcut=annulus(*[(u+v)/2 for u,v in zip(profiles[0][1:],profiles[1][1:])])[2]
            for name,alpha in [('outer_fixed',0),('mean_fixed',1),('inner_fixed',2)]:
                for eps in [-.01,-.005,.005,.01]:
                    dt=eps*t0;u=dt*(ys[-1]-(y0+y1)/2)/(ys[-1]-y0)
                    w=annulus(D+alpha*dt,d+(alpha-2)*dt)[2]
                    wc=annulus((D+profiles[1][1])/2+alpha*u,(d+profiles[1][2])/2+(alpha-2)*u)[2]
                    dm=(volume(dt,alpha)-volume(0,alpha))*rho
                    trial.append(dict(part=key,condition=name,edge_change_pct=eps*100,edge_t_mm=(t0+dt)*1000,
                        outer_radius_delta_mm=alpha*dt*500,inner_radius_delta_mm=(alpha-2)*dt*500,
                        W_edge_pct=(w/W-1)*100,W_cut_pct=(wc/Wcut-1)*100,
                        fixedMoment_cut_bending_stress_pct=(Wcut/wc-1)*100,
                        mass_delta_nominal_kg=dm,mass_delta_polygon_kg=dm*sin(q)/q,
                        flange_outer_margin_mm=(4.97-D-alpha*dt)*500))
emit('sections.csv',geometry); emit('derivatives.csv',derivs); emit('geometry_trials.csv',trial); emit('nominal_check.csv',check)

# Recalculate the 52 common responses directly from the archived seven-state peak table.
ver=json.loads(read(L+'summary/verify.json'))
pk={(r['job'],r['metric']):r for r in table(L+'summary/peaks.csv')}
sref={(r['variable'],r['metric']):r for r in table(L+'summary/sensitivity.csv')}
common=set.intersection(*[{a[1] for a in pk if a[0]==j} for j in ver['all_cases']])
assert len(common)==ver['n_common']==52
new=[]
for v,levels in ver['inputs'].items():
    for m in sorted(common):
        rows=[pk[j,m] for j in [levels['99'],'P100',levels['101']]]
        lo,base,hi=[float(row['value']) for row in rows]
        den=base*.02
        val=(hi-lo)/den if den else ''
        if den: near(val,float(sref[v,m]['S_center']),2e-8)
        else: assert sref[v,m]['S_center']=='' and lo==hi==0
        new.append(dict(variable=v,metric=m,low=lo,reference=base,high=hi,k=val,
            low_s=rows[0]['t_s'],ref_s=rows[1]['t_s'],high_s=rows[2]['t_s'],
            low_loc=rows[0]['point'],ref_loc=rows[1]['point'],high_loc=rows[2]['point']))
assert sum(x['k']!='' for x in new)==144
emit('seven_state_check.csv',new)
# Fixed column through the plate. It is a stress decomposition, not a plastic solution.
plate={r['state']:r for r in table(B+'plate_fixed_columns.csv') if r['scheme']=='L6S48' and r['column']=='5018' and r['zone']=='inner'}
g=plate['G']
mom0=float(g['m_tt_kNm_per_m'])
b0=float(g['bend_tt_surface_MPa'])
a0=float(g['mem_tt_MPa'])
assert mom0<0 and b0<0 and a0<0
cases=[]
for name,r in plate.items():
    assert r['r_m']==g['r_m'] and r['azimuth_deg']==g['azimuth_deg']
    mom=float(r['m_tt_kNm_per_m'])
    b=float(r['bend_tt_surface_MPa'])
    a=float(r['mem_tt_MPa'])
    near(b,mom*.6,2e-5)
    assert mom<0 and b<0 and a<0
    k=sqrt(mom/mom0)
    cases.append(dict(scheme='L6S48',column=r['column'],r_m=r['r_m'],azimuth_deg=r['azimuth_deg'],
        state=name,moment_tt_kNm_per_m=mom,membrane_tt_MPa=a,bending_tt_upper_MPa=b,
        source_ip_VM_MPa=r['VM_ip_MPa'],G_upper_linearized_tt_MPa=a0+b0,
        constantMoment_restore_bending_only_mm=k*100,
        fixed_Nm_estimate_upper_linearized_tt_MPa=a/k+b/(k*k)))
emit('plate_probe.csv',cases)
probe=next(e for e in cases if e['state']=='WE_237')['constantMoment_restore_bending_only_mm']
assert round(probe,3)==103.844
# Optional independent read-only input audit, before judgement on any solver result.
F='stage2_isolation_20261229/'
if (ROOT/F/'F103844'/'run.inp').is_file():
    info=json.loads(read(F+'inputs.json'))
    near(probe,info['trial_mm'],1e-6)
    modified=read(F+'F103844/run.inp').replace('\r\n','\n')
    assert manifest[F+'F103844/run.inp']['sha256']==info['case_sha256']
    def splitplate(text):
        prefix,block=text.split('*Part, name=FLANGE_SOLID\n*Node\n')
        rows,suffix=block.split('*',1)
        return prefix,rows.splitlines(),suffix
    pre,pn,post=splitplate(txt)
    p2,qn,q2=splitplate(modified)
    assert pre==p2 and post==q2 and len(pn)==len(qn)==18144
    changed=0
    for line,trial_line in zip(pn,qn):
        n,x,y,z=map(float,line.split(','))
        m,x1,y1,z1=map(float,trial_line.split(','))
        near(x,x1,1.e-9,1.e-9);near(z,z1,1.e-9,1.e-9)
        assert n==m
        r=hypot(x,z)
        w=max(0,min(1,(1.9-r)/.08))
        expected=y-(probe-100)/1000*w*(1-y/.100000001)
        near(expected,y1,2.e-8,1.e-9)
        changed+=abs(y1-y)>1e-9
    assert changed==6480
# Check archived jobs against published inventories.
prior=table('stage2_joint_20261227/transition_test/native_jobs.csv')
assert len(prior)==7 and sum(int(r['four_steps']) for r in prior)==28
assert all(r['dc_ok']==r['solved']==r['verified']=='True' and int(r['errors'])==0 for r in prior)
jobs=table(L+'native_results.csv')
assert len(jobs)==4 and all(r['complete']=='native Abaqus/Standard complete' and int(r['errors'])==0 for r in jobs)
mat=table('stage2_material_20261227/mat_initial.csv')
peq={r['model']:float(r['PEEQ_max']) for r in mat if r['step']=='PT_BALANCE'}
near((1-peq['Q420N']/peq['Q355'])*100,37.08,.01)
other=table('stage2_material_20261227/mat_ratios.csv')
assert {r['step'] for r in other}=={'W_114','E_D05','WE_114_D05'}
read(L+'balanceA100/differences.csv')
read('stage2_transfer_20261229/mesh.csv')
read('stage2_joint_20261227/bearing_112/BEARING_REVIEW.md')
read('stage2_joint_20261227/transition_test/TRANSITION_RESULT.md')
read('stage2_transfer_20261229/meeting24/tasks.psv')

# Geometry scenarios for D-frozen conical walls. They are arithmetic comparisons only.
shapes=[]
for key in ('SSEG_01','CSEG_31'):
    rings,mat,E,rho=part(txt,key)
    ys=sorted(rings,reverse=(key=='CSEG_31'))
    D=[radii(face(rings[y],-1))[0] for y in ys]
    d=[radii(face(rings[y],0))[0] for y in ys]
    t=[(u-v)*500 for u,v in zip(D,d)]
    x=[(y-ys[0])/(ys[-1]-ys[0]) for y in ys]
    n=radii(face(rings[ys[0]],-1))[1]
    q=2*pi/n
    def vol(m):
        return sum(pi/12*abs(ys[j+1]-ys[j])*(D[j]**2+D[j]*D[j+1]+D[j+1]**2
            -m[j]**2-m[j]*m[j+1]-m[j+1]**2) for j in range(4))
    def wc(m):
        return annulus(.5*(D[0]+D[1]),.5*(m[0]+m[1]))[2]
    if key=='SSEG_01':
        variants={'A100':t,'S40_end_taper':[v+(40-t[0])*(1-u) for v,u in zip(t,x)],'S40_constant':[40.]*5}
    else:
        # Mid-wall formwork family, endpoints are not moved. Use a 2% variation
        # only as a numerical scale. Neither dimension is an approved detail.
        variants={'A100':t}
        for sign in (-1,1):
            variants['C_mid_{:+d}pct'.format(sign*2)]=[v+sign*.02*t[2]*4*u*(1-u) for v,u in zip(t,x)]
    for label,tp in variants.items():
        newd=[a-b/500 for a,b in zip(D,tp)]
        shapes.append(dict(part=key,analytic_case=label,flange_end_mm=tp[0],quarter_mm=tp[1],mid_mm=tp[2],three_quarter_mm=tp[3],opposite_end_mm=tp[4],
          flange_end_change_mm=tp[0]-t[0],opposite_end_change_mm=tp[4]-t[4],
          Wcut_change_pct=100*(wc(newd)/wc(d)-1),fixedM_bending_change_pct=100*(wc(d)/wc(newd)-1),
          delta_mass_continuous_kg=rho*(vol(newd)-vol(d)),delta_mass_polygon_kg=rho*(vol(newd)-vol(d))*sin(q)/q))
emit('wall_options.csv',shapes)
# Source values from the current reference deck, not inferred site properties.
assert '*Material, name=STRAND_1860' in txt and '*Material, name=C70' in txt
def elastic(name):
    return float(txt.split('*Material, name='+name+'\n')[1].split('*Elastic\n')[1].split(',')[0])/1.e9
near(elastic('C65'),36.5);near(elastic('C70'),37.0);near(elastic('STRAND_1860'),195.0)
inp=txt.split('*Initial Conditions, type=STRESS\nPT_36X15P2-1.SET_PT_ALL_ELEMS,')[1]
sig=float(inp.split(',')[0])/1e6
area=float(txt.split('*Solid Section, elset=SET_PT_ALL_GEOM, material=STRAND_1860\n')[1].split(',')[0])*1e6
near(sig,1280);near(area,1120)
nt=36
pt=[]
for j,k in zip(['P99','P100','P101'],[.99,1,1.01]):
    pt.append(dict(job=j,sigma0_MPa=sig*k,area_per_tendon_mm2=area,ideal_input_MN=sig*k*area*nt/1.e6,
            PT_balance_MN=float(pk[j,'PT_BALANCE_PT_MN']['value']),gravity_MN=float(pk[j,'Gravity_PT_MN']['value']),
            C31_P1_MPa=float(pk[j,'C31_tension_MPa']['value']),C31_P1_time_s=float(pk[j,'C31_tension_MPa']['t_s'])))
emit('prestress.csv',pt)
if (ROOT/F/'F103844'/'verified_solve.json').is_file() and (ROOT/F/'F103844'/'run.inp').is_file():
    receipt=json.loads(read(F+'F103844/verified_solve.json'))
    assert receipt['status']=='native Abaqus/Standard complete' and receipt['errors']==0
    assert receipt['completed_dynamic_increments']==26999 and receipt['input_sha256']==info['case_sha256']
    assert receipt['warnings_match_reference'] and receipt['warnings_during_analysis']==0
    sta=read(F+'F103844/run.sta')
    assert receipt['sta_sha256']==manifest[F+'F103844/run.sta']['sha256'] and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta

(OUT/'input_hashes.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
print('Validated %d inputs, %d sections, %d derivatives, %d cases of geometry only, 144 defined sensitivities.'%(len(manifest),len(geometry),len(derivs),len(trial)))
print('No solver run. Fixed-line, constant-moment plate hypothesis %.6f mm.'%probe)
