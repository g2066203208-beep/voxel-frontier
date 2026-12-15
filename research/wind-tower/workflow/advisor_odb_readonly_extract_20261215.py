"""Abaqus 2025 Python: read-only integration-point field extraction. Never submits jobs.
Examples:
  abaqus python advisor_odb_readonly_extract_20261215.py existing.odb --out inventory
  abaqus python advisor_odb_readonly_extract_20261215.py existing.odb --out extract --instance EXACT_INSTANCE --step GRAVITY_CHECK --step DYN_EQ04 --element 123 --element 124
All instance/element labels are selected from the actual ODB, never guessed.
"""
import argparse, csv, hashlib, json
from pathlib import Path
from odbAccess import openOdb
from abaqusConstants import INTEGRATION_POINT

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('odb',type=Path)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--instance')
parser.add_argument('--step',action='append',default=[])
parser.add_argument('--element',type=int,action='append',default=[])
parser.add_argument('--field',action='append',default=[])
args=parser.parse_args()
assert args.odb.is_file()
assert not args.out.exists(),'refuse to overwrite existing output'
if args.instance and not args.step:
    parser.error('select exact --step names for extraction')
if args.instance and not args.element:
    parser.error('explicit --element required to control output size')
if not args.instance and (args.step or args.element or args.field):
    parser.error('use --instance for field extraction')
args.out.mkdir(parents=True)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()
def safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default
def serial(x):
    if x is None:return None
    if isinstance(x,(list,tuple)):
        return [serial(v) for v in x]
    return float(x)
db=openOdb(path=str(args.odb.resolve()),readOnly=True)
try:
    inventory={'odb':str(args.odb.resolve()),'sha256':sha(args.odb),'instances':{},'steps':{},
        'scope':'read-only, stored field values; no tensor addition or automatic failure judgment'}
    for name,inst in db.rootAssembly.instances.items():
        inventory['instances'][name]={'elements':len(inst.elements),'nodes':len(inst.nodes),'element_sets':list(inst.elementSets.keys())}
    for name,st in db.steps.items():
        inventory['steps'][name]={'procedure':str(safe(lambda:st.procedure,'')),'domain':str(st.domain),
            'frames':len(st.frames),'last_frame_value':st.frames[-1].frameValue if st.frames else None,
            'last_frame_fields':list(st.frames[-1].fieldOutputs.keys()) if st.frames else []}
    (args.out/'inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf8')
    if args.instance:
        inst=db.rootAssembly.instances[args.instance]
        wanted=set(args.element)
        existing={e.label for e in inst.elements}
        assert wanted <= existing,sorted(wanted-existing)
        fields=args.field or ['S','LE','PE','PEEQ','DAMAGET','DAMAGEC']
        rows=0
        coverage=[]
        with (args.out/'integration_points.csv').open('w',newline='',encoding='utf8') as f:
            writer=csv.writer(f)
            writer.writerow(['step','procedure','domain','frame_index','frame_value','increment','instance','element','integration_point','section_point','position','field','components','stored_values','local_coordinate_system'])
            for step_name in args.step:
                step=db.steps[step_name]
                for i,frame in enumerate(step.frames):
                    for key in fields:
                        if key not in frame.fieldOutputs:
                            coverage.append([step_name,i,key,'FIELD_ABSENT',0]);continue
                        field=frame.fieldOutputs[key]
                        # IP only; never average, extrapolate, or convert a modal increment to total stress.
                        subset=field.getSubset(region=inst,position=INTEGRATION_POINT)
                        n=0
                        for v in subset.values:
                            if v.elementLabel not in wanted or v.position!=INTEGRATION_POINT:continue
                            sp=safe(lambda:v.sectionPoint.number)
                            data=safe(lambda:v.dataDouble)
                            if data is None:data=v.data
                            local=safe(lambda:v.localCoordSystemDouble)
                            if local is None:local=safe(lambda:v.localCoordSystem)
                            writer.writerow([step_name,str(safe(lambda:step.procedure,'')),str(step.domain),i,frame.frameValue,
                                safe(lambda:frame.incrementNumber),args.instance,v.elementLabel,v.integrationPoint,sp,str(v.position),key,
                                json.dumps(list(field.componentLabels)),json.dumps(serial(data)),json.dumps(serial(local))])
                            n+=1;rows+=1
                        coverage.append([step_name,i,key,'STORED_IP' if n else 'NO_SELECTED_IP',n])
        with (args.out/'coverage.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.writer(f);w.writerow(['step','frame_index','field','status','rows']);w.writerows(coverage)
        assert rows>0,'no integration-point field rows found; inspect coverage'
        print('READ_ONLY_ROWS',rows)
finally:
    db.close()
