"""The first 63 histories were already extracted before bounds were retained.
Check all previous values. Save the interval upper bounds in separate files."""
from batch90 import *
code='A90';m=Target(code);pool=Inputs([code],False);d=P('A90_bounds');d.mkdir(exist_ok=True)
errmax=0.;count=0
for it,key in enumerate(keys('E')):
 with np.load('A90_history/'+key+'.npz')as z:old=z['local']
 a,g=pool.get(definition(key))
 resp,stats=m.examine(a[code][0])
 vals=np.stack([resp[k]for k in kmain])
 caps=np.stack([m.caps[k]for k in kmain])
 errmax=max(errmax,float(np.max(abs(old[:,:,0]-vals[:,:,0]))))
 assert errmax<1e-7 and np.array_equal(old[:,:,1:],vals[:,:,1:])
 assert min((caps-old[:,2,0,None]).ravel())>=0
 count+=vals.shape[0]*vals.shape[1]
 dest=d/(key+'.npy')
 if not dest.exists():np.save(dest,caps,allow_pickle=False)
 else:assert np.array_equal(np.load(dest),caps)
 if it%12==0:print(it+1,key,'ok',flush=True)
dump('bound_confirmation.json',dict(peak_checks=count,max_error=errmax,identical_location_and_tick=True,source='A90 single earthquake history outputs and 90 modal fields'))
print('all checks',count,errmax,flush=True)
