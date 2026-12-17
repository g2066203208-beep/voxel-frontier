from __future__ import print_function
import csv, json, math, hashlib
from pathlib import Path
from flange_section_postprocess import decompose
import numpy as np
ROOT=Path(__file__).resolve().parents[2]/'manuscript-history/2026-12-17-inner-ring-study'
RES=ROOT/'peak_columns_f32'
PLAN=ROOT/'inner_peak_read_plan.json'
OUT=ROOT/'inner_column_analysis_v3'
if OUT.exists(): raise RuntimeError('Output directory already exists')
OUT.mkdir()
plan=json.loads(PLAN.read_text())
a=1.0/math.sqrt(3.0)
# Abaqus 8-node brick ordering: nodes 1-4 on face 1-2-3-4, nodes 5-8 opposite.
node_signs=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
ip_signs=dict(enumerate(((x,y,z) for z in (-a,a) for y in (-a,a) for x in (-a,a)),1))
components=('S11','S22','S33','S12','S13','S23')
def coord_at(nodes,ip):
 xi,eta,zeta=ip_signs[ip]; out=[0.,0.,0.]
 for xyz,(sx,sy,sz) in zip(nodes,node_signs):
  w=(1+xi*sx)*(1+eta*sy)*(1+zeta*sz)/8.0
  for j in range(3):out[j]+=w*xyz[j]
 return out
def tensor(s):
 return [[s[0],s[3],s[4]],[s[3],s[1],s[5]],[s[4],s[5],s[2]]]
def vec6(t):return [t[0][0],t[1][1],t[2][2],t[0][1],t[0][2],t[1][2]]
def mises(s):
 return math.sqrt(.5*((s[0]-s[1])**2+(s[1]-s[2])**2+(s[2]-s[0])**2)+3*(s[3]**2+s[4]**2+s[5]**2))
def cyl(s,xyz):
 x,_,z=xyz; r=math.hypot(x,z); er=(x/r,0.,z/r); et=(z/r,0.,-x/r); ey=(0.,1.,0.)
 q=(er,et,ey); g=tensor(s)
 t=[[sum(q[i][k]*g[k][l]*q[j][l] for k in range(3) for l in range(3)) for j in range(3)] for i in range(3)]
 return vec6(t)
records={}
for case,fn in [('EQ04','EQ04_peak_column_raw.csv'),('WIND600_EQ04','WIND600_EQ04_peak_column_raw.csv')]:
 with (RES/fn).open(newline='') as f:
  for row in csv.DictReader(f):
   key=(row['element'],row['ip'],row['field_role'])
   records.setdefault(case,{})[key]=row
 assert len(records[case])==48,(case,len(records[case]))
def stress(row): return [float(row['S'+x+'_MPa']) for x in ('11','22','33','12','13','23')]
def project_line(points,thick):
 points=sorted(points,key=lambda p:p['y'])
 y=[p['y'] for p in points]; s=[p['s'] for p in points]; w=[p['w'] for p in points]
 if len(points)!=6 or any(y[i]>=y[i+1] for i in range(5)):raise ValueError('Bad six-point thickness track')
 t=sum(w); ymid=sum(w[i]*y[i] for i in range(6))/t; z=[v-ymid for v in y]
 mem=[sum(w[i]*s[i][j] for i in range(6))/t for j in range(6)]
 mom=[sum(w[i]*z[i]*s[i][j] for i in range(6)) for j in range(6)]
 bend=[6*v/(t*t) for v in mom]
 residual=[[s[i][j]-mem[j]-2*z[i]/t*bend[j] for j in range(6)] for i in range(6)]
 return {'thickness_m':t,'membrane_MPa':mem,'bending_top_MPa':bend,'bottom_linear_MPa':[mem[j]-bend[j] for j in range(6)],'top_linear_MPa':[mem[j]+bend[j] for j in range(6)],'membrane_Mises_MPa':mises(mem),'top_linear_Mises_MPa':mises([mem[j]+bend[j] for j in range(6)]),'bottom_linear_Mises_MPa':mises([mem[j]-bend[j] for j in range(6)]),'sampled_residual_abs_peak_MPa':[max(abs(q[j]) for q in residual) for j in range(6)],'N_local_MN_per_m':[mem[j]*t for j in (0,1,3)],'M_local_MNm_per_m':[mom[j] for j in (0,1,3)]}
