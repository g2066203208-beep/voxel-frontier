"""Compare complete prestress equilibria. Length m in ODB, stresses Pa, forces N. No crack law.
Usage: python report.py [REF R60 B60 RB60]. Needs numpy; no pandas or external databases.
"""
from pathlib import Path as P
import numpy as np, math, sys, csv, hashlib, json, re
import build as b
from projection import bilinear,interp
tags=sys.argv[1:] or ['REF','R60','B60','RB60']
out=P('data_interior' if 'IR'in tags else 'data_tangent' if 'ZR'in tags else 'data_fine' if 'GR' in tags else 'data_matched' if 'M4' in tags else 'data');out.mkdir(exist_ok=True)
def readjson(f):return json.loads(P(f).read_text('utf-8-sig'))
def export(file,rows):
 with (out/(file+'.csv')).open('w',newline='',encoding='utf8')as fp:
  wr=csv.DictWriter(fp,list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
def hashf(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mises(s):
 a,c,d,*_=s.T
 return np.sqrt(0.5*((a-c)**2+(a-d)**2+(c-d)**2)+3*np.sum(s[:,3:6]**2,axis=1))
def eig(s):
 return np.linalg.eigvalsh(s[:,[[0,3,4],[3,1,5],[4,5,2]]])
def qweights(x,e):
 # Standard brick numbering. Centroid and volume checks on each input.
 X=x[e];pts=b.signs[[0,1,3,2,4,5,7,6]]/np.sqrt(3)
 xs=[];dv=[]
 for point in pts:
  N=np.prod(1+b.signs*point,axis=1)/8
  d=np.stack([b.signs[:,a]*np.prod(np.delete(1+b.signs*point,a,axis=1),axis=1)/8 for a in range(3)])
  xs.append(np.einsum('eij,i->ej',X,N));dv.append(np.linalg.det(d@X))
 Q=np.stack(xs,axis=1).reshape(-1,3);w=np.stack(dv,axis=1).ravel()
 assert w.min()>0
 return Q,w
def mapweights(t,fe):
 ids={k:int(v)-1 for k,v in re.findall(r'\*Nset, nset=(FL_A\d+_[1-6]|SET_PT_TOP_NODE_\d+), instance=[A-Z0-9_-]+\n\s*(\d+)',t)}
 eq={};weights=[];names=[];top=[]
 for chunk in t.split('*Equation\n')[1:]:
  ls=chunk.splitlines();n=int(ls[0]);labels=[v.strip().split(',') for v in ls[1:1+n]]
  head=labels[0][0]
  if not head.startswith('SET_PT_TOP_NODE_'):continue
  v=([ids[p[0]]for p in labels[1:]],[-float(p[2])for p in labels[1:]])
  if head in eq:assert eq[head]==v
  eq[head]=v
 assert len(eq)==36
 for head in sorted(eq,key=ids.get):
  ns,ww=eq[head];weights.append(ww);names.append(ns);top.append(ids[head])
 weights=np.array(weights);assert abs(weights.sum(1)-1).max()<1e-9 and weights.min()>=0
 assert np.array_equal(np.array(top),np.arange(1,72,2))
 return np.array(names),weights
def at(x,ii,ww):return np.einsum('ijk,ij->ik',x[ii],ww)
def allstats(tag):
 base=P('extract')/tag;inp=P(tag)/'trial.inp'
 geom=readjson('geometry_interior.json' if tag in ('IR','IB')else 'geometry_tangent.json' if tag in ('ZR','ZB')else 'geometry_grid.json' if tag in ('GR','GB','G0','GM','ZR','ZB','IR','IB')else 'geometry_matched.json' if tag in ('M4','M6')else 'geometry.json')[tag];ch=readjson(base/'check.json')
 assert geom['sha256']==hashf(inp)==ch['input_sha256']and ch['initial_max_abs_gap_m']<1e-9
 assert ch['frames_after_zero']>=20
 for k,v in ch['data'].items():assert hashf(base/k)==v,k
 assert all(not r['local_axes']for r in ch['layout'].values())
 t=inp.read_text(encoding='ascii')
 rows=list(csv.DictReader((base/'history.csv').open()))
 m=dict(np.load(base/'mesh.npz'));fe=m['F_el']-1
 x=m['F_x'];c=m['C_x'];T=m['T_x']
 a=m['C_el'][:,[1,2,6,5]]-1
 a=a[c[a][:,:,1].min(1)>111.999]
 assert len(a)>=96 and np.max(abs(c[a][:,:,1]-112))<1e-5
 q=c[a]
 ids=np.arange(1297,2593);idx=ids-1;xb=x[idx];r0=b.rad(xb)
 assert np.all(np.diff(r0.reshape(6,216),axis=0)>.04)
 hit=bilinear(xb,q,margin=1.e-5);assert np.all(hit['face']>=0)
 weightsys,weights=mapweights(t,fe)
 anchor0=at(x,weightsys,weights)
 assert np.max(abs(anchor0-T[1::2]))<6e-6
 origloops=b.holes(b.get(),fe)
 loop=np.concatenate([v[3]for v in origloops])
 top=np.isin(fe,loop).any(1);assert top.sum()==360
 hole=np.isin(fe%2592,loop%2592).any(1);assert hole.sum()==1080
 strips=((fe%2592)//216).min(1)
 coords,vol=qweights(b.part(t,b.F)[0],fe)
 assert abs(vol.sum()-geom['flange']['volume_m3'])<1e-7
 rips=b.rad(coords)*1000
 zones=dict(all=np.ones(len(fe),dtype=bool),aperture_top=top,aperture_all=hole,remote=~hole,bearing_neighbours=np.isin(strips,[5,6]),outer_strip=strips==10)
 zones.update({'strip_%02d'%k:strips==k for k in range(11)})
 zones={n:np.flatnonzero(np.repeat(v,8))for n,v in zones.items()}
 xf_r0=b.rad(xb)*1e3
 mean=lambda a:a.reshape(6,216).mean(1)
 L=float(mean(xf_r0)[5]-mean(xf_r0)[0])
 full_area=np.abs(np.sum(q[:,:,0]*np.roll(q[:,:,2],-1,axis=1)-q[:,:,2]*np.roll(q[:,:,0],-1,axis=1),axis=1)).sum()/2
 for k,r in enumerate(rows,1):
  assert int(r['increment'])==int(r['frame'])==k and (float(r['step_time'])>float(rows[k-2]['step_time']) if k>1 else float(r['step_time'])>0)
  z={key:v.astype(float)for key,v in np.load(base/('f%03d.npz'%k)).items()}
  assert np.array_equal(ids,z['contact_ids'])
  g=z['COPEN']*1000;pr=z['CPRESS']/1e6;normal=z['CNORMF'];shear=z['CSHEARF'];fr=normal+shear
  tn=z['T_RF'][::2];T1=T[1::2]+z['T_U'][1::2]
  n=normal[:,1];s=shear[:,1];yy=n+s;py=-tn[:,1];force=yy.sum()
  assert np.all(np.isfinite(pr+g+n+s))and py.min()>0
  assert abs(n.sum()+float(r['CFN2']))<150 and abs(s.sum()+float(r['CFS2']))<150
  res=force-py.sum()
  U=z['F_U'];fu=U[idx];cu=interp(z['C_U'][a],hit);same=(fu[:,1]-cu[:,1])*1000
  err=abs(at(U,weightsys,weights)-z['T_U'][1::2]).max()*1e6
  assert err<1
  Y=q+z['C_U'][a];xf=xb+fu;r1=b.rad(xf)*1000
  p=z['F_PEEQ'];fm=mises(z['F_S']/1e6)
  cval=eig(z['C_S']/1e6);sv=mises(z['S_S']/1e6)
  center=np.average(r1,weights=yy);rt=np.average(b.rad(T1)*1e3,weights=py);arm=center-rt
  # Local radial work-conjugate first moments around the same level. Not a global overturning moment.
  sref=geom['Ri_mm']/1000
  def mom(X,F):
   v=(F*b.unit(X)).sum(1)
   return np.array([np.dot(b.rad(X)-sref,F[:,1]),-np.dot(X[:,1]-112.,v)])/36e3
  acor=at(x+U,weightsys,weights)
  a1=mom(xf,fr);a2=mom(acor,tn)
  rv,rx=a1+a2
  initial_R=np.average(xf_r0,weights=n)
  radNdef=np.average(r1,weights=n)
  gv=mean(g);uv=mean(fu[:,1])*1e3;cv=mean(cu[:,1])*1e3
  pv=mean(same)
  ia=np.argmax(g);ip=np.argmax(pr);ih=np.argmax(p)
  rec=dict(case=tag,increment=k,step_time=float(r['step_time']),e_mm=geom['e_mm'],chi=geom['strip_ratio'],added_mass_kg=geom['weight_delta_kg'],
   gmax_mm=g[ia],max_node=ids[ia],gmin_mm=g.min(),outer_min_mm=g[-216:].min(),outer_mean_mm=gv[-1],inner_mean_mm=gv[0],
   cpmax_MPa=pr[ip],cp_node=ids[ip],n_positive_pressure=int((pr>0).sum()),n_open_gt_0p01mm_without_pressure=int(((g>.01)&(pr==0)).sum()),n_pressure_and_gap_gt_0p01=int(((g>.01)&(pr>0)).sum()),
   positive_pressure_outermost4_MPa=pr[432:].max(),carea_m2=float(r['CAREA']),nominal_footprint_m2=full_area,area_ratio_pct=float(r['CAREA'])/full_area*100,
   normal_MN=n.sum()/1e6,shear_vertical_MN=s.sum()/1e6,net_vertical_MN=force/1e6,tendon_MN=py.sum()/1e6,balance_N=res,residual_pct=100*abs(res)/py.sum(),
   normal_history_abs_err_N=abs(n.sum()+float(r['CFN2'])),shear_history_abs_err_N=abs(s.sum()+float(r['CFS2'])),compatibility_um=err,
   normal_radius_ref_mm=initial_R,normal_radius_def_mm=radNdef,net_radius_def_mm=center,pt_radius_def_mm=rt,vertical_arm_mm=arm,
   vertical_per_bundle_kNm=rv,radial_per_bundle_kNm=rx,local_couple_per_bundle_kNm=rv+rx,settlement_pt_mm=z['T_U'][1::2,1].mean()*1000,
   flange_PEEQ=p[ih],flange_element=ih//8+1,flange_ip=ih%8+1,flange_ip_radius_mm=rips[ih],flange_ip_height_mm=coords[ih,1]*1000,flange_ip_band=strips[ih//8],
   flange_mises_MPa=fm.max(),aperture_top_PEEQ=p[zones['aperture_top']].max(),bearing_neighbours_PEEQ=p[zones['bearing_neighbours']].max(),outer_strip_PEEQ=p[zones['outer_strip']].max(),
   PEEQ_vavg=np.average(p,weights=vol),active_volume_pct=100*vol[p>1e-6].sum()/vol.sum(),
   steel_peak_MPa=sv.max(),steel_element=sv.argmax()//8+1,steel_ip=sv.argmax()%8+1,steel_PEEQ=z['S_PEEQ'].max(),concrete_max_MPa=cval[:,2].max(),concrete_max_element=cval[:,2].argmax()+1,concrete_min_MPa=cval[:,0].min(),concrete_min_element=cval[:,0].argmin()+1,
   plastic_work_J=float(r['ALLPD']),strain_energy_J=float(r['ALLIE']),stabilization_pct=100*float(r['ALLSD'])/float(r['ALLIE']),artificial_pct=100*float(r['ALLAE'])/float(r['ALLIE']),
   L_mm=L,relative_slope_mrad=1e3*(gv[5]-gv[0])/L,flange_rise_mm=uv[-1]-uv[0],support_rise_mm=cv[-1]-cv[0],flange_secant_mrad=1e3*(uv[-1]-uv[0])/L,
   outer_F_U2_mm=uv[-1],outer_C_U2_mm=cv[-1],inner_F_U2_mm=uv[0],inner_C_U2_mm=cv[0],initial_pairs_mean_outer_mm=pv[-1],contact_minus_initial_outer_mm=gv[-1]-pv[-1])
  hist.append(rec)
  for j in range(6):
   u=slice(j*216,(j+1)*216)
   rings.append(dict(case=tag,increment=k,ring=j+1,N=216,rad_ref_mean_mm=mean(xf_r0)[j],rad_def_mean_mm=mean(r1)[j],gmin_mm=g[u].min(),gmean_mm=gv[j],gmax_mm=g[u].max(),peak_pressure_MPa=pr[u].max(),normal_N=n[u].sum(),shear_vertical_N=s[u].sum(),F_U2_mm=uv[j],C_U2_mm=cv[j],relative_U2_mm=pv[j]))
  if k!=len(rows):continue
  assert abs(float(r['step_time'])-1)<1e-6
  vert=bilinear(xf,Y,orth=False)['gap_mm'];orth=bilinear(xf,Y,orth=True)['gap_mm']
  assert abs(res)<100 and gv[-1]>0 and np.max(abs(rec['steel_PEEQ']))<1
  for lab,d in [('vertical',vert),('normal',orth)]:
   rec[lab+'_valid']=int(np.isfinite(d).sum());rec[lab+'_max_mm']=np.nanmax(d)
   rec[lab+'_outer_N']=int(np.isfinite(d[-216:]).sum());rec[lab+'_outer_mean_mm']=np.nanmean(d[-216:]) if rec[lab+'_outer_N'] else ''
  finals[tag]=rec.copy();projs[tag]=(g,vert,orth)
  for i in range(1296):
   def val(v):return v if np.isfinite(v)else ''
   nodes.append(dict(case=tag,label=ids[i],ring=1+i//216,r_mm=xf_r0[i],phi_deg=math.degrees(math.atan2(xb[i,2],xb[i,0]))%360,COPEN_mm=g[i],CPRESS_MPa=pr[i],CSTATUS=val(z['CSTATUS'][i]),CNORMF2_N=n[i],CSHEARF2_N=s[i],flange_dy_mm=fu[i,1]*1e3,initial_pair_dy_mm=same[i],vertical_mm=val(vert[i]),orthogonal_mm=val(orth[i])))
  for name,sn in zones.items():
   j=sn[p[sn].argmax()]
   zones_tab.append(dict(case=tag,zone=name,n_IP=len(sn),min_r_mm=rips[sn].min(),max_r_mm=rips[sn].max(),peak_PEEQ=p[j],element=j//8+1,ip=j%8+1,peak_r_mm=rips[j],peak_y_mm=coords[j,1]*1e3,average_PEEQ=np.average(p[sn],weights=vol[sn]),volume_m3=vol[sn].sum(),plastic_fraction_pct=100*vol[sn][p[sn]>1e-6].sum()/vol[sn].sum(),volume_times_PEEQ_m3=np.dot(vol[sn],p[sn])))
  print(tag,[round(rec[a],7)for a in ('gmax_mm','cpmax_MPa','flange_PEEQ','steel_peak_MPa','concrete_max_MPa','local_couple_per_bundle_kNm','balance_N')],flush=True)
hist=[];rings=[];nodes=[];zones_tab=[];finals={};projs={}
for tag in tags:allstats(tag)
common=np.logical_and.reduce([np.isfinite(p[1]+p[2])for p in projs.values()])
for name,rec in finals.items():
 g,v,n=projs[name]
 rec.update(common_nodes=int(common.sum()),common_gmax_mm=g[common].max(),common_vertical_max_mm=v[common].max(),common_normal_max_mm=n[common].max())
export('end',list(finals.values()))
for r in hist:
 for k in set(r)-set(hist[0]):del r[k]
export('history',hist);export('zones',zones_tab);export('contact',nodes);export('rings',rings)
if all(x in finals for x in ['REF','R60','B60','RB60']):
 tab=[]
 for m in ('gmax_mm outer_mean_mm cpmax_MPa carea_m2 net_vertical_MN pt_radius_def_mm vertical_arm_mm local_couple_per_bundle_kNm flange_PEEQ aperture_top_PEEQ bearing_neighbours_PEEQ outer_strip_PEEQ PEEQ_vavg active_volume_pct steel_peak_MPa concrete_max_MPa concrete_min_MPa plastic_work_J flange_secant_mrad').split():
  y,s,c,f=[finals[t][m]for t in ['REF','R60','B60','RB60']]
  tab.append(dict(metric=m,REF=y,R60=s,B60=c,RB60=f,R60_change_pct=(s/y-1)*100,B60_change_pct=(c/y-1)*100,RB60_change_pct=(f/y-1)*100,B60_min_R60=c-s,if_effects_add=s+c-y,interaction=f-s-c+y))
 export('factorial',tab)
 d={}
 def diff(k):return finals['B60'][k]-finals['R60'][k]
 def avg(k):return .5*(finals['B60'][k]+finals['R60'][k])
 # Exact symmetrical two-term difference of L*theta at equal nominal e. Kinematic, not causal.
 d['outer_mean_change_mm']=diff('outer_mean_mm')
 d['inner_mean_change_mm']=diff('inner_mean_mm')
 d['span_contribution_mm']=diff('L_mm')*avg('relative_slope_mrad')/1e3
 d['relative_secant_contribution_mm']=diff('relative_slope_mrad')*avg('L_mm')/1e3
 assert abs(sum(list(d.values())[1:])-d['outer_mean_change_mm'])<1e-10
 d['plate_outer_movement_mm']=diff('outer_F_U2_mm')
 d['minus_concrete_outer_movement_mm']=-diff('outer_C_U2_mm')
 d['geometry_and_contact_difference_mm']=diff('contact_minus_initial_outer_mm')
 assert abs(sum(list(d.values())[-3:])-d['outer_mean_change_mm'])<1e-10
 export('equal_arm',[{'pair':'B60 minus R60',**d}]);print('Kinematic decomposition',d)
