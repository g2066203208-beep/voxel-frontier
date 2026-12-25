import numpy as np,zipfile,io,json,struct,sys,pathlib
norm=lambda a:np.linalg.norm(a[:,[0,2]],axis=1)
def read(z):
 r=json.loads(z.read('report.json')); yaw=float(r['field_input']['yaw_deg'])
 q=np.load(io.BytesIO(z.read('loads.npz')),allow_pickle=False); t=q['time_s']; a=q['values']; names=list(q['names']); ramp=np.minimum(1,t/10); ramp=ramp*ramp*(3-2*ramp)
 # Native binary is used for un-ramped rotor loads.
 raw=z.read('native/case/DTU_10MW_RWT.outb'); kind=struct.unpack_from('<h',raw)[0]
 if kind==4:kind,w,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw);start=28
 else:n,nt,t0,dt=struct.unpack_from('<iidd',raw,2);w=10;start=26
 sc,sh=np.frombuffer(raw,dtype='<f4',count=2*n,offset=start).reshape(2,n).astype(float)
 off=start+8*n;length=struct.unpack_from('<i',raw,off)[0];off+=4+length
 h=np.frombuffer(raw,dtype='S%d'%w,count=2*(n+1),offset=off).reshape(2,n+1)
 ch=[x.decode().strip() for x in h[0]]
 packed=np.frombuffer(raw,dtype='<i2',offset=off+2*(n+1)*w).reshape(nt,n)
 ci=np.array([ch.index('RtAero'+k+j+'i')-1 for k in 'FM' for j in 'xyz'])
 v=(packed[:,ci].astype(float)-sh[ci])/sc[ci];rf=v[:-1,[1,2,0]];rm=v[:-1,[4,5,3]]
 p=np.array(r['transfer']['hub_FE_m']); lever=np.cross(p-np.array([0,112,0]),rf)
 # Upper 5 segments: derive force & moment from equivalent end loads; equal to original integration.
 heights=[112,112.1,123.5,135,146.5,158];tower=np.zeros_like(rf);tf=np.zeros_like(rf)
 for j in range(5):
  for k,side in enumerate(('L','U')):
   f=np.zeros_like(rf)
   f[:,2]=a[names.index(f'R46_{32+j:02d}_{side}_D1')]
   f[:,0]=-a[names.index(f'R46_{32+j:02d}_{side}_D3')]
   f[1:]/=ramp[1:,None];tf+=f
   tower+=np.cross([0,heights[j+k]-112,0],f)
 mt=rm+lever+tower; totalf=rf+tf
 idx=int(np.argmax(norm(mt)[1:])+1)
 target=r['transfer']['joint_external_moment_horizontal_peak_Nm'];error=abs(norm(mt)[idx]-target)/target
 assert error<1e-5,(error,target, norm(mt)[idx])
 return {'yaw':yaw,'rf':rf,'rm':rm,'lever':lever,'tower':tower,'mt':mt,'totalf':totalf,'idx':idx,'reported_peak':target,'hash':r['transfer']['bts_sha256']}
def point(d,i):
 m=d['mt'][i];u=m/np.linalg.norm(m[[0,2]]);u[1]=0
 out={'time':100+i*.05,'total':float(np.linalg.norm(m[[0,2]])/1e6),'force':float(np.linalg.norm(d['totalf'][i,[0,2]])/1e3)}
 for k in ('rm','lever','tower'):
  x=d[k][i];out[k+'_xy']=list(x[[0,2]]/1e6);out[k+'_proj']=float(x@u/1e6)
 out['total_xy']=list(m[[0,2]]/1e6)
 return out
def plus01(p):
 with zipfile.ZipFile(p) as z:
  r=json.loads(z.read('EWM_50_report.json')); a=np.loadtxt(io.BytesIO(z.read('EWM_50_112m_external.csv')),delimiter=',',skiprows=1)
  with zipfile.ZipFile(io.BytesIO(z.read('EWM_50_native_and_tower_evidence.zip'))) as zz:
   raw=zz.read('native/DTU_10MW_RWT.outb')
  kind=struct.unpack_from('<h',raw)[0]
  if kind==4:kind,w,n,nt,t0,dt=struct.unpack_from('<hhiidd',raw);start=28
  else:n,nt,t0,dt=struct.unpack_from('<iidd',raw,2);w=10;start=26
  sc,sh=np.frombuffer(raw,dtype='<f4',count=2*n,offset=start).reshape(2,n).astype(float)
  off=start+8*n;length=struct.unpack_from('<i',raw,off)[0];off+=4+length
  h=np.frombuffer(raw,dtype='S%d'%w,count=2*(n+1),offset=off).reshape(2,n+1)
  ch=[x.decode().strip() for x in h[0]]
  packed=np.frombuffer(raw,dtype='<i2',offset=off+2*(n+1)*w).reshape(nt,n)
  ci=np.array([ch.index('RtAero'+k+j+'i')-1 for k in 'FM' for j in 'xyz'])
  v=(packed[:,ci].astype(float)-sh[ci])/sc[ci];rf=v[:-1,[1,2,0]];rm=v[:-1,[4,5,3]]
  lever=np.cross(np.array(r['hub_FE_m'])-np.array([0,112,0]),rf)
  tower=np.c_[a[:,9],np.zeros(len(a)),-a[:,10]];mt=rm+lever+tower
  assert np.max(abs(mt-a[:,14:17]))<1e-5
  idx=int(np.argmax(norm(mt)));target=r['joint_external_moment_horizontal_peak_Nm'];assert abs(norm(mt)[idx]-target)/target<1e-5
  return {'yaw':8.,'rf':rf,'rm':rm,'lever':lever,'tower':tower,'mt':mt,'totalf':a[:,11:14],'idx':idx,'reported_peak':target,'hash':r['wind_field']['bts_sha256_before_openfast']}
def emit(seed,d):
 d=sorted(d,key=lambda a:a['yaw']);assert d[0]['hash']==d[1]['hash']
 print(seed,json.dumps({str(d[i]['yaw']):{'at_own_peak':point(d[i],d[i]['idx']),'at_other_peak':point(d[i],d[1-i]['idx']),'rm_peak':float(norm(d[i]['rm']).max()/1e6),'lever_peak':float(norm(d[i]['lever']).max()/1e6),'tower_peak':float(norm(d[i]['tower']).max()/1e6)} for i in range(2)},ensure_ascii=False))
if __name__=='__main__':
 for p in sys.argv[1:]:
  with zipfile.ZipFile(p) as zz:
   d=[read(zipfile.ZipFile(io.BytesIO(zz.read(n)))) for n in zz.namelist() if n.endswith('.zip')]
  if 'S01-minus' in p:d.append(plus01(str(pathlib.Path(p).with_name('S01-plus.zip'))))
  emit(pathlib.Path(p).stem.split('-')[0],d)
