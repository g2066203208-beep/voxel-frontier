"""abaqus python extract_full.py model.odb exact_submitted.inp output.json"""
from pathlib import Path
import csv,sys,json,re,hashlib
import numpy as np
from odbAccess import openOdb
odb,deck,out=map(Path,sys.argv[1:4]);inp=deck.read_text(errors='replace');db=openOdb(str(odb),readOnly=True)
steps=dict((m[1].strip(),m[2]) for m in re.finditer(r'^\*Step,\s*name=([^,\n]+)[^\n]*\n([\s\S]*?)^\*End Step',inp,re.M|re.I))
def duration(body):
 m=re.search(r'^\*(?:Static|Dynamic)(?:,[^\n]*)?\s*\n\s*([^*\n]+)',body,re.I|re.M)
 return float(m[1].split(',')[1]) if m else None
def ground_acceleration(text,body,times):
 loads=list(re.finditer(r'^\*Dload,[^\n]*amplitude=(EQ_[^,\s]+)[^\n]*\n\s*,\s*GRAV,([^\n]+)',body,re.I|re.M))
 acceleration=np.zeros((len(times),2))
 if not loads:return acceleration
 assert len(loads)==2
 for m in loads:
  amp=m[1];factor,x,y,z=map(float,m[2].split(','));assert y==0
  match=re.search(r'^\*Amplitude, name='+re.escape(amp)+r'(?:,[^\n]*)?\s*\n([^*]+)',text,re.I|re.M);assert match
  vals=np.fromstring(','.join(v.strip().rstrip(',') for v in match[1].strip().splitlines()),sep=',').reshape(-1,2)
  assert np.all(np.diff(vals[:,0])>0) and times[0]>=vals[0,0]-1e-6 and times[-1]<=vals[-1,0]+1e-4
  acceleration-=np.interp(times,vals[:,0],vals[:,1])[:,None]*np.array([x,z])*factor
 return acceleration
summary={};joint_rows=[]
for name in db.steps.keys():
 step=db.steps[name];frames=step.frames;target=duration(steps[name]);last=frames[-1].frameValue if len(frames) else None
 ans=dict(frames=len(frames),last_saved_frame=last,input_duration=target,field_reaches_end=(abs(last-target)<max(1e-6,target*1e-6) if last is not None and target else None))
 summary[name]=ans
 if not len(frames):continue
 if name in ('PT_BALANCE','Gravity','GRAVITY_CHECK'):
  ins=db.rootAssembly.instances['PT_36X15P2-1'];f=frames[-1];es={v.elementLabel:float(v.data[0]) for v in f.fieldOutputs['S'].getSubset(region=ins).values};us={v.nodeLabel:v.data for v in f.fieldOutputs['U'].getSubset(region=ins).values};pos={n.label:np.array(n.coordinates,dtype=float)+us[n.label] for n in ins.nodes}
  mat=re.search(r'\*Solid Section,[^\n]*material=STRAND_1860[^\n]*\n\s*([\d.Ee+-]+)',inp,re.I);area=float(mat[1]);forces=[]
  for e in ins.elements:
   i,j=e.connectivity;dx=pos[j]-pos[i];n=area*es[e.label];forces.append(dict(element=e.label,axial_N=n,vertical_tension_N=n*abs(dx[1])/np.linalg.norm(dx)))
  assert len(forces)==36;ans['strands']=forces;ans['vertical_sum_MN']=sum(z['vertical_tension_N'] for z in forces)/1e6
 if not re.search(r'^\*Dynamic',steps[name],re.M|re.I):continue
 rp=next(iter(db.rootAssembly.nodeSets['SET_RNA_RP'].nodes[0])).label
 hr=step.historyRegions['Node ASSEMBLY.'+str(rp)].historyOutputs
 xy=[np.array(hr[k].data) for k in ('U1','U3','A1','A3')];assert all(np.array_equal(xy[0][:,0],a[:,0]) for a in xy)
 times=xy[0][:,0];ground=ground_acceleration(inp,steps[name],times);absolute=np.column_stack([xy[2][:,1],xy[3][:,1]])+ground
 base=out.with_name(out.stem+'_'+name+'_RP.csv');np.savetxt(str(base),np.column_stack([times]+[a[:,1] for a in xy]+[ground,absolute]),header='time_s,U1_m,U3_m,A1_relative_ms2,A3_relative_ms2,ground_X_ms2,ground_Z_ms2,A1_absolute_ms2,A3_absolute_ms2',delimiter=',',comments='')
 for label,mask in [('all',times>=0),('after_30s',times>=30)]:
  if np.any(mask):ans[label+'_horizontal_peak']=dict(U_m=float(np.hypot(xy[0][mask,1],xy[1][mask,1]).max()),A_absolute_ms2=float(np.linalg.norm(absolute[mask],axis=1).max()))
 pairs={}
 for reg in step.historyRegions.values():
  for k in reg.historyOutputs.keys():
   if not k.startswith('CAREA') or 'SURF_BOTTOM/ASSEMBLY_CSEG_' not in k:continue
   pair=k.split()[-1];hist=np.array(reg.historyOutputs[k].data);row=dict(step=name,surface=pair)
   for window,t0 in [('all',0),('after_30s',30)]:
    h=hist[hist[:,0]>=t0];row[window]=None
    if len(h):
     j=h[:,1].argmin();row[window]=dict(min_area_m2=float(h[j,1]),min_area_fraction=float(h[j,1]/hist[0,1]) if hist[0,1]>0 else None,area_time=float(h[j,0]),max_opening_saved_m=None)
   pairs[pair]=row
 # Read each field frame once regardless of number of joints.
 for frame in frames:
  for k in frame.fieldOutputs.keys():
   if not k.startswith('COPEN '):continue
   pair=k.split()[-1]
   if pair not in pairs:continue
   best=None
   for block in frame.fieldOutputs[k].bulkDataBlocks:
    data=np.asarray(block.data).reshape(-1)
    if not len(data):continue
    idx=int(data.argmax());value=max(0,float(data[idx]))
    if best is None or value>best[0]:best=[value,float(frame.frameValue),int(block.nodeLabels[idx])]
   if best is None:continue
   for window,t0 in [('all',0),('after_30s',30)]:
    win=pairs[pair][window]
    if win is None or frame.frameValue<t0:continue
    old=win['max_opening_saved_m']
    if old is None or best[0]>old[0]:win['max_opening_saved_m']=best
 joint_rows.extend(pairs.values())
 ans['contact_pairs']=sum(row['step']==name for row in joint_rows);assert ans['contact_pairs']==30
db.close();out.write_text(json.dumps(dict(deck_sha256=hashlib.sha256(deck.read_bytes()).hexdigest(),steps=summary,joints=joint_rows),ensure_ascii=False,indent=2),encoding='utf8')
