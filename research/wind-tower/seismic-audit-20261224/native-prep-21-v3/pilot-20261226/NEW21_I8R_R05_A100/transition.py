"""Summarize coincident, signed section outputs near the transition. No interpolation."""
import csv,math,json,pathlib
v=pathlib.Path('verified')
res=json.load(open('pilot_results.json'))
assert len({r[2] for r in res['critical_fields']})==1
frame=res['critical_fields'][0][2]
def rows(s):
    with open(v/(s+'.csv'),newline='') as f:yield from csv.DictReader(f)
cuts=[]
for r in rows('section_resultants'):
    if int(r['frame'])!=frame or r['part'] not in ['SSEG_01','CSEG_31','FLANGE_SOLID']:continue
    x,z=[float(r['delta_'+k+'_Nm'])*1e-6 for k in ('Mx','Mz')]
    cuts.append(dict(cut=r['cut'],part=r['part'],height_m=float(r['height_m']),dMx_MNm=x,dMz_MNm=z,dM_horizontal_MNm=math.hypot(x,z)))
assert len(cuts)==11
pt=[float(r['sum_axial_force_MN']) for r in rows('PT_stress_frames')]
assert len(pt)==601
rot={}
for r in rows('joint_ring_differences'):
    k=r['pair']
    a=math.hypot(float(r['dtheta_X_rad']),float(r['dtheta_Z_rad']))
    if k not in rot or a>rot[k]['rad']:rot[k]=dict(rad=a,t_s=float(r['t_s']))
out=dict(case=res['case'],frame=frame,time_s=res['critical_fields'][0][3],cuts=cuts,PT_envelope_MN=[min(pt),max(pt)],ring_rotation_differences=rot,
         scope='Simultaneous bending increments at distinct heights, approximate integration with intersecting tendons. No equality of cuts implied. Rotation differences are fitted from nodal displacements across tied sampling rings and do not measure opening or slip.')
pathlib.Path('transition.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')

