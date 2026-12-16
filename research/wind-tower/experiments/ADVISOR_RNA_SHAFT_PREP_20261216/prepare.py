"""Construct isolated native R57 RNA shaft/hinge candidates. No solver.
Do not overwrite or alter full tower, or treat these decks as Data Checked.
"""
import json,re,hashlib,math
from pathlib import Path
import numpy as np
source=next(Path('baseline').rglob('R57_EQ04.inp'))
topfile=next(Path('topology').rglob('topology.json'))
out=Path('shaft-pilot');out.mkdir(exist_ok=False)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
top=json.loads(topfile.read_text())
assert sha(source)==top['inp_sha256']
p=top['parts']['RNA_FLEX_DPM'];nd={int(k):np.array(v,float) for k,v in p['nodes'].items()}
assert len(nd)==308 and top['instances']['RNA_FLEX_DPM-1']['placement']==[]
raw=source.read_text(encoding='utf8')
m=re.search(r'(?ims)^\*Part,\s*name=RNA_FLEX_DPM[^\r\n]*\r?\n.*?^\*End Part[^\r\n]*',raw)
assert m
part=m.group(0)
assert len(re.findall(r'(?im)^\*Beam General Section\b',part))==150
assert len(re.findall(r'(?im)^\*Mass\b',part))==155
assert len(re.findall(r'(?im)^\*Rotary Inertia\b',part))==155
assert not re.search(r'(?im)^\*Include\b',part)
# Retain original part data and native orientation references verbatim.
# Fail closed if any original material or orientation definition is external.
mats=set(re.findall(r'(?im)^\*(?:Beam Section|Beam General Section)[^\r\n]*\bmaterial\s*=\s*([^,\r\n]+)',part))
assert not mats,mats
orient_refs={s.strip().upper() for s in re.findall(r'(?im)^\*[^*\r\n][^\r\n]*\borientation\s*=\s*([^,\r\n]+)',part)}
orient_defs={s.strip().upper() for s in re.findall(r'(?im)^\*Orientation[^\r\n]*\bname\s*=\s*([^,\r\n]+)',part)}
assert orient_refs<=orient_defs,(orient_refs,orient_defs)
blocks=top['RNA_keyword_blocks']
rig=[x for x in blocks if x['part']=='RNA_FLEX_DPM' and x['header'].upper()=='*NSET, NSET=RNA_RIGID']
assert len(rig)==1
rigid={int(x) for x in ','.join(rig[0]['data']).split(',') if x.strip()}
assert rigid=={900001,900002,100001,101001,102001,200001,201001,202001}
root=sorted(rigid-{900001,900002})
mpc=[x for x in blocks if x['header'].upper()=='*MPC']
assert len(mpc)==1 and len(mpc[0]['data'])==150
for l in mpc[0]['data']:
    k,a,b=[x.strip() for x in l.split(',')]
    assert k.upper()=='BEAM'
    assert a.startswith('RNA_FLEX_DPM-1.') and b.startswith('RNA_FLEX_DPM-1.')
    assert int(a.split('.')[-1]) not in rigid and int(b.split('.')[-1]) not in rigid
