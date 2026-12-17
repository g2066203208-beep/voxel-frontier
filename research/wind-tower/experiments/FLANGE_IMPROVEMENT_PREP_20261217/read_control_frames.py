"""Read only two already identified control-frame columns, never scan all flange frames.
Example: abaqus python read_control_frames.py --case EQ04 --odb existing.odb --out NEWDIR
No Job, CAE, input, or ODB write. Native reader API is exercised only on local Abaqus.
"""
from __future__ import print_function
import argparse,csv,hashlib,json,math,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'FLANGE_SECTION_PATHS_20261217'))
from flange_section_postprocess import GLOBAL,LOCAL,mises,decompose
DEFAULT=HERE.parents[1]/'manuscript-history/2026-12-17-flange-improvement-prep/control_frame_plan.json'

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def raw_data(v):
    try:return v.dataDouble
    except Exception:return v.data

def pick_frame(step,expected,tolerance=1e-5):
    matches=[(i,f) for i,f in enumerate(step.frames) if abs(float(f.frameValue)-expected)<=tolerance and 'S' in f.fieldOutputs]
    if len(matches)!=1:raise ValueError('One exact saved S frame required at %s; found %s'%(expected,len(matches)))
    return matches[0]

def read_stress(frame,inst,labels,constants):
    IP,ON=constants;field=frame.fieldOutputs['S'];order=[list(field.componentLabels).index(k) for k in GLOBAL];out={}
    for label in labels:
        region=inst.elements.getFromLabel(label)
        values=field.getSubset(region=region,position=IP,readOnly=ON).values
        assert len(values)==8,('requires C3D8I 8 original integration points',label,len(values))
        for v in values:
            assert int(v.elementLabel)==label and v.position==IP
            key=(label,int(v.integrationPoint),getattr(getattr(v,'sectionPoint',None),'number',0) or 0)
            if key in out:raise ValueError('duplicate material point '+str(key))
            stress=np.asarray(raw_data(v),float)[order]/1e6
            coord=None
            for name in ('localCoordSystemDouble','localCoordSystem'):
                try:coord=getattr(v,name)
                except Exception:continue
                if coord is not None:break
            if coord is not None and not np.allclose(coord,np.eye(3),atol=1e-6,rtol=0):raise ValueError('Non-global stored basis requires explicit native conversion: '+str(key))
            assert np.isfinite(stress).all();out[key]=stress
    return out

