"""Rebuild the input/output ledger and 112 m external static wind actions.
python -B reduce.py [<fresh-run directory>]. With no argument use archived text.
"""
import csv,hashlib,json,sys,math
from pathlib import Path
from collections import defaultdict
import numpy as np
dest=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def table(name,rows):
    with (dest/name).open('w',encoding='utf8',newline='') as fp:
        wr=csv.DictWriter(fp,list(rows[0]),lineterminator='\n')
        wr.writeheader();wr.writerows(rows)
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=1)+'\n','utf8')
archive=dest/'records.json'
if len(sys.argv)>1:
    result={}
    for p in (dest/'raw').glob('*/verified.json'):
        meta=json.loads(p.read_bytes())
        texts={}
        for file,digest in meta['outputs'].items():
            b=(p.parent/file).read_bytes()
            assert sha(b)==digest
            texts[file]=b.decode('ascii')
        result[meta['tag']]={'case':meta,'raw':texts}
    assert len(result)==114
    save(archive,dict(sorted(result.items())))
    # Preserve one common input set plus actual per-case differences. Unchanged
    # parent blade and airfoil tables are restored from the project archive.
    root=Path(sys.argv[1]);files={}
    for tag,q in result.items():
        for fn,dig in q['case']['inputs'].items():
            if q['case']['source'][fn]!=dig:
                b=(root/tag/fn).read_bytes()
                assert sha(b)==dig
                files[dig]=b.decode('utf8')
    save(dest/'changed_inputs.json',dict(sorted(files.items())))
result=json.loads(archive.read_bytes())
edits=json.loads((dest/'changed_inputs.json').read_bytes())
data={};checks=[];pieces=[]
for tag,rec in result.items():
    m=rec['case'];raw=rec['raw'];v=m['U_mps'];ex=m['exp'];yaw=m['yaw_deg'];az=m['azimuth_deg']
    for fn,sign in m['outputs'].items():assert sha(raw[fn].encode('ascii'))==sign
    for fn,sign in m['inputs'].items():
        if sign!=m['source'][fn]:assert sha(edits[sign].encode('utf8'))==sign
    assert 'OpenFAST terminated normally' in raw['openfast.log']
    text=raw['DTU_10MW_RWT.out'].splitlines()
    i=next(j for j,l in enumerate(text)if l.startswith('Time'))
    keys=text[i].split();units=dict(zip(keys,text[i+1].split()))
    rr=[dict(zip(keys,map(float,l.split())))for l in text[i+2:]if l.strip()]
    assert len(rr)==6 and all(len(row)==len(keys) for row in rr)
    assert np.isfinite([[row[k]for k in keys]for row in rr]).all()
    # Initial ElastoDyn reaction is not used. Verify that all later states agree.
    spread=max(np.ptp([r[k]for r in rr[1:]]) for k in keys if k!='Time')
    assert spread<1.e-4,(tag,spread)
    last=rr[-1]
    assert abs(last['RotSpeed'])<1e-6 and abs(last['Azimuth']-az)<.00003 and abs(last['NacYaw']-yaw)<.001
    assert all(last['BldPitch'+str(j)]==90 for j in (1,2,3))
    if v:assert abs(last['Wind1VelX']-v)<1e-3
    for k in ['TwrBsFxt','TwrBsFyt','TwrBsMxt','TwrBsMyt']:assert units[k]==('(kN)' if 'F' in k else '(kN-m)')
    data[(v,ex,yaw,az)]=(last,tag,units,spread)
geom=dest/'geometry.csv'
assert sha(geom.read_bytes())=='4d70f6399cfc7c8cf59ceff4d525fc82e3e372de8f04201b7207511c9367188a'
groups=defaultdict(list)
with geom.open(encoding='utf-8-sig') as fp:
    for t in csv.DictReader(fp):
        if t['part'].startswith(('FLANGE','SSEG')):groups[t['part']].append((float(t['z_m']),float(t['outer_diameter_m'])))
assert len(groups)==5 and list(groups.values())[0][0][0]==112. and list(groups.values())[-1][-1][0]==158.
Z=161.368806;rho=1.225
def drag(v,alpha,cd):
    # Piecewise linear outside diameter, analytical integration, then independent Gauss integration.
    y,w=np.polynomial.legendre.leggauss(12)
    f=m=fg=mg=0.;last=112.
    for name,points in groups.items():
        for (a,D0),(b,D1) in zip(points,points[1:]):
            assert abs(a-last)<1e-8 and b>a
            last=b
            A=(D1-D0)/(b-a);B=D0-a*A
            def integ(j):
                p=2*alpha+j+1
                return (b**p-a**p)/p
            k=.5*rho*cd*v*v/(Z**(2*alpha))
            part=k*(A*integ(1)+B*integ(0))
            f+=part;m+=k*(A*integ(2)+B*integ(1))-112.*part
            z=.5*(b+a)+.5*(b-a)*y
            q=.5*rho*cd*v*v*(z/Z)**(2*alpha)*np.interp(z,[a,b],[D0,D1])
            fg+=(.5*(b-a))*w@q;mg+=(.5*(b-a))*w@(q*(z-112))
    assert abs(f-fg)<1e-6 and abs(m-mg)<1e-4
    return (fg,mg)
