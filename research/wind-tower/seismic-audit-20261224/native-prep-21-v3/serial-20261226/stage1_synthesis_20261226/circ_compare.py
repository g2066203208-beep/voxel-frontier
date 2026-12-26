"""Compare steel-side discretization against fixed six-layer plate. Integrate first, evaluate VM second."""
from pathlib import Path as P
import json,sys,os,re,io
import pandas as pd,numpy as np
assert __debug__
root=P.cwd();m=P('../mesh_20261226').resolve()
os.chdir(m);sys.path.insert(0,str(m))
from compare_mesh import Data,vm,principal_extrema,weighted,D,nn,plate,ss,cc,pt,fsha
ref=Data(6)
os.chdir(root)
p=P('C48');info=json.loads(P('circ_input.json').read_text())
assert fsha('run.inp')==info['new_sha256'] and fsha(m/'run.inp')==info['baseline_sha256']
def get(f):return P(f).read_text(errors='replace')
def csv(k,rows):
 pd.DataFrame(rows).to_csv('circ_'+k+'.csv',index=False,lineterminator='\n',float_format='%.11g')
assert 'READ_OK 6' in get('reader.out') and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in get('run.sta') and 'Abaqus JOB run COMPLETED' in get('solve.log')
assert 'ANALYSIS DATACHECK COMPLETE' in get('run_dc.dat') and 'Abaqus JOB run_dc COMPLETED' in get('dc.log')
msg=get('run.msg');assert all(re.search(r'(?m)^\s*0\s+'+k,msg) for k in ['ERROR MESSAGES','WARNING MESSAGES DURING ANALYSIS'])
def warnings(f):return [re.sub(r'line \d+:','line N:',line.strip()) for line in get(f).splitlines() if line.strip().startswith('***WARNING:')]
warn=warnings('run.dat');assert len(warn)==12 and warn==warnings('run_dc.dat')==warnings(m/'run.dat')
with np.load(p/'initial.npz') as z:h={k:z[k] for k in z.files}
for k in ['plate_xyz','plate_conn','names']:assert np.array_equal(h[k],ref.h[k])
r=np.load(p/'critical.npz')
nt=541
fmap={name:np.load(p/(name+'_dS.npy'),mmap_mode='r') for name in [plate,pt,cc,ss,'CSEG_01','CSEG_17']}
ix=np.r_[np.arange(0,2700,5),2700];i,j=np.array([list(map(int,re.search(r'\.(\d+) Int Point (\d+)',s).groups())) for s in h['names']]).T-1
assert np.array_equal(fmap[plate][:,i,j,:].transpose(1,0,2),h['hist'][:,ix])
for k,t in fmap.items():
 assert len(t)==541 and np.max(abs(t[0]))<100
 for i in [237,240,242,374]:assert np.array_equal(t[i],r[k+'_'+str(i)+'_dS_Pa'])
modes=pd.DataFrame(dict(mode=np.arange(1,31),sectors24=ref.h['freq'],sectors48=h['freq']))
modes['pct']=(modes.sectors48/modes.sectors24-1)*100;csv('frequencies',modes)
st=[]
for k in ['PT_BALANCE','Gravity']:
 for n,z in [(24,ref.h),(48,h)]:
  st.append(dict(step=k,sectors=n,PT_MN=z[k+'_'+pt].sum()*.00112e-6,RFy_MN=z[k+'_RF'][1]/1e6,Uplate_m=np.linalg.norm(z[k+'_plate_U'],axis=1).max(),plate_PEEQ=z[k+'_PEEQ_'+plate].max(),plate_weighted_PEEQ=np.average(z[k+'_PEEQ_'+plate][:,:,0],weights=ref.w),steel_PEEQ=z[k+'_PEEQ_'+ss].max()))
csv('static',st)
def steelgeom(path):
 f=path.read_bytes().split(b'*Part, name=SSEG_01\n*Node\n')[1].split(b'*Nset')[0]
 a,b=f.split(b'*Element, type=C3D8I\n')
 nodes,elem=[np.loadtxt(io.BytesIO(buf),delimiter=',')[:,1:] for buf in [a,b]]
 return np.linalg.det(np.einsum('iak,eac->eikc',D,nodes[elem.astype(int)-1]))
