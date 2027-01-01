"""Tests on the same refined discretisation. Parent element footprints are not
material points at the same locations. Never compare an old mesh peak with a
current mesh peak to estimate spatial truncation."""
from batch90 import *
def decode(s,k):
 part=s.split(b'*Part, name='+k.encode()+b'\n*Node\n')[1]
 left,right=part.split(b'*Element,',1)
 nodes=np.loadtxt(io.BytesIO(left),delimiter=',')
 el=np.loadtxt(io.BytesIO(right.split(b'\n*')[0].split(b'\n',1)[1]),delimiter=',',dtype=int)
 assert np.array_equal(nodes[:,0],np.arange(1,len(nodes)+1)) and np.array_equal(el[:,0],np.arange(1,len(el)+1))
 return nodes[el[:,1:]-1,1:]
def groups(model):
 # Compare undeformed reference volumes after subdivision. For design variants
 # use the verified 1:1 mesh indices, NOT an assumption about physical coordinates.
 _,g,n,_=fields('A90')
 src=pack.parent/'pulse90_20261227/run.inp'
 assert filehash(src)==js('A90_input.json')['reference_pulse']
 with src.open('rb')as f:s=f.read(14<<20)
 s=s.split(b'*End Assembly')[0]
 rows=[];mapped={}
 for k,full,ip,dim,y0,index in [('C31','CSEG_31',1,0,109.2,0),('S01','SSEG_01',8,2,112.,1),('F','FLANGE_SOLID',8,2,112.,2)]:
  h=decode(s,full);h[:,:,1]+=y0
  x=g[k+'_x'][g[k+'_e']]
  assert np.array_equal(g[k+'_e'],model.geom[k+'_e'])
  needle=b'*Elset, elset=MON_'+str(index).encode()+b', instance='+full.encode()+b'-1\n'
  old=np.asarray(list(map(int,s.split(needle)[1].split(b'\n')[0].split(b','))))-1
  assert len(old)==[7,6,8][index] and len(set(old))==len(old)
  if k=='C31':
   children=np.arange(len(h))[:,None];expected=h[:,None,:,:]
  else:
   # Local nodes 1..4 and 5..8 are corresponding faces on opposite
   # sides of the original chord (steel) or thickness (flange).
   L=h[:,:4,:];H=h[:,4:,:];mid=.5*(L+H)
   expect1=np.concatenate([L,mid],axis=1);expect2=np.concatenate([mid,H],axis=1)
   expected=np.stack([expect1,expect2],axis=1)
   a=np.arange(len(h))
   children=np.c_[a,a+len(h)]
  assert np.array_equal(np.sort(children.reshape(-1)),np.arange(len(x)))
  delta=np.max(abs(x[children]-expected),axis=(2,3))
  assert delta.max()<1.e-5,(k,delta.max(),x[children[0]],expected[0])
  for ii in old:
   for sub,error in zip(children[ii],delta[ii]):
    rows.append(dict(part=k,parent=int(ii+1),refined=int(sub+1),error_m=error,ips=ip))
  mapped[k]=np.sort((children[old].ravel()[:,None]*ip+np.arange(ip)[None,:]).ravel())
 assert sum(map(len,mapped.values()))==231
 if model.code=='A90':csvout('old_monitors_to_refined.csv',rows)
 pools={}
 def put(label,base,ids):
  sp,parent=model.sets[base]
  ij=np.intersect1d(parent,ids)
  assert len(ij)>0 and len(ij)<=len(parent)
  pools[label]=(base,sp,ij)
 put('oldC','Ct',mapped['C31']);put('oldS','S',mapped['S01'])
 for key in ('Fi','Fo'):put('old'+key,key,mapped['F'])
 put('bandC','Ct',model.sets['C22'][1])
 c=model.pos['S01'];theta=np.degrees(np.arctan2(c[:,2],c[:,0]))%360
 layer=np.round(c[:,1],3)
 first=np.flatnonzero(layer==layer.min());second=np.flatnonzero((layer>116)&(layer<117))
 assert len(first)==len(second)==48
 def sub(ii):return (ii[:,None]*8+np.arange(8)[None,:]).ravel()
 def order(ii):return ii[np.argsort(theta[ii])]
 ids=order(second)
 put('bandS','S',(8*ids[:,None]+np.array([2,6])).ravel())
 put('gridS','S',sub(ids[::4]))
 put('firstS','S',sub(first))
 put('secondS','S',sub(second))
 # same azimuth as VAL_S, different vertical rows, and actual mapped
 # legacy sectors shifted from second row onto first row.
 col=np.sort(np.floor(theta/7.5).astype(int))
 assert np.array_equal(col,np.repeat(np.arange(48),4))
 az=np.floor(theta/7.5).astype(int)
 val=az[[0,96]];assert len(set(val))==2
 put('colS','S',sub(np.flatnonzero(np.isin(az,val))))
 put('topSectorsS','S',sub(second[np.isin(az[second],val)]))
 legacy=np.unique(az[mapped['S01']//8])
 assert len(legacy)==12
 put('bottomLegacyS','S',sub(first[np.isin(az[first],legacy)]))
 c=model.pos['C31'];theta=np.degrees(np.arctan2(c[:,2],c[:,0]))%360
 band=model.sets['C22'][1];orderC=band[np.argsort(theta[band])]
 put('gridC','Ct',orderC[np.rint(np.arange(7)*48/7).astype(int)])
 fy=model.pos['F'][:,1];top=sub(np.flatnonzero(fy>112.08334))
 assert len(top)==2304*8
 for k in ('Fi','Fo'):put('band'+k,k,top)
 return pools
def calculate(code,gps):
 m=Target(code);sel=groups(m);pool=Inputs([code],False)
 print('pools',[(k,len(x[2]))for k,x in sel.items()],flush=True)
 folder=P(code+'_history')
 t0=time.perf_counter()
 for gp in gps:
  dest=P(code+'_'+gp+'_coverage.csv')
  if dest.exists():
   hist=readcsv(dest)
   assert len(hist)==len(sel)*3*len(list(keys(gp))) and len({(r['key'],r['sample'],r['dt_s'])for r in hist})==len(hist)
   print('checked',dest,flush=True);continue
  out=[]
  for num,key in enumerate(keys(gp)):
   meta=definition(key)
   eq,_=pool.get(meta);q=eq[code][0]
   with np.load(folder/(key+'.npz'))as data:orig=data['local']
   t=Time(q)
   for name,(parent,sp,ids) in sel.items():
    ref=orig[kmain.index(parent)]
    if np.isin(ref[:,2],ids).all():ans=ref.copy()
    else:ans,_=sp.peak(t,ids)
    lim=ref[-1,0]
    assert min(ref[:,0]-ans[:,0])>=-3.e-6 and lim>1e-5
    diff=max(0,lim-ans[-1,0])
    for j,f in enumerate((50,10,1)):
     dt=lim-ref[j,0];dy=lim-ans[j,0];interaction=dy-dt-diff
     r=100/lim
     out.append(dict(model=code,key=key,sample=name,base=parent,points=len(ids),dt_s=f*.005,full=lim,restricted=ans[j,0],tick=int(ans[j,1]),ip0=int(ans[j,2]),space_pct=r*diff,time_pct=r*dt,both_pct=r*dy,interaction_pct=r*interaction))
   if num%12==0:print(code,gp,num+1,key,round(time.perf_counter()-t0,1),flush=True)
  csvout(dest,out);print(dest,len(out),flush=True)
if __name__=='__main__':calculate(sys.argv[1],sys.argv[2:])
