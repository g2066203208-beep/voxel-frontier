"""Recover two pointwise stresses on a common, unmodified flange.
Only stored modes and a calibrated linear convolution. This is not a saved dynamic field.
"""
from response import *
import math
def recover():
 d0={}
 for c in ['A90','B90']:
  d,g,ns,S=fields(c);assert js(c+'_quality.json')['ok']
  sm=S[:,sliceidx(ns,'F')].reshape(90,-1)
  base=g['Gravity'][sliceidx(ns,'F')].astype(float)*1e-6
  f=g['F_x'][g['F_e']].mean(1)
  if c=='A90':old=g['F_x'];conn=g['F_e']
  else:assert np.array_equal(g['F_x'],old) and np.array_equal(g['F_e'],conn)
  ids=np.flatnonzero(np.repeat(np.hypot(f[:,0],f[:,2])>=2.35,8));assert len(ids)==20736
  out=[]
  for rc,stamp,upper in [('D07',62.995,340.),('R03',54.550,200.)]:
   rec=record('8'+rc)
   key='E_8'+rc
   t=round(stamp*200)
   q=conv(d,rec)[:,t]
   stress=base+(q@sm.astype(float)).reshape(-1,6)*1e-6
   h=vm(stress);top=ids[h[ids].argmax()]
   vals=readcsv('B90_E_rival_points.csv')
   val='ref_total' if c=='A90'else 'mod_total'
   checks=[]
   for z in vals:
    if z['key']!=key or z['point']=='variant_at_own_time':continue
    i=(int(z['element'])-1)*8+int(z['ip'])-1
    assert abs(stamp-float(z['evaluated_s']))<1e-7 and abs(float(z[val])-h[i])<2.e-6
    checks.append(dict(element=int(z['element']),ip=int(z['ip']),azimuth=float(z['azimuth_deg']),value_MPa=float(h[i])))
   assert any((k['element']-1)*8+k['ip']-1==top for k in checks)
   e=int(top//8+1);ip=int(top%8+1)
   row=dict(code=c,step=key,source='90 modal stress fields and two 0.005 s impulse histories. S added to gravity before Mises.',quantity='Fo',
    tick=t,time_s=stamp,instance='FLANGE_SOLID-1',element=e,ip=ip,value_MPa=float(h[top]),min_MPa=0.,max_MPa=upper,
    coordinates=q.tolist(),ip_checks=checks,odb_sha256=js(d/'receipt.json')['odb_sha256'],plot=c+'_8'+rc+'_outer')
   out.append(row)
   if c=='A90':d0[rc]=h.copy()
   else:
    delta=h-d0[rc];outpath=P('delta_8'+rc+'.npy')
    np.save(outpath,delta,allow_pickle=False)
    diff=delta[ids];lim=math.ceil(10*max(abs(diff)))/10.
    print(rc,lim,diff.min(),diff.max(),flush=True)
    row['increment_field']=outpath.name;row['increment_limit']=lim
  dump('maps_'+c+'_pairs.json',out)
if __name__=='__main__':recover()