w0=steelgeom(m/'run.inp');w1=steelgeom(P('run.inp'))
assert np.max(abs(w0.sum(1)-w1.reshape(2,96,8).sum((0,2))))<1.e-10
def stress(k,i):return (h['Gravity_'+k]+fmap[k][i])/1e6
old=pd.read_csv(m/'mesh_frames.csv').query('layers==6')
tab=[];metrics=[];matched=[];locations=[]
for i in range(120,541):
 a=stress(plate,i);v=vm(a);ti=min(134.995,i/4)
 ptS=stress(pt,i)[:,0,0];steel=stress(ss,i);c=principal_extrema(stress(cc,i))
 vals=[int(np.where(mask,v,-1).argmax()) for mask in ref.masks]
 tab.append(dict(frame=i,time_s=ti,U158_m=np.linalg.norm(r['ring'][i,[0,2]]),inner_MPa=v.flat[vals[0]],outer_MPa=v.flat[vals[1]],S01_MPa=vm(steel).max(),C31_tension_MPa=c[0].max(),C31_compression_MPa=c[1].min(),C17_compression_MPa=principal_extrema(stress('CSEG_17',i))[1].min(),C01_compression_MPa=principal_extrema(stress('CSEG_01',i))[1].min(),PT_high_MPa=ptS.max(),PT_low_MPa=ptS.min(),PT_MN=ptS.sum()*.00112))
 if i in [237,240,242,374]:
  oldS=ref.stress(ss,i);oldF=ref.stress(plate,i)
  for region,x,y,wa,wb in [('S01',oldS,steel,w0,w1)]+[(name,oldF[mask],a[mask],ref.w[mask],ref.w[mask]) for name,mask in zip(['inner','outer'],ref.masks)]:
   if region!='S01':
    x=x.reshape(-1,8,6);y=y.reshape(-1,8,6);wa=wa.reshape(-1,8);wb=wb.reshape(-1,8)
   # Reduce every set of eight integration points to its own volume before invariant.
   def reduced(t,w):
    return (t*w[:,:,None]).reshape(-1,len(x),8,6).sum((0,2))/wa.sum(1)[:,None]
   u0,u1=reduced(x,wa),reduced(y,wb)
   norm=lambda z:np.sqrt(np.sum(z*z*wa.sum(1)[:,None]*[1,1,1,2,2,2]))
   matched.append(dict(frame=i,time_s=ti,region=region,peak24=vm(x).max(),peak48=vm(y).max(),q99_24=weighted(vm(x),wa,.99),q99_48=weighted(vm(y),wb,.99),meanVM24=np.average(vm(x),weights=wa),meanVM48=np.average(vm(y),weights=wb),cell_VM24=vm(u0).max(),cell_VM48=vm(u1).max(),tensor_L2_pct=100*norm(u1-u0)/norm(u0)))
csv('frames',tab);csv('zones',matched);df=pd.DataFrame(tab)
oldpk=pd.read_csv(m/'mesh_peaks.csv').query('layers==6').set_index('metric')
ground=np.column_stack([np.loadtxt(io.StringIO(q.split('\n',1)[1]),delimiter=',')[:,1] for q in P('../package/inputs/NEW21_I7D_D05.inc').read_text().split('*Amplitude')[1:]])
for k,oldrow in oldpk.iterrows():
 if k in ['U160_m','A160_abs_mps2']:
  rna=h['response'][6000:]
  data=np.linalg.norm(rna[:,:2] if k=='U160_m' else rna[:,2:]+ground,axis=1)
  time=30+data.argmax()/200;val=data.max()
 else:
  idx=df[k].idxmin() if 'compression' in k or 'low' in k else df[k].idxmax()
  time=df.time_s[idx];val=df[k][idx]
 metrics.append(dict(metric=k,sectors24=oldrow.value,sectors48=val,change_pct=100*(val/oldrow.value-1),time24=oldrow.t_s,time48=time))
 if k in ['inner_MPa','outer_MPa']:
  mask=ref.masks[int(k=='outer_MPa')]
  for n,step in [(24,oldrow.t_s),(48,time)]:
   t=int(step*4);a=ref.stress(plate,t);b=stress(plate,t)
   u=vm(a if n==24 else b)
   loc=int(np.where(mask,u,-1).argmax())
   locations.append(dict(metric=k,selected_by=n,t_s=step,same_ip_24=vm(a).flat[loc],same_ip_48=vm(b).flat[loc],**ref.point(u,loc)))
csv('peaks',metrics);csv('locations',locations)
ev=dict(version='Abaqus 2025',native='THE ANALYSIS HAS COMPLETED SUCCESSFULLY',dc='ANALYSIS DATACHECK COMPLETE',job='A100 NTM 11.4 + I7D D05, 6 layers and 48 steel circumferential sectors',input_warnings=len(warn),analysis_warnings=0,errors=0,console_free_lists='NOT ENOUGH MEMORY FOR SOLVER' in get('solve.log'),wallclock_s=int(re.search(r'(?m)^\s*WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)',msg).group(1)),field_frames=541,event_frames=421,history_match_fields=541*48*6,hashes={k:fsha(k) for k in ['run.inp','run.odb','run.msg','run.sta','run.dat','dc.log','run_dc.dat','run_dc.msg','solve.log','C48/initial.npz','C48/critical.npz','circ_frames.csv']})
P('circ_evidence.json').write_text(json.dumps(ev,indent=2)+'\n')
print(pd.DataFrame(metrics).round(5).to_string(index=False))
