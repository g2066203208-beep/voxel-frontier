from pathlib import Path
import json,sys,re
import numpy as np
from odbAccess import openOdb
from common import score
# First run the V16 extractor on the identical ODB and submitted INP.
odb,report,step_name,out=sys.argv[1:5];report=Path(report);meta=json.loads(report.read_bytes());target=meta['steps'][step_name]['input_duration']
d=openOdb(odb,readOnly=True);step=d.steps[step_name];data=np.genfromtxt(str(report.with_name(report.stem+'_'+step_name+'_RP.csv')),delimiter=',',names=True)
t=data['time_s'];ins=d.rootAssembly.instances['PT_36X15P2-1']
gf=d.steps['GRAVITY_CHECK'].frames[-1];assert abs(gf.frameValue-meta['steps']['GRAVITY_CHECK']['input_duration'])<1e-5
base={v.elementLabel:float(v.data[0]) for v in gf.fieldOutputs['S'].getSubset(region=ins).values}
vals={}
for region in step.historyRegions.keys():
 m=re.search(r'Element PT_36X15P2-1\.(\d+)\b',region)
 if not m:continue
 r=step.historyRegions[region];label=int(m[1])
 if 'S11' not in r.historyOutputs.keys():continue
 assert label not in vals
 a=np.array(r.historyOutputs['S11'].data)
 assert np.allclose(t,a[:,0],rtol=0,atol=1e-7)
 vals[label]=(a[:,1]-base[label])/1e6
assert len(vals)==36;labels=sorted(vals)
u=np.stack([data['U1_m'],data['U3_m']],axis=1);acc=np.stack([data['A1_absolute_ms2'],data['A3_absolute_ms2']],axis=1);ds=np.column_stack([vals[k] for k in labels])
result=score(t,u,acc,ds,30.,target)
if 'stress_column' in result:result['element_label']=labels[result.pop('stress_column')]
# Diagnostic partial-window calculations are kept outside the formal comparison result.
diagnostic=score(t,u,acc,ds,0.,t[-1]);d.close()
Path(out).write_text(json.dumps(dict(formal=result,available_window=diagnostic,element_labels=labels),indent=2))
