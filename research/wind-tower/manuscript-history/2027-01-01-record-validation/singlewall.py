"""Reuse the original paired coordinates for a one-wall verification. No new jobs."""
from wall90 import *
c=sys.argv[1]
inp=np.load('B90_all_slices.npz');keys=inp['keys'];q=inp['Q'];v=inp['pks'];pool=Inputs([c],False)
for i,k in enumerate(keys):
 data=pool.get(definition(k))[0][c][0]
 v[i,1]=load_peak(c,k)
 q[i,1]=data[:,v[i,0,:,1].astype(int)].T
 if i%100==0:print(i,k,flush=True)
np.savez_compressed(c+'_wallcheck_slices.npz',Q=q,codes=['A90',c],keys=keys,metrics=local,pks=v)
main(c+'_wallcheck')
