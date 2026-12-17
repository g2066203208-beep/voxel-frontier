"""Read existing Abaqus ODB only; never submit jobs or modify ODB.
First list actual steps:
  abaqus python extract_existing_flange_total_20261217.py old.odb --out inventory
Then use exact names found in inventory, e.g.:
  abaqus python extract_existing_flange_total_20261217.py old.odb --out extracted --mode perturbation --base-step Gravity --dynamic-step DYN_NTM_PILOT --stress-unit Pa
For an actual nonlinear total-stress step use --mode total; it is never added to its base twice.
Unit tests run in ordinary Python: python extract_existing_flange_total_20261217.py --self-test
"""
from __future__ import print_function
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np

def mises(a):
    a=np.asarray(a,dtype=float)
    if a.shape[-1]!=6 or not np.isfinite(a).all():raise ValueError('Finite S11,S22,S33,S12,S13,S23 required')
    return np.sqrt(.5*((a[...,0]-a[...,1])**2+(a[...,1]-a[...,2])**2+(a[...,2]-a[...,0])**2)+3*(a[...,3]**2+a[...,4]**2+a[...,5]**2))
def tensor(a):
    a=np.asarray(a,float);t=np.zeros(a.shape[:-1]+(3,3))
    t[...,0,0]=a[...,0];t[...,1,1]=a[...,1];t[...,2,2]=a[...,2]
    t[...,0,1]=t[...,1,0]=a[...,3];t[...,0,2]=t[...,2,0]=a[...,4];t[...,1,2]=t[...,2,1]=a[...,5]
    return t