def process_csv(plan,case,history,out):
    target=next(p for p in plan['control_points'] if p['case']==case);lines=[p for p in plan['paths'] if p['case']==case]
    with history.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
    values={}
    for r in rows:
        k=(int(r['element']),int(r['integration_point']),int(r.get('section_point',0)))
        assert k not in values and r['stress_basis']=='global'
        assert r['step']==target['dynamic_step'] and abs(float(r['step_time_s'])-target['time_s'])<1e-5
        values[k]=np.array([float(r['total_'+c+'_MPa']) for c in GLOBAL])
    assert len(values)==24
    records=[]
    for line in lines:
        pts=line['points'];stress=np.array([values[(p['element'],p['integration_point'],p['section_point'])] for p in pts])
        r=decompose(stress,[p['position_m'][1] for p in pts],[p['weight_m'] for p in pts],line['y_bottom_m'],line['y_top_m'],line['basis_rows_r_t_y'])
        records.append({'case':case,'path':line['id'],'time_s':target['time_s'],'source_history_sha256':digest(history),**{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in r.items()}})
    (out/'section_components.json').write_text(json.dumps(records,indent=2)+'\n')
    return records

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--case',choices=['EQ04','WIND600_EQ04'],required=True);parser.add_argument('--odb',type=Path);parser.add_argument('--history',type=Path);parser.add_argument('--plan',type=Path,default=DEFAULT);parser.add_argument('--out',type=Path,required=True);a=parser.parse_args()
    if bool(a.odb)==bool(a.history):parser.error('Choose existing ODB OR compatible existing selected CSV')
    if a.out.exists():parser.error('Use a new directory')
    plan=json.loads(a.plan.read_text());target=next(p for p in plan['control_points'] if p['case']==a.case);labels=target['column_bottom_to_top']
    a.out.mkdir(parents=True);history=a.out/'control_point_history.csv'
    if a.history:
        wanted={(p['element'],p['integration_point'],p['section_point']) for line in plan['paths'] if line['case']==a.case for p in line['points']}
        with a.history.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f);fields=reader.fieldnames;rows=[r for r in reader if r['step']==target['dynamic_step'] and abs(float(r['step_time_s'])-target['time_s'])<1e-5 and (int(r['element']),int(r['integration_point']),int(r.get('section_point',0))) in wanted]
        assert len(rows)==24,'Existing CSV does not contain the requested 24 control-frame points'
        with history.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        identity={'existing_history':str(a.history.resolve()),'sha256':digest(a.history),'native_read':False}
    else:
        if not a.odb.is_file():raise FileNotFoundError(str(a.odb))
        from odbAccess import openOdb
        from abaqusConstants import INTEGRATION_POINT,ON
        stat=a.odb.stat();db=openOdb(str(a.odb.resolve()),readOnly=True)
        try:
            inst=db.rootAssembly.instances[plan['instance']]
            assert len(inst.elements)==6912 and len(inst.nodes)==10368
            for e in labels:
                el=inst.elements.getFromLabel(e);assert el.type=='C3D8I' and list(el.connectivity)==plan['elements'][str(e)]['connectivity']
                for n in el.connectivity:
                    assert np.allclose(inst.nodes.getFromLabel(n).coordinates,plan['nodes'][str(n)],rtol=0,atol=2e-6),n
            base=db.steps[target['base_step']];dynamic=db.steps[target['dynamic_step']]
            bi=len(base.frames)-1;fi,frame=pick_frame(dynamic,target['time_s']);bf=base.frames[bi]
            b=read_stress(bf,inst,labels,(INTEGRATION_POINT,ON));d=read_stress(frame,inst,labels,(INTEGRATION_POINT,ON));assert b.keys()==d.keys()
            with history.open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['step','frame_index','step_time_s','element','integration_point','section_point','stress_basis']+[p+'_'+k+'_MPa' for p in ('base','stored','total') for k in GLOBAL]+['total_mises_MPa'])
                for k in sorted(b):s=b[k]+d[k];w.writerow([target['dynamic_step'],fi,frame.frameValue,*k,'global',*b[k],*d[k],*s,float(mises(s))])
            state=[]
            for stepname,index,fr in [(target['base_step'],bi,bf),(target['dynamic_step'],fi,frame)]:
                for var in ('PEEQ','PE','LE'):
                    if var not in fr.fieldOutputs:state.append({'step':stepname,'frame':index,'variable':var,'stored':False});continue
                    for e in labels:
                        sub=fr.fieldOutputs[var].getSubset(region=inst.elements.getFromLabel(e),position=INTEGRATION_POINT,readOnly=ON)
                        for v in sub.values:state.append({'step':stepname,'frame':index,'variable':var,'stored':True,'element':v.elementLabel,'ip':v.integrationPoint,'value':np.asarray(raw_data(v)).tolist()})
            (a.out/'existing_state.json').write_text(json.dumps(state,indent=2)+'\n')
            identity={'source_odb':str(a.odb.resolve()),'bytes':stat.st_size,'mtime_ns':stat.st_mtime_ns,'native_read':True,'field_S_records_read':48,'getSubset_S_calls':6,'base_step':target['base_step'],'base_frame':bi,'dynamic_step':target['dynamic_step'],'dynamic_frame':fi,'time_s':target['time_s'],'source_hash_note':'No full ODB rehash; preserve source identity through previous archived inventory plus node/element check. No whole-flange S scan.'}
        finally:db.close()
        assert stat.st_size==a.odb.stat().st_size and stat.st_mtime_ns==a.odb.stat().st_mtime_ns
    sections=process_csv(plan,a.case,history,a.out)
    identity.update({'case':a.case,'plan_sha256':digest(a.plan),'source_odb_modified':False,'solver_invoked':False,'section_paths':len(sections),'source_units':'Pa','export_units':'MPa','tensor_construction':'Gravity same-IP tensor plus modal perturbation, per actual archived case identity'})
    identity['files']={p.name:{'sha256':digest(p),'bytes':p.stat().st_size} for p in a.out.iterdir() if p.is_file()}
    (a.out/'receipt.json').write_text(json.dumps(identity,indent=2)+'\n');print(json.dumps(identity,indent=2))
if __name__=='__main__':main()
