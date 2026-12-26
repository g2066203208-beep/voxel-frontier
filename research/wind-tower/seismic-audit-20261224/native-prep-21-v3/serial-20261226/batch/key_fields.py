"""Recoverable field snapshots from completed NEW21 jobs. Mesh retained in the verified run.inp."""
from pathlib import Path as P
from wind_read import read_field,element_array,fsha,vm
import sys,json,numpy as np,zipfile,csv,re
from odbAccess import openOdb
from abaqusConstants import NODAL,INTEGRATION_POINT
assert __debug__
p=P.cwd()
k=p.name
assert re.fullmatch('NEW21_I8R_R0[1-7]_A100',k) and not P('run.lck').exists()
s=json.load(open('pilot_results.json'))
assert s['case']==k and fsha('run.inp')==s['inp_sha256'] and fsha('run.odb')==s['odb_sha256']
job=json.load(open('job.json'))
out=P(k+'_fields.zip')
assert not out.exists()
geo=json.load(open('geometry/geometry.json'))
T=np.loadtxt('verified/PT_stress_frames.csv',delimiter=',',skiprows=1)
peaks=list(csv.DictReader(open('verified/critical_stress_peaks.csv')))
control=set(int(r[2]) for r in s['critical_fields'])
for r in peaks:
    if r['region']=='PT_36X15P2':control.add(int(r['frame']))
control.update([int(T[:,-1].argmax()),int(T[:,-1].argmin())])
def nearest(x):return int(np.argmin(abs(T[:,1]-x)))
control.update(nearest(s['rna'][a+'_peak_s']) for a in ['U','A'])
control.update(nearest(s[x]['time_s']) for x in ['sampled_base_horizontal_delta_moment_MNm','sampled_base_horizontal_delta_shear_MN'])
assert len(control)<=13
receipt=dict(key=k,inp=s['inp_sha256'],source_odb=s['odb_sha256'],units='SI; U,A relative; gravity state and separate dynamic stress increments. Mesh in run.inp. Only saved frames nearest RNA peaks.',frames={},components={})
d=openOdb(path='run.odb',readOnly=True)
try:
 st=d.steps[job['step']]
 assert len(st.frames)==s['field_frames']
 gr=d.steps['Gravity'].frames[-1]
 regs=geo['regions']
 parts={r['instance'] for r in regs.values()}
 assert len(parts)==37
 inventory={}
 with zipfile.ZipFile(out,'x',8,compresslevel=3) as z:
  for index in [-1]+sorted(control):
   frame=gr if index<0 else st.frames[index]
   name='gravity' if index<0 else 'f%04d'%index
   if index>=0:assert abs(frame.frameValue-T[index,1])<1.e-5
   receipt['frames'][name]=float(frame.frameValue)
   fields={}
   for field in ('S','E','U','RF','A','PEEQ'):
    if field not in frame.fieldOutputs:
     assert field not in ('S','U')
     continue
    typ='node' if field in ['U','RF','A'] else 'element'
    pos=NODAL if typ=='node' else INTEGRATION_POINT
    present=set()
    for b in frame.fieldOutputs[field].bulkDataBlocks:
     if not b.instance or b.position!=pos:continue
     inst=b.instance.name.upper()
     if inst not in parts:continue
     present.add(inst)
     receipt['components'][field+'_'+inst]=list(b.componentLabels)
    if not present:continue
    if field in ('S','U'):assert present==parts
    values=read_field(frame,field,present,typ)
    for inst,(ids,x) in values.items():
     ref=field+'_'+inst
     key=('base_' if index<0 else 'dyn_')+ref
     if key not in inventory:
      inventory[key]=ids.copy()
      fields[ref+'_ids']=ids.astype('int32')
     else:assert np.array_equal(inventory[key],ids)
     fields[ref]=x.astype('float32')
     assert np.isfinite(fields[ref]).all()
   if index<0:
    grav=fields['S_FLANGE_SOLID-1'].copy()
    gids=fields['S_FLANGE_SOLID-1_ids']
   else:
    assert np.array_equal(gids,inventory['dyn_S_FLANGE_SOLID-1'])
    for reg,metric,i,t,e,ip,val,ang in s['critical_fields']:
     if i!=index or not reg.startswith('FLANGE_R_'):continue
     ii=np.flatnonzero((gids[:,0]==e)&(gids[:,1]==ip))
     assert len(ii)==1
     assert abs(vm((grav[ii].astype(float)+fields['S_FLANGE_SOLID-1'][ii].astype(float))/1e6)[0]-val)<1e-5
   import io
   buf=io.BytesIO()
   np.savez(buf,**fields)
   z.writestr(name+'.npz',buf.getvalue())
  receipt['mapping']='Each dataset has IP or node IDs in corresponding *_ids at first appearance, separately for gravity and dynamic frames, with order checked thereafter. Use the original run.inp local node and element labels.'
  z.writestr('fields.json',json.dumps(receipt,indent=2))
finally:d.close()
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for name in receipt['frames']:
  with np.load(io.BytesIO(z.read(name+'.npz')),allow_pickle=False) as a:
   assert all('S_'+m in a and 'U_'+m in a for m in parts)
receipt.pop('components')
receipt['bytes']=out.stat().st_size
receipt['sha256']=fsha(out)
receipt['parts']=[]
with out.open('rb') as f:
 for i,chunk in enumerate(iter(lambda:f.read(24000000),b''),1):
  if receipt['bytes']<=24000000:part=out
  else:
   part=P(str(out)+'.%03d'%i)
   part.open('xb').write(chunk)
  receipt['parts'].append(dict(name=part.name,sha256=fsha(part),bytes=part.stat().st_size))
P('field_receipt.json').open('x').write(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))