def self_test():
    assert np.isclose(mises([100,0,0,0,0,0]),100)
    assert np.isclose(mises([100,100,100,0,0,0]),0)
    assert np.isclose(mises([0,0,0,10,0,0]),math.sqrt(3)*10)
    base=np.array([100.,0,0,0,0,0]);inc=-base
    assert mises(base+inc)==0 and mises(base)+mises(inc)==200
    a=np.array([50.,-20,8,13,7,2]);v=np.linalg.eigvalsh(tensor(a))
    assert np.isclose(mises(a),math.sqrt(.5*((v[0]-v[1])**2+(v[1]-v[2])**2+(v[2]-v[0])**2)))
    print('TENSOR_ARITHMETIC_UNIT_TEST_PASS; synthetic tests only, not FE result validation')
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def safe(fn,default=None):
    try:return fn()
    except Exception:return default

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('odb',nargs='?',type=Path);p.add_argument('--out',type=Path)
    p.add_argument('--instance',default='FLANGE_SOLID-1')
    p.add_argument('--mode',choices=['perturbation','total'])
    p.add_argument('--base-step');p.add_argument('--dynamic-step',action='append',default=[])
    p.add_argument('--stress-unit',choices=['Pa','MPa']);p.add_argument('--element',action='append',type=int)
    p.add_argument('--yield-MPa',type=float,default=315.0)
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:self_test();return
    if a.odb is None or a.out is None:p.error('Provide existing ODB and a new output directory')
    if not a.odb.is_file():p.error('ODB not found')
    if a.out.exists():p.error('Output directory exists; choose a fresh directory to preserve evidence')
    if a.dynamic_step and (not a.mode or not a.stress_unit):p.error('Extraction requires explicit --mode and --stress-unit')
    if a.dynamic_step and a.mode=='perturbation' and not a.base_step:p.error('Perturbation reconstruction requires --base-step')
    if a.yield_MPa<=0:p.error('Yield reference must be positive')
    # Only this branch imports Abaqus. No mdb, Job, subprocess or writable ODB.
    from odbAccess import openOdb
    from abaqusConstants import INTEGRATION_POINT,ON
    a.out.mkdir(parents=True)
    db=openOdb(path=str(a.odb.resolve()),readOnly=True)
    try:
        steps=list(db.steps.keys())
        inventory={'source_odb':str(a.odb.resolve()),'sha256':digest(a.odb),'bytes':a.odb.stat().st_size,'instances':{},'steps':{},'read_only':True}
        for k,inst in db.rootAssembly.instances.items():inventory['instances'][k]={'nodes':len(inst.nodes),'elements':len(inst.elements),'types':sorted(set(e.type for e in inst.elements))}
        for k,step in db.steps.items():
            inventory['steps'][k]={'procedure':str(safe(lambda:step.procedure,'')),'domain':str(step.domain),'frames':len(step.frames),'first_frame':float(step.frames[0].frameValue) if step.frames else None,'last_frame':float(step.frames[-1].frameValue) if step.frames else None,'fields_last':list(step.frames[-1].fieldOutputs.keys()) if step.frames else []}
        (a.out/'inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf8')
        print('ODB_INVENTORY',json.dumps(inventory,indent=2))
        if not a.dynamic_step:return
        inst=db.rootAssembly.instances[a.instance]
        selected=set(a.element or [6649,6756,6734,6738]);alllabels={e.label for e in inst.elements}
        assert selected<=alllabels,('missing actual element labels',sorted(selected-alllabels))
        component_order=('S11','S22','S33','S12','S13','S23')
        unit=1e-6 if a.stress_unit=='Pa' else 1.
        def values(frame):
            field=frame.fieldOutputs['S'];labels=list(field.componentLabels)
            assert set(labels)==set(component_order),(labels,'requires 3D stress tensor')
            order=[labels.index(k) for k in component_order]
            sub=field.getSubset(region=inst,position=INTEGRATION_POINT,readOnly=ON)
            rec={}
            for v in sub.values:
                assert v.position==INTEGRATION_POINT
                key=(v.elementLabel,v.integrationPoint,safe(lambda:v.sectionPoint.number,0) or 0)
                assert key not in rec,('duplicate integration point',key)
                raw=safe(lambda:v.dataDouble)
                if raw is None:raw=v.data
                stress=np.asarray(raw,float)[order]*unit
                coord=safe(lambda:v.localCoordSystemDouble)
                if coord is None:coord=safe(lambda:v.localCoordSystem)
                basis=np.eye(3) if coord is None else np.asarray(coord,float)
                assert np.isfinite(stress).all() and basis.shape==(3,3)
                rec[key]=(stress,basis)
            assert rec,'No original integration-point stress values'
            return rec
        base=None;base_mode=None
        if a.base_step:
            base_step=db.steps[a.base_step];assert base_step.frames
            base=values(base_step.frames[-1]);base_mode=inventory['steps'][a.base_step]['procedure']
        if a.mode=='perturbation':assert base is not None
        frame_rows=[];availability=[];case_results=[]
        histfile=(a.out/'selected_point_history.csv').open('w',newline='',encoding='utf8')
        hw=csv.writer(histfile)
        hw.writerow(['step','frame_index','step_time_s','element','integration_point','section_point','stress_basis']+[f'{q}_{s}_MPa' for q in ['base','stored','total'] for s in component_order]+['base_mises_MPa','stored_mises_MPa','total_mises_MPa','principal_max_MPa','principal_min_MPa','total_over_initial_yield'])
        try:
            for name in a.dynamic_step:
                step=db.steps[name];assert step.frames
                if a.mode=='perturbation':assert steps.index(a.base_step)<steps.index(name),'base step must precede response'
                peak=None;basis_example=None
                for fi,frame in enumerate(step.frames):
                    rec=values(frame);keys=sorted(rec)
                    if a.mode=='perturbation':assert set(rec)==set(base),'material point sets differ'
                    stored=np.stack([rec[k][0] for k in keys]);bases=np.stack([base[k][0] for k in keys]) if a.mode=='perturbation' else np.zeros_like(stored)
                    if a.mode=='perturbation':
                        for k in keys:
                            # No ambiguous orientation conversion. Same-basis matching is checked
                            # numerically; this model has no flange material orientation.
                            if not np.allclose(rec[k][1],base[k][1],rtol=0,atol=1e-6):raise ValueError('Different stress bases at '+str(k)+'; retain raw fields and explicitly transform before addition')
                    total=bases+stored if a.mode=='perturbation' else stored
                    q=mises(total);deltaq=mises(stored);bq=mises(bases);pr=np.linalg.eigvalsh(tensor(total))
                    imax=int(np.argmax(q));key=keys[imax]
                    row={'step':name,'frame_index':fi,'time_s':float(frame.frameValue),'total_max_mises_MPa':float(q[imax]),'total_max_element':key[0],'total_max_ip':key[1],'total_max_section_point':key[2],'stored_max_mises_MPa':float(deltaq.max()),'base_max_mises_MPa':float(bq.max()) if a.mode=='perturbation' else None,'max_principal_MPa':float(pr[:,-1].max()),'min_principal_MPa':float(pr[:,0].min()),'integration_point_count':len(keys),'points_above_yield_reference':int(np.count_nonzero(q>a.yield_MPa))}
                    frame_rows.append(row)
                    if peak is None or row['total_max_mises_MPa']>peak['total_max_mises_MPa']:peak=row.copy()
                    for ni,k in enumerate(keys):
                        if k[0] not in selected:continue
                        basis='global' if np.allclose(rec[k][1],np.eye(3),atol=1e-6,rtol=0) else json.dumps(rec[k][1].tolist())
                        hw.writerow([name,fi,frame.frameValue,*k,basis,*bases[ni],*stored[ni],*total[ni],bq[ni],deltaq[ni],q[ni],pr[ni,-1],pr[ni,0],q[ni]/a.yield_MPa])
                    for var in ('PEEQ','PE','LE','DAMAGET','DAMAGEC'):
                        availability.append({'step':name,'frame':fi,'variable':var,'stored':var in frame.fieldOutputs})
                case_results.append({'step':name,'procedure':inventory['steps'][name]['procedure'],'mode':a.mode,'base_step':a.base_step,'frames':len(step.frames),'peak':peak})
                print('EXISTING_ODB_EXTRACTION',name,json.dumps(peak))
        finally:histfile.close()
        if frame_rows:
            with (a.out/'frame_extrema.csv').open('w',newline='',encoding='utf8') as f:
                w=csv.DictWriter(f,fieldnames=list(frame_rows[0]));w.writeheader();w.writerows(frame_rows)
        with (a.out/'state_variable_availability.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=['step','frame','variable','stored']);w.writeheader();w.writerows(availability)
        # Existing state values are exported separately, not inferred from reconstructed stress.
        with (a.out/'existing_peeq.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.writer(f);w.writerow(['step','frame','time_s','element','integration_point','section_point','stored_PEEQ'])
            names=([a.base_step] if a.base_step else [])+a.dynamic_step
            for name in dict.fromkeys(names):
                step=db.steps[name]
                frames=[(len(step.frames)-1,step.frames[-1])] if name==a.base_step else list(enumerate(step.frames))
                for fi,fr in frames:
                    if 'PEEQ' not in fr.fieldOutputs:continue
                    sub=fr.fieldOutputs['PEEQ'].getSubset(region=inst,position=INTEGRATION_POINT,readOnly=ON)
                    for v in sub.values:
                        if v.elementLabel not in selected:continue
                        value=safe(lambda:v.dataDouble)
                        if value is None:value=v.data
                        value=float(np.asarray(value).reshape(-1)[0]);assert np.isfinite(value)
                        w.writerow([name,fi,fr.frameValue,v.elementLabel,v.integrationPoint,safe(lambda:v.sectionPoint.number,0) or 0,value])
        receipt={'source_odb_sha256':inventory['sha256'],'source_odb_bytes':inventory['bytes'],'instance':a.instance,'source_stress_units':a.stress_unit,'export_units':'MPa','mode':a.mode,'base_step':a.base_step,'base_procedure':base_mode,'reference_yield_MPa':a.yield_MPa,'selected_elements':sorted(selected),'cases':case_results,'solver_invoked':False,'source_odb_modified':False,'scope':'Stored integration-point fields only; total reconstruction only under explicitly selected perturbation mode. Missing state variables are not synthesized; point count above yield is not a plastic-zone volume.'}
        receipt['files']={p.name:{'sha256':digest(p),'bytes':p.stat().st_size} for p in a.out.iterdir() if p.is_file()}
        (a.out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    finally:db.close()

if __name__=='__main__':main()
