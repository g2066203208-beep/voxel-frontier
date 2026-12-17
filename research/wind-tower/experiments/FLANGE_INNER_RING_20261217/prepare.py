#!/usr/bin/env python3
"""Prepare two independent locally thickened flange study inputs; NEVER run Abaqus.
The source is the archived paired R57_EQ04 input, not an unidentified live CAE.
Candidate dimensions are explicit research parameters, not claimed optimal sizes.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,math,re,sys
from pathlib import Path
import numpy as np

SOURCE_SHA='c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'
HEAD_MAIN='fd3adc896f12227edee53dd51baef9a445b67287'
NAT=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
IP=np.array([[x,y,z] for z in (-1,1) for y in (-1,1) for x in (-1,1)],float)/math.sqrt(3)
FACES={1:[0,1,2,3],2:[4,7,6,5],3:[0,4,5,1],4:[1,5,6,2],5:[2,6,7,3],6:[3,7,4,0]}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def att(h,k):
 m=re.search(r'(?:^|,)\s*'+re.escape(k)+r'\s*=\s*([^,]+)',h,re.I)
 return m[1].strip() if m else None

def blocks(s):
 h=None;rows=[]
 for line in s.splitlines():
  l=line.strip()
  if not l or l.startswith('**'):continue
  if l.startswith('*'):
   if h is not None:yield h,rows
   h=l;rows=[]
  else:rows.append(l)
 if h is not None:yield h,rows

def part(s,name):
 m=re.search(r'(?ims)^\*Part,\s*name='+re.escape(name)+r'\s*\n.*?^\*End Part[^\n]*',s)
 if not m:raise ValueError('Part missing: '+name)
 n={};e={};sets={};surfaces={}
 for h,rows in blocks(m[0]):
  k=h.split(',')[0].lower()
  if k=='*node':
   for l in rows:
    v=l.split(',');n[int(v[0])]=np.array(list(map(float,v[1:4])))
  elif k=='*element':
   for l in rows:
    v=[int(x) for x in l.split(',') if x.strip()];e[v[0]]=v[1:]
  elif k=='*elset':
   v=[x.strip() for l in rows for x in l.split(',') if x.strip()]
   if re.search(r'(?i),\s*generate\b',h):v=[i for a in range(0,len(v),3) for i in range(int(v[a]),int(v[a+1])+1,int(v[a+2]))]
   else:v=[int(x) if x.isdigit() else x for x in v]
   sets[att(h,'elset')]=v
  elif k=='*surface':surfaces[att(h,'name')]=rows
 im=re.search(r'(?ims)^\*Instance,\s*name='+re.escape(name)+r'-1,\s*part='+re.escape(name)+r'\s*\n(.*?)^\*End Instance',s)
 if not im:raise ValueError('Instance missing: '+name)
 lines=[x for x in im[1].splitlines() if x.strip() and not x.startswith('**')]
 if len(lines)>1:raise ValueError('Unexpected native rotation/placement')
 tr=np.zeros(3) if not lines else np.array([float(x) for x in lines[0].split(',') if x.strip()])
 assert tr.shape==(3,)
 return {'span':m.span(),'text':m[0],'nodes':n,'elements':e,'sets':sets,'surfaces':surfaces,'tr':tr}

def setids(p,name):
 a=[]
 for x in p['sets'][name]:a.extend(setids(p,x) if isinstance(x,str) else [x])
 return a

def polygons(p,sn):
 a=[]
 for line in p['surfaces'][sn]:
  snum,face=map(str.strip,line.split(','))
  for el in setids(p,snum):
   ids=[p['elements'][el][i] for i in FACES[int(face[1:])]]
   a.append((el,ids,np.array([p['nodes'][n]+p['tr'] for n in ids])))
 return a

def inside(point,polys):
 for _,_,x in polys:
  v=x[:,[0,2]];edge=np.roll(v,-1,axis=0)-v;d=point-v;c=edge[:,0]*d[:,1]-edge[:,1]*d[:,0]
  if np.all(c>=-1e-10) or np.all(c<=1e-10):return True
 return False

def shape(x):return np.prod(1+x[:,None,:]*NAT[None,:,:],axis=2)/8
SH=shape(IP)
DS=[]
for q in IP:
 d=np.zeros((8,3))
 for k in range(3):
  other=[j for j in range(3) if j!=k]
  d[:,k]=NAT[:,k]*np.prod(1+NAT[:,other]*q[other],axis=1)/8
 DS.append(d)
DS=np.array(DS)

def volume(nodes,elements):
 xyz=np.array([[nodes[n] for n in ids] for ids in elements.values()])
 J=np.einsum('eni,gnj->egij',xyz,DS);det=np.linalg.det(J)
 if not np.isfinite(det).all() or np.min(det)<=0:raise ValueError('Non-positive geometry Jacobian')
 return float(det.sum()),float(det.min()),float(det.max())

def prof(r):
 q=np.clip((np.asarray(r)-2.15)/.20,0,1)
 return 1-3*q*q+2*q*q*q

def replace_nodes(p,updated):
 rows=p['text'].splitlines(keepends=True);active=False;seen=set()
 for i,line in enumerate(rows):
  s=line.strip()
  if s.startswith('*') and not s.startswith('**'):active=s.lower()=='*node';continue
  if active and s and not s.startswith('**'):
   vals=s.split(',');label=int(vals[0])
   if label in updated:
    rows[i]=str(label)+', '+', '.join(format(float(v),'.15g') for v in updated[label])+'\n';seen.add(label)
 assert seen==set(updated)
 return ''.join(rows)

def extract_anchors(text,f,pt):
 ass=re.search(r'(?ims)^\*Assembly[^\n]*\n.*?^\*End Assembly',text)[0];sets={}
 for h,rows in blocks(ass):
  if h.lower().startswith('*nset'):
   name=att(h,'nset')
   if name.startswith(('FL_A','SET_PT_TOP_NODE')):sets[name]=[int(x.strip()) for l in rows for x in l.split(',') if x.strip()]
 records=[];eqs=[]
 for h,rows in blocks(text):
  if h.lower()=='*equation' and 'SET_PT_TOP_NODE' in '\n'.join(rows):
   eqs.append(h+'\n'+'\n'.join(rows))
   terms=[tuple(x.strip() for x in l.split(',')) for l in rows[1:]]
   if int(terms[0][1])!=2:continue
   anchor=int(terms[0][0][-2:]);node=sets[terms[0][0]][0]
   ids=[sets[t[0]][0] for t in terms[1:]];w=np.array([-float(t[2]) for t in terms[1:]])
   xyz=np.array([f['nodes'][n]+f['tr'] for n in ids]);target=pt['nodes'][node]+pt['tr']
   assert abs(sum(w)-1)<1e-12
   records.append({'anchor':anchor,'pt_top_node':node,'target_m':target.tolist(),'flange_nodes':ids,'weights':w.tolist(),'centroid_error_m':float(np.linalg.norm(w@xyz-target)),'radius_m':float(np.linalg.norm(target[[0,2]]))})
 records.sort(key=lambda x:x['anchor']);assert len(records)==36 and len(eqs)==108
 return records,eqs

def writecsv(p,rows):
 if not rows:return
 with p.open('w',newline='',encoding='utf8') as h:
  w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def prepare(inp,out):
 if sha(inp)!=SOURCE_SHA:raise ValueError('Expected exact archived paired R57_EQ04 input')
 if out.exists():raise FileExistsError('Choose a new output folder')
 out.mkdir(parents=True)
 text=inp.read_text(encoding='utf8');f=part(text,'FLANGE_SOLID');pt=part(text,'PT_36X15P2');st=part(text,'SSEG_01');co=part(text,'CSEG_31')
 assert len(f['nodes'])==10368 and len(f['elements'])==6912 and len(pt['elements'])==36
 anchors,eqs=extract_anchors(text,f,pt)
 assert max(abs(x['radius_m']-1.75) for x in anchors)<1e-6
 steel=polygons(st,'SURF_BOTTOM');bearing=polygons(f,'SURF_BEARING');concrete=polygons(co,'SURF_TOP')
 bearingnodes={n for _,ids,_ in bearing for n in ids}
 steelfnodes={n for n,x in f['nodes'].items() if abs(x[1]-.100000001)<1e-8 and inside(x[[0,2]],steel)}
 assert steelfnodes and max(prof(np.linalg.norm(f['nodes'][n][[0,2]])) for n in steelfnodes)==0
 cr=np.concatenate([p[2] for p in concrete]);nominal_support_inner=float(np.min(np.linalg.norm(cr[:,[0,2]],axis=1)))
 stress_matches=[rows for h,rows in blocks(text) if h.lower().startswith('*initial conditions') and str(att(h,'type')).lower()=='stress']
 init=[l for rows in stress_matches for l in rows if l.upper().startswith('PT_36X15P2-1.')];assert len(init)==1
 sigma0=float(init[0].split(',')[1]);area_rows=[rows for h,rows in blocks(pt['text']) if h.lower().startswith('*solid section')];assert len(area_rows)==1
 A=float(area_rows[0][0].split(',')[0]);assert abs(A-.00112)<1e-12
 matname='Q355_FLANGE_PLATE_T100'
 mm=re.search(r'(?ims)^\*Material,\s*name='+matname+r'\s*\n.*?(?=^\*Material|\Z)',text)
 assert mm and re.search(r'(?im)^\*Plastic\s*\n\s*3\.15e\+08,0\.',mm[0])
 baseV,jmin,jmax=volume(f['nodes'],f['elements']);rho=7850.
 controls=[]
 for e,ip,role in [(6082,6,'EQ_total_screen'),(6114,5,'WE_total_screen'),(6756,6,'wind_WE_perturbation'),(6734,7,'pilot_PEEQ_growth')]:
  xyz=np.array([f['nodes'][n]+f['tr'] for n in f['elements'][e]]);p=(SH@xyz)[ip-1]
  controls.append({'element':e,'ip':ip,'role':role,'x_m':float(p[0]),'y_m':float(p[1]),'z_m':float(p[2]),'radius_m':float(np.linalg.norm(p[[0,2]])),'under_steel_wall':inside(p[[0,2]],steel),'above_bearing_surface':inside(p[[0,2]],bearing),'thickening_profile':float(prof(np.linalg.norm(p[[0,2]])))})
 candidates=[];changes=[]
 for mmadd in (20,40):
  dt=mmadd/1000.;tag='IR'+str(100+mmadd);newf={}
  for n,x in f['nodes'].items():
   v=x.copy();v[1]=x[1]*(1+dt*float(prof(np.linalg.norm(x[[0,2]])))/.100000001)
   if not np.array_equal(v,x):newf[n]=v
  nf={**f['nodes'],**newf};newpt={}
  for a in anchors:
   n=a['pt_top_node'];v=pt['nodes'][n].copy();v[1]+=dt;newpt[n]=v
  assert all(np.array_equal(nf[n],f['nodes'][n]) for n in bearingnodes|steelfnodes)
  assert max(abs(newpt[a['pt_top_node']][1]-pt['nodes'][a['pt_top_node']][1]-dt) for a in anchors)<1e-12
  err=[]
  for a in anchors:
   old=np.array(a['weights'])@np.array([f['nodes'][n]+f['tr'] for n in a['flange_nodes']])-np.array(a['target_m'])
   new=np.array(a['weights'])@np.array([nf[n]+f['tr'] for n in a['flange_nodes']])-(newpt[a['pt_top_node']]+pt['tr'])
   err.append(float(np.linalg.norm(new-old)))
  assert max(err)<1e-12
  newname='Q355_AR_MACHINED_BLANK_T'+str(100+mmadd)
  newmat=mm[0].replace(matname,newname)
  newmat,count=re.subn(r'(?im)^(\*Plastic\s*\n)\s*3\.15e\+08,0\.',r'\g<1> 2.95e+08,0.',newmat);assert count==1
  ftext=replace_nodes(f,newf).replace('material='+matname,'material='+newname)
  pttext=replace_nodes(pt,newpt)
  modifications=[(f['span'],ftext),(pt['span'],pttext),(mm.span(),newmat)]
  candidate=text
  for (lo,hi),s in sorted(modifications,reverse=True):candidate=candidate[:lo]+s+candidate[hi:]
  assert candidate.count(newname)==2 and matname not in candidate
  def skeleton(s):
   for name in ('FLANGE_SOLID','PT_36X15P2'):
    m=part(s,name);lo,hi=m['span'];s=s[:lo]+'<PART '+name+'>\n'+s[hi:]
   s=re.sub(r'(?ims)^\*Material,\s*name=Q355_(?:FLANGE_PLATE_T100|AR_MACHINED_BLANK_T\d+)\s*\n.*?(?=^\*Material|\Z)','<FLANGE MATERIAL>\n',s)
   return s
  assert skeleton(candidate)==skeleton(text)
  cf=part(candidate,'FLANGE_SOLID');cp=part(candidate,'PT_36X15P2')
  assert cf['elements']==f['elements'] and cp['elements']==pt['elements']
  assert cf['surfaces']==f['surfaces'] and cf['sets']==f['sets']
  for eq in eqs:assert eq in candidate
  for h,rows in blocks(text):
   if h.lower().startswith(('*initial conditions','*tie')):assert h+'\n'+'\n'.join(rows) in candidate
  vol,mind,maxd=volume(cf['nodes'],cf['elements'])
  fn=out/(tag+'_paired_EQ04_PREPARED_NOT_RUN.inp');fn.write_text(candidate,encoding='utf8')
  massdiff=rho*(vol-baseV)
  tendon_massdiff=36*A*rho*dt
  r=1+dt/.1
  rec={'name':tag,'inner_thickness_mm':100+mmadd,'outer_thickness_mm':100,'plate_nominal_blank_yield_MPa':295,'flange_mass_kg':rho*vol,'added_flange_mass_kg':massdiff,'added_tendon_mass_kg':tendon_massdiff,'added_total_mass_kg':massdiff+tendon_massdiff,'flange_mass_increase_percent':100*(vol/baseV-1),'inner_elastic_bending_stiffness_ratio':r**3,'inner_elastic_membrane_stiffness_ratio':r,'inner_unit_width_first_yield_moment_ratio':(295/315)*r*r,'new_node_count':0,'changed_flange_nodes':len(newf),'changed_tendon_top_nodes':len(newpt),'fixed_bearing_nodes':len(bearingnodes),'fixed_steel_footprint_nodes':len(steelfnodes),'original_anchor_gap_change_max_m':max(err),'min_jacobian_m3':mind,'original_steps_and_loads_unchanged':True,'file':fn.name,'sha256':sha(fn),'bytes':fn.stat().st_size,'status':'GEOMETRY_MATERIAL_PREPARATION_COMPLETE_NO_ABAQUS_RUN'}
  candidates.append(rec)
  for n,v in newf.items():changes.append({'case':tag,'part':'FLANGE_SOLID','node':n,'old_y_m':float(f['nodes'][n][1]),'new_y_m':float(v[1])})
  for n,v in newpt.items():changes.append({'case':tag,'part':'PT_36X15P2','node':n,'old_y_m':float(pt['nodes'][n][1]),'new_y_m':float(v[1])})
 writecsv(out/'control_geometry.csv',controls);writecsv(out/'node_changes.csv',changes)
 writecsv(out/'candidate_comparison.csv',candidates)
 writecsv(out/'anchors.csv',[{'anchor':a['anchor'],'radius_m':a['radius_m'],'target_y_m':a['target_m'][1],'flange_nodes':','.join(map(str,a['flange_nodes'])),'weights':','.join(map(str,a['weights'])),'initial_gap_m':a['centroid_error_m']} for a in anchors])
 report={'source_commit':HEAD_MAIN,'source_inp_sha256':SOURCE_SHA,'source_input':'paired R57_EQ04, no assumption it is the returned R4_WIND600_EQ04 deck','baseline_flange_mass_kg':rho*baseV,'baseline_flange_volume_m3':baseV,'anchor_count':36,'anchor_radius_m':1.75,'concrete_top_nominal_inner_radius_m':nominal_support_inner,'nominal_unsupported_radial_arm_m':nominal_support_inner-1.75,'initial_tendon_stress_Pa':sigma0,'one_tendon_area_m2':A,'initial_total_tendon_force_N':36*A*sigma0,'initial_force_scope':'input initial stress times native area, not equilibrium reaction','candidate_shape':{'inner_plateau_until_radius_m':2.15,'smooth_taper_end_radius_m':2.35,'shape':'g=1 for r<=2.15; 1-3u^2+2u^3 for u=(r-2.15)/0.20 in (0,1); g=0 for r>=2.35; h=0.1+delta*g','deltas_mm':[20,40],'parameter_origin':'author-selected 20% and 40% local thickness perturbations to cover measured inner control radius; not dimensions borrowed from literature'},'baseline_material_yield_MPa':315,'candidate_material_assumption':'one-piece machined Q355 hot-rolled nominal blank of 120 or 140 mm, minimum yield 295 MPa for whole part; no invented weld/composite material','candidates':candidates,'controls':controls,'reference_urls':['https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=D03B384873BCBA464E179A11EE14A89E','https://www.narsei.com/wp-content/uploads/2022/03/GB-T-1591-2018.pdf','https://doi.org/10.1016/j.engstruct.2023.115622','https://doi.org/10.1016/j.ymssp.2025.112583','https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-stresslinear.htm'],'scope':'Geometric/section-property comparison and complete independent input preparation. No reduced FE stress, displacement or PEEQ has been computed. No native Abaqus Data Check. Local candidate does not alter existing baseline.','solver_invoked':False}
 (out/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inp',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.inp,a.out)
