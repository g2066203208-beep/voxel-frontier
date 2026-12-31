"""Cross-check V32 vs prior extraction archives and a fresh read-only baseline ODB extract.
Python 3.12+; pass the evidence directory from the Dec 29 archive and the V32 folder.
Local copies of the original numerical files are required. No FE solve or ODB edits.
"""
from pathlib import Path as P
import sys,io,csv,zipfile,hashlib,json
from functools import lru_cache
import numpy as np
from scipy.spatial import cKDTree
store=P(sys.argv[1]);V=P(sys.argv[2] if len(sys.argv)>2 else 'source_v32')
z=np.load(V/'inputs/sections9216.npz');refsite=np.load(V/'inputs/site_support.npz')
h=np.deg2rad(z['angle']);coord=np.c_[z['r']*np.cos(h),z['r']*np.sin(h)]
tree=cKDTree(coord)
out=[];sources=[];verify=[];env=[];records=[];actual=[]
def tocsv(n,names,a):
 with open(n+'.csv','w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(names.split());w.writerows(a)
def load(a,k):
 with np.load(io.BytesIO(a.read(k)),allow_pickle=False) as data:return {k:data[k] for k in data.files}
def checked(name,part):
 path=store/(name+'_'+part+'.zip')
 ref=json.loads((store/(name+'_archive.json')).read_text('utf-8-sig'))
 target=next(x for x in ref if x['name']==path.name)
 with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 assert path.stat().st_size==int(target['size']) and digest==target['sha256']
 sources.append([name,part,path.stat().st_size,digest])
 return zipfile.ZipFile(path)
def group(xyz,conn):
 # 4 x-z points in a layer, two Gauss locations in the height direction.
 # Use actual global element topology. Compare every projected point to
 # the 9216 archived locations and then order the six layers by height.
 x=xyz[conn-1].astype(float)
 gp=np.array([[-1,-1],[1,-1],[-1,1],[1,1]])/np.sqrt(3)
 corners=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
 shape=np.prod(1+gp[:,None,:]*corners[None,:,:],axis=2)/4
 xy=np.einsum('ij,kjl->kil',shape,x[:,:4,[0,2]])
 assert np.max(abs(x[:,4:,[0,2]]-x[:,:4,[0,2]]))<1e-6
 assert np.min(x[:,4:,1]-x[:,:4,1])>0
 distance,idx=tree.query(xy)
 assert np.max(distance)<2.e-6 and (np.bincount(idx.ravel())==6).all()
 rows=np.stack((idx,idx),axis=1).ravel()
 g=np.tile(np.repeat([-1,1],4),len(x))
 y=np.repeat(x[:,:,1].mean(axis=1),8)
 order=np.lexsort((g,y,rows)).reshape(9216,12)
 assert (rows[order]==np.arange(9216)[:,None]).all()
 # Independent area from 2-D Jacobians of the original projected elements.
 dx=corners[None,:,0]*(1+gp[:,1,None]*corners[None,:,1])/4
 dz=corners[None,:,1]*(1+gp[:,0,None]*corners[None,:,0])/4
 ax,az=[np.einsum('ij,kjl->kil',der,x[:,:4,[0,2]]) for der in (dx,dz)]
 area=np.abs(ax[:,:,0]*az[:,:,1]-ax[:,:,1]*az[:,:,0])
 weights=np.bincount(idx.ravel(),weights=area.ravel())/6
 assert np.max(abs(weights/z['area']-1))<1.e-6
 return order,float(distance.max()),weights
def examine(name,xyz,conn,states,envelope,tf):
 global prior,priorT,priorD
 order,dist,area=group(xyz,conn)
 c=np.cos(h)[:,None];s=np.sin(h)[:,None]
 depth=((np.arange(12)//2)+0.5+np.tile([-1.,1.],6)/np.sqrt(12))/6.-0.5
 vm_by_stage=[];bend_by_stage=[]
 for stage,(label,x) in enumerate(states):
  v=x[order]
  hoop=v[:,:,0]*s*s+v[:,:,2]*c*c-2*v[:,:,4]*s*c
  membrane=hoop.mean(1);bend=6.*np.mean(depth*hoop,axis=1)
  vm=np.sqrt(.5*((v[:,:,0]-v[:,:,1])**2+(v[:,:,2]-v[:,:,0])**2+(v[:,:,1]-v[:,:,2])**2)+3*(v[:,:,3:]**2).sum(2)).max(1)
  vref=z[name][stage]
  errors=[np.max(abs(membrane-vref[:,0])),np.max(abs(bend-vref[:,2])),np.max(abs(vm-vref[:,3]))]
  assert max(errors)<.001,(name,stage,errors)
  out.append([name,label,dist,len(membrane),*errors])
  vm_by_stage.append(vm);bend_by_stage.append(bend)
 order_vm=envelope[order];index=order_vm.argmax(1);line_max=order_vm.max(1)
 peak_frame=tf[order][np.arange(len(index)),index]
 if name=='A100':
  print('independent projected area',area.sum(),'max_rel_diff',max(abs(area/z['area']-1)))
  prior=line_max;priorT=np.array(vm_by_stage);priorD=np.abs(bend_by_stage);return
 for zone,flag in [('uniform',0),('ramp',1),('rest_inner',2),('outer',3),('whole',None)]:
  ix=np.arange(9216) if flag is None else np.flatnonzero(z['zone']==flag)
  ar=area[ix];w=ar/ar.sum()
  def pct(m):return w[m].sum()*100
  diff=line_max[ix]-prior[ix]
  pos=diff>0
  env.append([name,zone,len(ix),ar.sum(),prior[ix].max(),line_max[ix].max(),w@diff,pct(pos),pct(diff>0.1),pct(diff>1),pct(diff< -1),diff.min(),diff.max(),pct(peak_frame[ix]<120),int(ix[line_max[ix].argmax()]),pct(diff>.001),pct(diff>.25),pct(diff>.5),pct(diff<-.1)])
  for j,(label,x) in enumerate(states):
   delta=vm_by_stage[j][ix]-priorT[j,ix];bdelta=np.abs(bend_by_stage[j][ix])-priorD[j,ix]
   records.append([name,zone,label,pct(bdelta>0),pct(delta>0),pct((delta>0)&(bdelta>0)),pct((delta<=0)&(bdelta>0)),pct((delta>0)&(bdelta<=0)),pct((delta>0)!=pos),pct(abs(delta)<.001)])
def history(name,rows,lower):
 t=np.array([float(r['t_s']) for r in rows]);s=(t>=lower);inside=name in ('W01','W06')
 if inside:s[-1]=False
 assert int(s.sum())==(3000 if inside else 421)
 for metric in ['S01','C31','compression','inner','outer','strand','PT_sum']:
  k=metric+('_MN' if metric=='PT_sum' else '_total_MPa')
  y=np.array([float(r[k]) for r in rows])
  if metric=='compression':y=-y
  q=np.flatnonzero(s)[y[s].argmax()]
  actual.append([name,metric,int(s.sum()),y[q],t[q],q])
  if inside and metric!='PT_sum':
   ch={'inner':1,'outer':2,'S01':5,'C31':6,'compression':7,'strand':8}[metric]
   key='W50S01P_R05_180_50' if name=='W01' else 'W50S06P_R05_180_30'
   src=refsite[key]
   dt=np.max(abs(t[s]-src[:,0]));dv=np.max(abs(y[s]-src[:,ch]))
   assert dt<2e-5 and dv<.001,(name,metric,dt,dv)
   verify.append([name,metric,dt,dv])
def run():
 info=json.loads(P('baseline_verified.json').read_text('utf-8-sig'))
 assert info['unchanged'] and info['read_only'] and info['frames']==541
 sources.append(['A100','original_odb',info['odb_bytes'],info['sha256']])
 base=np.load('baseline_fields.npz');state=[('PT',base['preload']),('G',base['gravity'])]+[(str(j),base['frame_'+str(j)]) for j in [237,242,374]]
 examine('A100',base['xyz'],base['connectivity'],state,base['envelope'],base['envelope_frame'])
 rows=list(csv.DictReader(open('baseline_peaks.csv')))
 history('A100',rows,30.)
 line=np.genfromtxt(V/'inputs/line5018.csv',names=True,delimiter=',')
 for name in ('F103844','STEEL40','CONC10','C31C70','GRADE400','W01','W06'):
  with checked(name,'peaks') as a:
   rows2=list(csv.DictReader(io.StringIO(a.read('per_frame.csv').decode('utf-8-sig'))))
   history(name,rows2,50. if name=='W01' else 30.)
   if name.startswith('W'):continue
   data=load(a,'flange_envelopes.npz')
   assert len(data['t'])==len(rows2)==541 and np.array_equal(data['inner_mask'],base['mask'])
   sig=[load(a,'flange_signed_frame_%05d.npz'%j) for j in (237,242,374)]
  with checked(name,'structure') as a:
   geom=load(a,'geometry.npz')
   with np.load(io.BytesIO(a.read('preload.npz'))) as rr:
    ps=rr['PT_BALANCE_S_b035'].astype(float)*1.e-6;gr=rr['Gravity_S_b035'].astype(float)*1.e-6
    assert np.array_equal(rr['Gravity_S_b035_el'],geom['S_FLANGE_SOLID-1_el'])
    assert np.array_equal(rr['Gravity_S_b035_ip'],geom['S_FLANGE_SOLID-1_ip'])
   states=[('PT',ps),('G',gr)]+[(str(int(q['frame'])),gr+q['deltaS_Pa'].astype(float)*1.e-6)for q in sig]
   examine(name,geom['FLANGE_SOLID-1_xyz'],geom['FLANGE_SOLID-1_conn'],states,data['ip_max_vm'],data['ip_frame_vm'])
  assert np.max(abs(np.array([float(x['t_s'])for x in rows])-data['t']))<2e-5
  if name=='F103844':
   for prefix,csvrows in [('A',rows),('B',rows2)]:
    for zone in ('inner','outer'):
     err=np.max(abs(np.array([float(x[zone+'_total_MPa'])for x in csvrows])-line[prefix+'_full_'+zone]))
     assert err<.001,(prefix,zone,err)
     verify.append([prefix,zone,0,err])
 tocsv('archive_inputs','model file_kind bytes sha256',sources)
 tocsv('native_sections','model stage coordinate_gap_m lines membrane_diff_MPa bending_diff_MPa VM_diff_MPa',out)
 tocsv('native_series','model metric time_error_s max_abs_diff_MPa',verify)
 tocsv('native_peak','model metric n peak time frame',actual)
 tocsv('native_envelope','model zone n area_m2 orig_peak mod_peak weighted_change up_pct up_gt01_pct up_gt1_pct down_gt1_pct min_change max_change before_quake_peak_area_pct peak_line up_gt0001_pct up_gt025_pct up_gt05_pct down_gt01_pct',env)
 tocsv('overlap_fields','model zone stage bend_grew_pct vm_grew_pct both_grew_pct bend_only_pct vm_only_pct vm_sign_diff_from_envelope_pct under_001_pct',records)
 print('verified inputs',len(sources),'fields',len(out),'series',len(verify),'envelopes',len(env))
if __name__=='__main__':run()