hub=nd[900001];nac=nd[900002]
# Use declared 5-degree shaft tilt and existing blade geometry. The mass
# centroid-to-hub line is a check, not a geometrically exact shaft axis.
axis=np.array([0.,-math.sin(math.radians(5)),math.cos(math.radians(5))])
centerline=(nac-hub)/np.linalg.norm(nac-hub)
angle=math.degrees(math.acos(float(np.clip(axis@centerline,-1,1))))
assert angle<1,angle
e2=np.array([1.,0.,0.])
assert abs(axis@e2)<1e-12
def line(a):return ', '.join(f'{x:.15g}' for x in a)
# All original element, mass and inertia data remain in the exact native part.
# Extra bearing node is massless; hub mass/inertia belong to rotor; nacelle
# mass/inertia remain stator. Coincident connector endpoints allow spin only.
common=f"""*Heading
** ISOLATED R57 RNA HINGE CANDIDATE - NO DATACHECK OR SOLUTION
** Model generated from exact original RNA part; not a full tower deck.
{part}
*Assembly, name=Assembly
*Instance, name=RNA_FLEX_DPM-1, part=RNA_FLEX_DPM
*End Instance
*Node
9900001, {line(hub)}
*Nset, nset=STATOR_BEARING
9900001,
*Nset, nset=NACELLE_RP, instance=RNA_FLEX_DPM-1
900002,
*Nset, nset=HUB_RP, instance=RNA_FLEX_DPM-1
900001,
*Nset, nset=ROTOR_ROOT_TIES, instance=RNA_FLEX_DPM-1
{', '.join(map(str,root))}
*Nset, nset=TIP_MONITORS, instance=RNA_FLEX_DPM-1
100051, 101051, 102051
*Rigid Body, ref node=NACELLE_RP, tie nset=STATOR_BEARING
*Rigid Body, ref node=HUB_RP, tie nset=ROTOR_ROOT_TIES
*MPC
{chr(10).join(mpc[0]['data'])}
*Element, type=CONN3D2, elset=SHAFT_HINGE
9900001, 9900001, RNA_FLEX_DPM-1.900001
*Orientation, name=SHAFT_LOCAL
{line(axis)}, {line(e2)}
*Connector Section, elset=SHAFT_HINGE
HINGE
SHAFT_LOCAL, SHAFT_LOCAL
*End Assembly
*Boundary
NACELLE_RP, 1, 6, 0.
*Amplitude, name=SPIN_RAMP, time=STEP TIME
0., 0., 0.5, 1., 10., 1.
"""
# 9.6 rpm is the high-wind running speed used for a numerical spin test.
# This is not a replication of transient control or actual rotating wind.
omega=9.6*2*math.pi/60
spin=f"""*Step, name=SPIN_TEST, nlgeom=YES, inc=20000
*Dynamic
0.005, 10., 1.e-8, 0.01
*Connector Motion, type=VELOCITY, amplitude=SPIN_RAMP
SHAFT_HINGE, 4, {omega:.15g}
*Output, field, number interval=200
*Node Output
U, UR, V, A, RF, RM
*Element Output, elset=SHAFT_HINGE
CU, CTF
*Output, history, frequency=1
*Element Output, elset=SHAFT_HINGE
CUR1, CVR1, CTM1, CRM1
*Node Output, nset=NACELLE_RP
U, UR, RF, RM
*Node Output, nset=HUB_RP
U, UR, V
*End Step
"""
gravity="""*Step, name=LOCKED_GRAVITY, nlgeom=YES, inc=1000
*Static
0.05, 1., 1.e-8, 0.1
*Connector Motion, type=DISPLACEMENT
SHAFT_HINGE, 4, 0.
*Dload
, GRAV, 9.81, 0., -1., 0.
*Output, field, frequency=1
*Node Output
U, UR, RF, RM
*End Step
"""
files=[]
for tag,s in [('RNA_SHAFT_SPIN_ONLY',common+spin),('RNA_SHAFT_GRAVITY_SPIN',common+gravity+spin)]:
    f=out/(tag+'.inp');f.write_text(s,encoding='utf8')
    assert part in s
    assert s.count('*Rigid Body, ref node=')==2
    assert len(re.findall(r'(?im)^\*Connector Section\b',s))==1
    assert all(l in s for l in mpc[0]['data'])
    files.append({'file':f.name,'sha256':sha(f),'bytes':f.stat().st_size})
# Handoff contract: native data check first, then isolated kinematic checks.
receipt={'source_sha256':sha(source),'source_topology_sha256':sha(topfile),'native_part_sha256':hashlib.sha256(part.encode('utf8')).hexdigest(),'original_nodes':308,'beam_sections':150,'mass_features':155,'rotary_inertia_features':155,'retained_MPC_count':150,'new_massless_bearing_node':9900001,'rotor_tie_nodes':root,'nacelle_reference':900002,'hub_reference':900001,'axis':axis.tolist(),'centroid_line_angle_deg':angle,'test_angular_speed_rad_s':omega,'status':'STATIC_PREPARATION_ONLY_NO_DATACHECK','files':files,'limitations':['No full tower coupling in these isolated tests.','No aerodynamic load or generator-torque model in the isolated tests.','Original damping and inertia retained; rotating-dynamics implications still require verification.','Rotation sign, connector output names, gravity transition and numerical stability must be checked in native Abaqus.','The test does not establish production full-tower rotating geometry or final dynamic load mapping.'],'official_references':['https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-c-connectiontypedesc-hinge.htm','https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-connectorsection.htm','https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-connectormotion.htm','https://docs.software.vt.edu/abaqusv2025/English/SIMACAEOUTRefMap/simaout-c-std-wholeelementvariables.htm']}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print('SHAFT_PREPARATION',json.dumps(receipt),flush=True)
