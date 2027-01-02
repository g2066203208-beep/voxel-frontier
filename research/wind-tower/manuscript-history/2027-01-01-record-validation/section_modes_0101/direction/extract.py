"""Compact validation case. Extract the unpruned wind and two earthquake traces.
The four files have shape (3,2,20020), with axes condition, component, time.
"""
from run import *
case='W50_30_7R06'
if __name__=='__main__':
    k,w,a,b=next(loops('A90',{case}))
    for i,method in enumerate(('ref90',*rules)):
        x=np.stack((w[i],a[i],b[i]))
        assert x.shape==(3,2,20020)
        np.savez_compressed(here/('trace_'+method+'.npz'),key=k,rule=method,t0_s=30.,dt_s=.005,mat=x)
        print(method,x.shape,H(here/('trace_'+method+'.npz')))