for (v,alpha,yaw,az),(r,tag,units,spread) in sorted(data.items()):
    if not v:continue
    ref=data[0,.11,yaw,az][0]
    yawrad=math.radians(yaw)
    X= -7.1*math.cos(math.radians(5))
    arm=np.array([X*math.cos(yawrad),X*math.sin(yawrad),158+2.75+7.1*math.sin(math.radians(5))])
    def component(letter,axis):
        names=['RtAero'+letter+j+axis for j in 'xyz']
        assert all(units[k]==('(N)'if letter=='F' else '(N-m)')for k in names)
        return np.array([r[k]for k in names])
    F=component('F','i');M=component('M','i')
    Ferr=abs(np.linalg.norm(F)-np.linalg.norm(component('F','h')))
    Merr=abs(np.linalg.norm(M)-np.linalg.norm(component('M','h')))
    fbase=np.array([(r[k]-ref[k])*1000 for k in ('TwrBsFxt','TwrBsFyt')])
    mbase=np.array([(r[k]-ref[k])*1000 for k in ('TwrBsMxt','TwrBsMyt')])
    df=np.linalg.norm(F[:2]-fbase)
    dm=np.linalg.norm((M+np.cross(arm,F))[:2]-mbase)
    assert Ferr<2. and Merr<50. and df<3 and dm<500,(tag,Ferr,Merr,df,dm)
    checks.append(dict(tag=tag,frame_range=spread,hub_norm_F_N=Ferr,hub_norm_M_Nm=Merr,base_residual_F_N=df,base_residual_M_Nm=dm))
    R=M+np.cross(arm-np.array([0.,0.,112.]),F)
    for Cd in (.5,.7):
        dragN,dragNm=drag(v,alpha,Cd)
        # Convert OpenFAST inertial axes to the FE model's right-handed y,z,x order.
        mt=(R+np.array([0.,dragNm,0.]))[[1,2,0]]*1.e-6
        ft=(F+np.array([dragN,0.,0.]))[[1,2,0]]*1.e-6
        d=dict(tag=tag,U_mps=v,profile=alpha,yaw_deg=yaw,azimuth_deg=az,Cd=Cd,
          hub_streamwise_kN=F[0]*.001,hub_crosswind_kN=F[1]*.001,upper_drag_kN=dragN*.001,
          rotor_Mx_MNm=R[1]*1e-6,rotor_Mz_MNm=R[0]*1e-6,upper_Mx_MNm=dragNm*1e-6,
          Mx_MNm=mt[0],My_torsion_MNm=mt[1],Mz_MNm=mt[2],M_horizontal_MNm=np.hypot(mt[0],mt[2]),
          Fx_MN=ft[0],Fy_vertical_MN=ft[1],Fz_MN=ft[2],Q_horizontal_MN=np.hypot(ft[0],ft[2]))
        pieces.append(d)
assert len(pieces)==156
summary=[]
for Cd in (.5,.7):
    for v in (25,56,70):
        sub=[r for r in pieces if r['Cd']==Cd and r['U_mps']==v and r['profile']==.11]
        assert len(sub)==(36 if v==56 else 20)
        for yaw in sorted({q['yaw_deg']for q in sub}):
            group=[r for r in sub if r['yaw_deg']==yaw]
            mn,mx=[op(group,key=lambda q:q['M_horizontal_MNm'])for op in (min,max)]
            summary.append(dict(Cd=Cd,speed_mps=v,yaw_deg=yaw,minimum_MNm=mn['M_horizontal_MNm'],maximum_MNm=mx['M_horizontal_MNm'],
                 az_at_max=mx['azimuth_deg'],Mx_at_max_MNm=mx['Mx_MNm'],Mz_at_max_MNm=mx['Mz_MNm'],upper_Mx_MNm=mx['upper_Mx_MNm']))
table('actions.csv',pieces);table('azimuth.csv',summary);table('balance.csv',checks)
record=dict(cases=len(data),no_wind=36,wind=78,checks={k:max(x[k]for x in checks)for k in list(checks[0])[1:]})
save(dest/'checks.json',record);print(record)
for s in summary[:19]:print(*(round(q,5) for q in s.values()))
for s in pieces:
    if s['profile']==0 and s['Cd']==.5:print(s['U_mps'],s['hub_streamwise_kN'],s['M_horizontal_MNm'])