summary={'read_only':True,'solver_invoked':False,'reconstruction':'Gravity end-state S + same-point modal-dynamic perturbation S; not nonlinear response','cases':{},'method':{'coordinate_basis':'radial/tangential/vertical at each reference C3D8I integration-point coordinate','ip_coordinates':'trilinear element map with 2x2x2 Gauss points, Abaqus 3D solid integration point numbering figure','stress_units':'MPa; SI source converted from Pa','section_projection':'six-point Gauss-weighted membrane/linear-bending projection across three stacked elements; residual retains nonlinear through-thickness variation'} }
raw=[];decomp=[]
for case,cfg in plan['cases'].items():
 nod={int(n):[float(v) for v in xyz] for n,xyz in cfg['nodes'].items()}; rows=records[case]
 ipdata={}
 for el,erec in cfg['elements'].items():
  en=int(el); xyz=[nod[int(n)] for n in erec['connectivity']]
  ys=[v[1] for v in xyz]; lo=sum(ys[:4])/4; hi=sum(ys[4:])/4; h=hi-lo
  if h<=0 or abs(h-1.0/30.0)>1e-6: raise ValueError('Unexpected layer thickness %.12g in element %s'%(h,el))
  for ip in range(1,9):
   base=rows[(el,str(ip),'base')]; dyn=rows[(el,str(ip),'stored_perturbation')]
   b=stress(base); d=stress(dyn); total=[b[j]+d[j] for j in range(6)]
   p=coord_at(xyz,ip); locb=cyl(b,p); locd=cyl(d,p); loct=cyl(total,p)
   ipdata[(el,ip)]={'p':p,'weight':h/2.,'base':locb,'delta':locd,'total':loct,'base_global':b,'delta_global':d,'total_global':total,'peeq_base':base['stored_PEEQ'],'peeq_dyn':dyn['stored_PEEQ']}
   raw.append([case,el,ip,p[0],p[1],p[2],math.hypot(p[0],p[2]),*b,*d,*total,mises(b),mises(d),mises(total),base['stored_PEEQ'],dyn['stored_PEEQ']])
 # four through-thickness Gauss tracks per radial/circumferential location; IP k and k+4 pair.
 case_summary={'dynamic_step':cfg['dynamic_step'],'dynamic_time_s':cfg['time_s'],'gravity_time_s':float(base['time_s']),'element_count':3,'integration_points_per_frame':24,'global_total_mises_max_MPa':max(mises(q['total_global']) for q in ipdata.values()),'global_total_mises_min_MPa':min(mises(q['total_global']) for q in ipdata.values()),'dynamic_PEEQ_available':any(q['peeq_dyn'] not in ('',None) for q in ipdata.values()),'gravity_PEEQ_unique':[q['peeq_base'] for q in ipdata.values()]}
 track_summaries=[]
 for track in range(1,5):
  track_out={'track':track,'r_mean_m':sum(math.hypot(ipdata[(e,ip)]['p'][0],ipdata[(e,ip)]['p'][2]) for e in cfg['elements'] for ip in (track,track+4))/6.}
  for state in ('base','delta','total'):
   pts=[]
   for el in cfg['elements']:
    for ip in (track,track+4):
     q=ipdata[(el,ip)]; pts.append({'y':q['p'][1],'w':q['weight'],'s':q[state],'g':q[state+'_global']})
   r=project_line(pts,None)
   if abs(r['thickness_m']-0.1)>1e-9: raise ValueError('Quadrature weights do not span 100 mm physical section')
   x,_,z=q['p']; rad=math.hypot(x,z); basis=[[x/rad,0,z/rad],[z/rad,0,-x/rad],[0,1,0]]
   pts.sort(key=lambda v:v['y']);check=decompose([v['g'] for v in pts],[v['y'] for v in pts],[v['w'] for v in pts],min(v[1] for v in nod.values()),max(v[1] for v in nod.values()),basis)
   for field in ['membrane','bending_top','sampled_residual_abs_peak']:np.testing.assert_allclose(check[field],r[field+'_MPa'],rtol=0,atol=1e-8)
   r.update({key:check[key] for key in ['force_residual','moment_residual']})
   track_out[state]=r
   decomp.append([case,track,state,case_summary['gravity_time_s'] if state=='base' else case_summary['dynamic_time_s'],case_summary['dynamic_time_s'],track_out['r_mean_m'],r['thickness_m'],*r['membrane_MPa'],*r['bending_top_MPa'],*r['sampled_residual_abs_peak_MPa'],*r['N_local_MN_per_m'],*r['M_local_MNm_per_m'],r['membrane_Mises_MPa'],r['top_linear_Mises_MPa'],r['bottom_linear_Mises_MPa']])
  track_summaries.append(track_out)
 case_summary['stress_tensor_range_MPa']={k:{'min':min(q['total'][j] for q in ipdata.values()),'max':max(q['total'][j] for q in ipdata.values())} for j,k in enumerate(('rr','tt','yy','rt','ry','ty'))}
 case_summary['tracks']=track_summaries
 summary['cases'][case]=case_summary
with (OUT/'inner_peak_total_six_components.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','element','ip','x_m','y_m','z_m','r_m']+['base_'+q+'_MPa' for q in components]+['delta_'+q+'_MPa' for q in components]+['total_'+q+'_MPa' for q in components]+['base_Mises_MPa','delta_Mises_MPa','total_Mises_MPa','base_PEEQ','dynamic_PEEQ']);w.writerows(raw)
with (OUT/'inner_through_thickness_projection.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','track','stress_state','step_time_s','associated_dynamic_s','r_mean_m','thickness_m']+['membrane_'+q+'_MPa' for q in ('rr','tt','yy','rt','ry','ty')]+['bending_top_'+q+'_MPa' for q in ('rr','tt','yy','rt','ry','ty')]+['sampled_residual_abs_peak_'+q+'_MPa' for q in ('rr','tt','yy','rt','ry','ty')]+['N_rr_MN_m','N_tt_MN_m','N_rt_MN_m','M_rr_MNm_m','M_tt_MNm_m','M_rt_MNm_m','membrane_Mises_MPa','linear_top_Mises_MPa','linear_bottom_Mises_MPa']);w.writerows(decomp)
summary['input_csv_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in RES.glob('*.csv')}
summary['plan_sha256']=hashlib.sha256(PLAN.read_bytes()).hexdigest()
(OUT/'inner_peak_analysis.json').write_text(json.dumps(summary,indent=2)+'\n')
for k,v in summary['cases'].items():
 print(k,v['global_total_mises_max_MPa'],[(round(t['r_mean_m'],5),*[round(t[j]['bending_top_MPa'][0],4) for j in ('base','delta','total')],round(t['total']['membrane_MPa'][0],4)) for t in v['tracks']])
