from odbAccess import openOdb
from pathlib import Path
import csv, json, re, sys, math
import numpy as np
path=Path(sys.argv[1]); folder=path.parent
odb=openOdb(str(path.resolve()),readOnly=True)
inst=odb.rootAssembly.instances['RNA_FLEX_DPM-1']; assy=odb.rootAssembly
coords={n.label:np.array(n.coordinates,dtype=float) for n in inst.nodes}
axis=np.array([0.,-math.sin(math.radians(5)),math.cos(math.radians(5))]); origin=coords[900001]
raw=Path(sys.argv[2]).read_text(); weights=[float(x) for x in re.findall(r'(?im)^\*mass\s*,[^\n]*\n\s*([+\-.\deE]+)',raw)]
assert len(weights)==155
with (folder/'history.csv').open('w',newline='') as f,(folder/'root_trajectory.csv').open('w',newline='') as t:
    hh=csv.writer(f);hh.writerow(['step','region','variable','step_time_s','value_SI']);wr=csv.writer(t);wr.writerow(['node','step_time_s','x_m','y_m','z_m','geometric_rotation_rad','connector_rotation_rad','trajectory_error_m']);omega=9.6*math.pi/30; records={};kin={}
    for name,step in odb.steps.items():
        records[name]={}
        for reg,h in step.historyRegions.items():
            records[name][reg]=list(h.historyOutputs.keys())
            for var,o in h.historyOutputs.items():
                for tm,v in o.data: hh.writerow([name,reg,var,tm,v])
        if name!='SPIN_TEST': continue
        for f1 in step.frames:
            u=f1.fieldOutputs['U'].getSubset(region=assy.nodeSets['ROTOR_ROOT_TIES']).values
            for v in u:
                lab=v.nodeLabel;r=coords[lab]-origin; pos=r+np.array(v.data);rr=r-axis*np.dot(r,axis);pp=pos-axis*np.dot(pos,axis);a=math.atan2(np.dot(axis,np.cross(rr,pp)),np.dot(rr,pp));kin.setdefault(lab,[]).append((f1.frameValue,a,pos+origin))
        reg=next(h for h in step.historyRegions.values() if 'CUR1' in h.historyOutputs); rot=np.array(reg.historyOutputs['CUR1'].data); raw_angles=rot[:,1]; unwrapped=np.unwrap(raw_angles); peakerr=0.
        for lab,rows in kin.items():
            ang=np.unwrap([k[1] for k in rows]);r=coords[lab]-origin
            for (tm,_,pos),a in zip(rows,ang):
                b=np.interp(tm,rot[:,0],unwrapped); expected=origin+r*np.cos(b)+np.cross(axis,r)*np.sin(b)+axis*np.dot(axis,r)*(1-np.cos(b));err=np.linalg.norm(pos-expected);peakerr=max(peakerr,err);wr.writerow([lab,tm,*pos,a,b,err])
report={'history_inventory':records,'original_mass_count':len(weights),'independent_mass_kg':math.fsum(weights),'weight_N':math.fsum(weights)*9.81,'root_labels':sorted(kin),'root_trajectory_max_error_m':peakerr,'final_rotation_from_geometry_rad':{lab:float(np.unwrap([k[1] for k in rows])[-1]) for lab,rows in kin.items()},'raw_CUR1_final_rad':float(raw_angles[-1]),'unwrapped_CUR1_final_rad':float(unwrapped[-1])}
if 'LOCKED_GRAVITY' in odb.steps:
    g=odb.steps['LOCKED_GRAVITY'];rf=g.frames[-1].fieldOutputs['RF'].getSubset(region=assy.nodeSets['NACELLE_RP']).values[0].data;report.update(gravity_step_end=g.frames[-1].frameValue,gravity_RFY_N=float(rf[1]),gravity_signed_error_N=float(rf[1])-report['weight_N'],gravity_relative_error=abs(float(rf[1])-report['weight_N'])/report['weight_N'])
(folder/'detail.json').write_text(json.dumps(report,indent=2));odb.close()
