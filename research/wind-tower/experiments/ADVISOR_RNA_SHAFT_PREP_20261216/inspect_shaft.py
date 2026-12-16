"""Read-only native Abaqus ODB check for isolated shaft candidates.
Usage: abaqus python inspect_shaft.py existing.odb
No submit, no ODB write.
"""
import argparse, json, math
from pathlib import Path
import numpy as np
from odbAccess import openOdb
p=argparse.ArgumentParser();p.add_argument('odb');p.add_argument('--out',default='shaft-native-audit.json')
a=p.parse_args();out=Path(a.out);assert not out.exists()
db=openOdb(path=str(Path(a.odb).resolve()),readOnly=True)
try:
    step=db.steps['SPIN_TEST'];ra=db.rootAssembly
    inst=ra.instances['RNA_FLEX_DPM-1']
    coords={n.label:np.asarray(n.coordinates,float) for n in inst.nodes}
    bearing=ra.nodeSets['STATOR_BEARING']
    hubset=ra.nodeSets['HUB_RP'];nacset=ra.nodeSets['NACELLE_RP']
    roots=ra.nodeSets['ROTOR_ROOT_TIES']
    def values(frame,key,region):
        return frame.fieldOutputs[key].getSubset(region=region).values
    def vec(v):
        try:return np.asarray(v.dataDouble,float)
        except:return np.asarray(v.data,float)
    def point(frame,region,initial):
        v=values(frame,'U',region);assert len(v)==1
        return initial+vec(v[0])
    h=[]
    for name,region in step.historyRegions.items():
        if all(k in region.historyOutputs for k in ('CUR1','CVR1','CTM1')):
            h.append(region)
    assert len(h)==1,'unique connector history missing'
    d=h[0].historyOutputs
    rot=np.asarray(d['CUR1'].data,float);spd=np.asarray(d['CVR1'].data,float);moment=np.asarray(d['CTM1'].data,float)
    assert rot.ndim==2 and len(rot)>1 and len(spd)>1 and np.isfinite(rot).all() and np.isfinite(spd).all()
    axis=np.array([0.,-math.sin(math.radians(5)),math.cos(math.radians(5))]);hub=coords[900001];nac=coords[900002]
    omega=9.6*math.pi/30.
    def rotate(r,ang):
        return r*math.cos(ang)+np.cross(axis,r)*math.sin(ang)+axis*np.dot(axis,r)*(1-math.cos(ang))
    gap=0.;rigid_error=0.;nac_move=0.
    for f in step.frames:
        hp=point(f,hubset,hub);bp=point(f,bearing,hub);np_=point(f,nacset,nac)
        gap=max(gap,float(np.linalg.norm(hp-bp)))
        nac_move=max(nac_move,float(np.linalg.norm(np_-nac)))
        ang=float(np.interp(f.frameValue,rot[:,0],rot[:,1]))
        for v in values(f,'U',roots):
            r=coords[v.nodeLabel];actual=r+vec(v);expected=hp+rotate(r-hub,ang)
            rigid_error=max(rigid_error,float(np.linalg.norm(actual-expected)))
    final_time=float(step.frames[-1].frameValue)
    expected_angle=omega*9.75
    angular_error=abs(float(rot[-1,1])-expected_angle)
    speed_error=abs(float(spd[-1,1])-omega)
    checks={'full_10s':abs(final_time-10)<1e-6,'hub_bearing_translation_closure':gap<1e-4,'root_rotation_geometry':rigid_error<1e-3,'fixed_nacelle':nac_move<1e-6,'final_unwrapped_rotation':angular_error<.05,'final_angular_velocity':speed_error<.005}
    result={'odb':str(Path(a.odb).resolve()),'step':step.name,'last_frame_time_s':final_time,'frames':len(step.frames),'expected_angle_rad':expected_angle,'actual_angle_rad':float(rot[-1,1]),'actual_omega_rad_s':float(spd[-1,1]),'max_connector_torque_abs_Nm':float(np.max(abs(moment[:,1]))),'hub_bearing_gap_m':gap,'max_root_geometry_error_m':rigid_error,'max_nacelle_translation_m':nac_move,'checks':checks}
    if 'LOCKED_GRAVITY' in db.steps:
        f=db.steps['LOCKED_GRAVITY'].frames[-1]
        rf=values(f,'RF',nacset);assert len(rf)==1
        result['locked_gravity_nacelle_reaction_N']=vec(rf[0]).tolist()
        result['gravity_review']='Compare Y reaction with independently verified total native RNA mass times 9.81; no automatic engineering pass.'
    result['status']='KINEMATIC_DIAGNOSTIC_PASS' if all(checks.values()) else 'HOLD_NATIVE_KINEMATICS'
    out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
finally:
    db.close()
