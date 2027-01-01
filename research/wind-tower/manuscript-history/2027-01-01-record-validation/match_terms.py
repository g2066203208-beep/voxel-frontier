"""Read-only decomposition of two post-hoc stress contrasts at the same physical point."""
from batch90 import *
from effect90 import dot
from sections90 import stress_positions
def compare():
 key='W50_30_8F03';meta=definition(key);modes={};details=[]
 cases=['A90','S90'];t0=meta['start_s']
 source=[r for r in readcsv('paired_window_check.csv')if r['minimax']=='1'or r['fo_max']=='1']
 assert len(source)==2
 for c in cases:
  pool=Inputs([c],False);data,_=pool.get(meta)
  D,G,Z,T=fields(c);xyz=stress_positions(c,G)[0]
  sl=sliceidx(Z,'F')
  for r in source:
   ix=int(r[c+'_Fo_ip0']);i=int(r['tick']);z=G['Gravity'][sl][ix].astype(float)*1.e-6
   assert ix==107190
   x,y,w=xyz['F'][ix]
   H=T[:,sl][:,ix,:].astype(float)*1.e-6
   wind=pool.wd[c][0][:,i+200*t0].astype(float)
   eq=data[c][0][:,i]-wind
   vals={'gravity':z,'wind':wind@H,'seismic':eq@H}
   total=sum(vals.values())
   assert abs(vm(total)-float(r[c+'_Fo']))<1.e-6
   modes[c,i]=(vals,total)
   for k,b in vals.items():
    details.append(dict(model=c,t_s=r['t_s'],element=ix//8+1,ip=1+ix%8,x=x,y=y,z=w,field=k,**dict(zip(['xx','yy','zz','xy','xz','yz'],b))))
 rsum=[]
 for r in source:
  i=int(r['tick']);x,a=modes['A90',i];y,b=modes['S90',i]
  parts={l:dot(a+b,y[l]-x[l])/(vm(a)+vm(b))for l in x}
  assert abs(vm(b)-vm(a)-sum(parts.values()))<1.e-9
  rsum.append(dict(time=r['t_s'],base=vm(a),after=vm(b),diff=vm(b)-vm(a),**parts))
 csvout('matched_fields.csv',details);csvout('matched_parts.csv',rsum)
 print(rsum)
if __name__=='__main__':compare()
