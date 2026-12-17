"""Read 4 existing frames and 96 selected S values; never solve or scan all frames.
Run with Abaqus Python. The plan contains exact native node coordinates/connectivity.
Example: abaqus python read_peak_columns.py --eq old_eq.odb --we old_we.odb --plan inner_peak_read_plan.json --out fresh-folder
"""
from __future__ import print_function
import argparse,csv,json,math,struct
from pathlib import Path

def data(value):
 try:return list(value.dataDouble)
 except Exception:return list(value.data)

def scalar(value):
 try:v=value.dataDouble
 except Exception:v=value.data
 try:return float(v)
 except (TypeError,ValueError):return float(v[0])

def read(odbpath,case,plan,out):
 from odbAccess import openOdb
 from abaqusConstants import INTEGRATION_POINT,ON
 db=openOdb(path=str(odbpath.resolve()),readOnly=True)
 rows=[];ident={}
 try:
  inst=db.rootAssembly.instances[plan['instance']]
  for e,rec in plan['elements'].items():
   el=inst.getElementFromLabel(int(e));assert list(el.connectivity)==rec['connectivity']
  for n,xyz in plan['nodes'].items():
   actual=inst.getNodeFromLabel(int(n)).coordinates
   expected=[struct.unpack('f',struct.pack('f',float(v)))[0] for v in xyz]
   if [float(v) for v in actual] != expected: raise ValueError('ODB node coordinates do not match planned coordinates after IEEE-754 float32 storage rounding: node %s'%n)
  step=db.steps[plan['dynamic_step']]
  selected=[(i,f) for i,f in enumerate(step.frames) if abs(float(f.frameValue)-plan['time_s'])<1e-6]
  if len(selected)!=1:raise ValueError('Expected saved control frame not uniquely found; do not rescan stresses')
  base=db.steps[plan['base_step']]
  frames=[(plan['base_step'],len(base.frames)-1,base.frames[-1],'base'),(plan['dynamic_step'],selected[0][0],selected[0][1],'stored_perturbation')]
  for name,idx,frame,kind in frames:
   field=frame.fieldOutputs['S'];labels=list(field.componentLabels);order=[labels.index(k) for k in ('S11','S22','S33','S12','S13','S23')]
   for en in sorted(map(int,plan['elements'])):
    region=inst.getElementFromLabel(en)
    selectedS=field.getSubset(region=region,position=INTEGRATION_POINT,readOnly=ON).values
    if len(selectedS)!=8:raise ValueError('Expected eight original C3D8I integration points')
    peeq={}
    if 'PEEQ' in frame.fieldOutputs:
     for v in frame.fieldOutputs['PEEQ'].getSubset(region=region,position=INTEGRATION_POINT,readOnly=ON).values:peeq[int(v.integrationPoint)]=scalar(v)
    for v in selectedS:
     if int(v.elementLabel)!=en:raise ValueError('Unexpected element in subset')
     a=[float(data(v)[j])/1e6 for j in order]
     try:basis=v.localCoordSystemDouble
     except Exception:
      try:basis=v.localCoordSystem
      except Exception:basis=None
     if any(not math.isfinite(x) for x in a):raise ValueError('Nonfinite source stress')
     ip=int(v.integrationPoint)
     rows.append([case,kind,name,idx,float(frame.frameValue),en,ip,*a,peeq.get(ip,''),json.dumps(basis) if basis is not None else 'global'])
  assert len(rows)==48
  ident={'source_path':str(odbpath.resolve()),'source_bytes':odbpath.stat().st_size,'source_mtime_ns':odbpath.stat().st_mtime_ns,'source_sha256_from_prior_receipt':plan['prior_odb_sha256'],'sha256_recomputed_this_read':False,'case':case,'frames_read_for_S':2,'elements_per_frame':3,'S_values_read':len(rows),'read_only':True,'solver_invoked':False,'coordinate_validation':'ODB coordinates compared exactly after IEEE-754 float32 rounding of planned coordinates; verified %d nodes (%d components)'%(len(plan['nodes']),3*len(plan['nodes']))}
 finally:db.close()
 with (out/(case+'_peak_column_raw.csv')).open('w',newline='',encoding='utf8') as f:
  w=csv.writer(f);w.writerow(['case','field_role','step','frame_index','time_s','element','ip','S11_MPa','S22_MPa','S33_MPa','S12_MPa','S13_MPa','S23_MPa','stored_PEEQ','basis']);w.writerows(rows)
 (out/(case+'_source.json')).write_text(json.dumps(ident,indent=2)+'\n')
 print('NATIVE_PEAK_COLUMN_READ',json.dumps(ident))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--eq',type=Path,required=True);p.add_argument('--we',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.out.exists():p.error('Use a new empty output path')
 if not a.eq.is_file() or not a.we.is_file():p.error('Both existing ODBs are required')
 j=json.loads(a.plan.read_text());a.out.mkdir(parents=True)
 read(a.eq,'EQ04',j['cases']['EQ04'],a.out);read(a.we,'WIND600_EQ04',j['cases']['WIND600_EQ04'],a.out)
