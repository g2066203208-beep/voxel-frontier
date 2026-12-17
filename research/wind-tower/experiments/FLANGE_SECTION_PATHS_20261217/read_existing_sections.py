"""Abaqus Python entry point for EXISTING ODBs. Does not create Jobs or modify ODBs.
Inventory first; supply exact real step names for extraction. New output directory required.
"""
from __future__ import print_function
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
from flange_section_postprocess import process

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    root=Path(__file__).resolve().parents[2]
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('odb',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan',type=Path,default=root/'manuscript-history/2026-12-17-flange-sections/section_plan.json')
    p.add_argument('--mode',choices=['perturbation','total']);p.add_argument('--base-step')
    p.add_argument('--dynamic-step',action='append',default=[]);p.add_argument('--stress-unit',choices=['Pa','MPa'])
    a=p.parse_args()
    if not a.odb.is_file():p.error('Existing ODB not found')
    if a.out.exists():p.error('Use a new output directory')
    if a.dynamic_step and not(a.mode and a.stress_unit):p.error('Specify actual stress mode and units')
    if a.dynamic_step and a.mode=='perturbation' and not a.base_step:p.error('Specify the actual equilibrium base step')
    plan=json.loads(a.plan.read_text());assert plan['instance']=='FLANGE_SOLID-1'
    reader=root/'workflow/extract_existing_flange_total_20261217.py'
    if not reader.is_file():p.error('Download the existing repository workflow reader too: '+str(reader))
    if a.dynamic_step:
        from odbAccess import openOdb
        db=openOdb(path=str(a.odb.resolve()),readOnly=True)
        try:
            inst=db.rootAssembly.instances[plan['instance']]
            nodes={n.label:np.asarray(n.coordinates,float) for n in inst.nodes}
            elems={e.label:e for e in inst.elements}
            for label,xyz in plan['nodes'].items():
                if not np.allclose(nodes[int(label)],xyz,atol=1e-6,rtol=0):
                    raise ValueError('Reference mesh coordinates differ from archived section plan: node '+label)
            for label,record in plan['elements'].items():
                e=elems[int(label)]
                if e.type!='C3D8I' or list(e.connectivity)!=record['connectivity']:
                    raise ValueError('Original element identity differs: '+label)
            for step in a.dynamic_step:
                if str(db.steps[step].domain)!='TIME':raise ValueError('Expected actual time-domain result step: '+step)
        finally:db.close()
    spec=importlib.util.spec_from_file_location('existing_flange_reader',reader)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    argv=[str(reader),str(a.odb),'--out',str(a.out),'--instance',plan['instance']]
    if a.mode:argv+=['--mode',a.mode]
    if a.base_step:argv+=['--base-step',a.base_step]
    if a.stress_unit:argv+=['--stress-unit',a.stress_unit]
    for step in a.dynamic_step:argv+=['--dynamic-step',step]
    for element in sorted(map(int,plan['elements'])):argv+=['--element',str(element)]
    original=sys.argv
    try:sys.argv=argv;module.main()
    finally:sys.argv=original
    if not a.dynamic_step:return
    result=process(a.plan,a.out/'selected_point_history.csv',a.out/'section_analysis')
    final={'source_odb_sha256':json.loads((a.out/'inventory.json').read_text())['sha256'],
        'source_reader_sha256':digest(reader),'wrapper_sha256':digest(Path(__file__)),
        'section_plan_sha256':digest(a.plan),'selected_elements':sorted(map(int,plan['elements'])),
        'section_output':result,'read_only':True,'solver_invoked':False,
        'note':'Actual native API execution to be performed on the existing local ODB. Reference geometry is verified; deformation-dependent stress paths are not assumed.'}
    (a.out/'section_receipt.json').write_text(json.dumps(final,indent=2)+'\n')
    print('EXISTING_NATIVE_SECTION_READ_COMPLETE',len(plan['elements']),'elements',result['frames'],'frames')

if __name__=='__main__':main()
