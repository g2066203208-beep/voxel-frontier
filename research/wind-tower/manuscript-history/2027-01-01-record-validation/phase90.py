"""At an actual local stress peak keep the same integration point;
compare it to any competing peak time in the SAME history.
Two signed contributions for wind and earthquake keep the initial field fixed.
The scan of all points at the competing instant supplies the spatial correction.
"""
from batch90 import *
from effect90 import dot
from sections90 import stress_positions
def run(c):
 D,G,Z,T=fields(c)
 r=readcsv(c+'_all_cases.csv')
 source={z['key']:z for z in r if z['category']=='WE'}
 stress={ (z['key'],z['trigger']):z for w in winds for z in readcsv(c+'_'+w+'_triggers.csv') if z['key']in source}
 xyz=stress_positions(c,G)[0]
 operators=np.load(c+'_operators.npz')
 K=operators['M'][:,146,1:]
 pool=Inputs([c],False)
 out=[];cert=[];detail=[]
 for key,b in source.items():
  meta=definition(key);a=meta['start_s']*200
  t={k:int(stress[key,k]['tick'])for k in ['S','Ct','Fi','Fo','MF','topU']}
  data,ground=pool.get(meta)
  Y=data[c][0]
  m0=K.T@Y[:,list(t.values())]
  for method,j,vec in zip(t,t.values(),m0.T):
   R=stress[key,method]
   cert.append(dict(model=c,key=key,method=method,tick=j,t_s=R['time_s'],Mx=vec[0],Mz=vec[1],M=np.linalg.norm(vec),
    **{reg:float(R[reg+'_MPa'])for reg in ['S','Fi','Fo','Ct']}))
  for reg,kind in [('S','S01'),('Fi','F'),('Fo','F')]:
   p=int(b[reg+'_ip0'])
   sl=sliceidx(Z,kind);base=G['Gravity'][sl][p].astype(float)*1.e-6
   x,y,z=xyz[kind][p];ang=np.degrees(np.arctan2(z,x))%360
   H=T[:,sl][:,p,:].astype(float)*1.e-6
   R=Y[:,t[reg]]
   P0=R@H+base;q0=vm(P0)
   assert abs(q0-float(b[reg]))<.00001,(key,reg,p,q0,b[reg])
   cap=dict(model=c,key=key,wind=meta['wind'],record=meta['record'],deg=meta['deg'],onset=meta['shift_s'],peak_region=reg,
    peak_time=float(b[reg+'_s']),peak_MPa=q0,element=p//8+1,ip=p%8+1,angle=ang,height=y,radius=np.hypot(x,z))
   for alt,u in t.items():
    if alt==reg:continue
    P1=Y[:,u]@H+base;q1=vm(P1)
    rival=float(stress[key,alt][reg+'_MPa'])
    assert rival>=q1-1e-5 and q0>=rival-1e-5
    loss=q0-rival
    t0,t1=t[reg],u
    dif=R-Y[:,u]
    V=pool.wd[c][0]
    wind=V[:,a+t0].astype(float)-V[:,a+t1].astype(float)
    eq=dif-wind
    hh=P0+P1
    f=lambda v:dot(hh,v@H)/(q0+q1)
    w=f(wind);e=f(eq);fix=f(dif)
    assert abs(w+e-(q0-q1))<1e-7
    assert abs(w+e-(rival-q1)-loss)<1e-7
    inner=[]
    for v in (wind,eq):
     inner.append([dot(hh,v[k]@H[k])/(q0+q1)for k in (slice(0,2),slice(2,30),slice(30,90))])
    assert abs(np.sum(inner)-fix)<1e-8
    row=dict(**cap,other=alt,other_t=meta['start_s']+.005*u,other_point=q1,other_region=rival,
      fixed_loss=fix,wind_part=w,earthquake_part=e,spatial_recovery=rival-q1,actual_loss=loss,
      loss_pct=loss/q0*100,wind_low=inner[0][0],wind_mid=inner[0][1],wind_high=inner[0][2],
      eq_low=inner[1][0],eq_mid=inner[1][1],eq_high=inner[1][2])
    out.append(row)
    if key in ('W25_30_8R02','W25_300_8R02','W25_30_7D07','W25_300_7D07','W50_30_7D07','W50_300_7D07')and alt in ('S','Fi','MF'):
     for i in [t0,t1]:
      q=V[:,a+i].astype(float)
      for col,arr in [('G',base),('W',q@H),('E',(Y[:,i]-q)@H)]:
       detail.append(dict(**cap,other=alt,read_at=meta['start_s']+i*.005,field=col,
          **dict(zip(['xx','yy','zz','xy','xz','yz'],arr))))
 assert len(source)==378 and len(out)==378*3*5
 csvout(c+'_phase_loss.csv',out);csvout(c+'_phase_clocks.csv',cert);csvout(c+'_phase_fields.csv',detail)
 print(c,len(out),len(cert),len(detail))
if __name__=='__main__':
 for c in sys.argv[1:]:run(c)