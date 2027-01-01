"""Read native ODB-derived fields. No interpolation or external solvers.
One saved unaltered time in every group, plus discrete peak from native GU.
"""
from search90 import *
from sections90 import stress_positions
def prepare(code,key,extra=False):
 assert key in ('ER02','W25D07')
 d,g,ns,S=fields(code);hdr=js(d/'receipt.json')
 if code!='A90':assert js(code+'_quality.json')['ok']
 ori=history(d,key,'GU')
 start=6000 if key=='W25D07'else 0
 wf=code if code!='AW90'else 'A90'
 model=Target(wf)
 q=ori[:,start:].astype(float)
 if code=='AW90':q=np.load('AW_to_A.npy')@q
 raw,stats=model.examine(q)
 pos,_=stress_positions(code,g)
 ff=np.load(d/(key+'_field.npy'),mmap_mode='r')
 at=np.load(d/(key+'_qa.npz'))['fieldticks']
 # Test independently saved fields at the closest saved time to the original R02 flange peak.
 tick=12809 if key=='ER02'else int(raw['Fo'][-1,1])+start
 ind=int(np.abs(at-tick).argmin())
 if key=='ER02':assert int(at[ind])==13500
 out=[]
 for lab,k,a,b in [('S','S01',0.,180.),('Ct','C31',-8.,28.),('Fo','F',0.,180.),('Fi','F',0.,420.)]:
  ids=model.sets[lab][1];sl=sliceidx(ns,k);nip=ns[k]['nip']
  g0=g['Gravity'][sl].astype(float)
  for phase in ('saved','peak'):
   loc=ind if phase=='saved'else -1
   t=int(at[ind]if loc>=0 else raw[lab][2,1]+start)
   if loc>=0:dynamic=ff[loc,sl].astype(float)
   else:dynamic=(ori[:,t].astype(float)@S[:,sl,:].astype(float).reshape(90,-1)).reshape(-1,6)
   v=measure((g0[ids]+dynamic[ids])*1.e-6,int(k=='C31'))
   i=int(ids[v.argmax()]);value=float(v.max())
   if loc<0:
    assert abs(value-raw[lab][2,0])<1e-4
    if code!='AW90':assert i==int(raw[lab][2,2])
   lim=b if value<1.05*b else 60.*float(np.ceil(value/60))
   out.append(dict(code=code,step=key,field=phase,frame=loc,quantity=lab,instance=ns[k]['instance'],tick=t,time_s=t*.005,part=k,ip0=i,element=i//nip+1,ip=i%nip+1,value_MPa=value,position_m=pos[k][i].tolist(),min_MPa=a,max_MPa=lim,odb_sha256=hdr['odb_sha256'],plot=code+'_'+key+'_'+phase+'_'+lab))
 dump('maps_'+code+'_'+key+'.json',out)
 print('native data',code,key,len(out),[(r['quantity'],round(r['value_MPa'],3),r['time_s'])for r in out],flush=True)
if __name__=='__main__':prepare(*sys.argv[1:])
