"""Read-only response cross-checks on existing native outputs. No deck generation."""
from transfer import *
import csv
def save(name,data):
 assert data
 with P(name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def grid(n,step):
 k=np.arange(0,n,step)
 return k if k[-1]==n-1 else np.r_[k,n-1]
def main():
 h=Model();allrows=[];peak=[]
 assert len(set(tuple(s) for s in h.ids))==119 and len(h.nu)==48
 def qc(case,loc,key,unit,x,v):
    x=np.asarray(x,dtype=float);v=np.asarray(v,dtype=float)
    assert x.shape==v.shape and np.isfinite(x).all() and np.isfinite(v).all()
    err=x-v;ref=np.max(abs(v));absmax=np.max(abs(err));L2=np.linalg.norm(err)/np.linalg.norm(v)
    allrows.append(dict(case=case,location=loc,field=key,unit=unit,samples=x.size,peak_component_native=ref,abs_max_err=absmax,rel_Linf=absmax/ref,rel_L2=L2))
 for p,q in zip('XZ',h.q):
    for key,z in [('GU',0),('GA',2)]:
       qc('PULSE_'+p,'RNA',key,'m' if not z else 'm/s2',h.rna@q[key],q['direct'][z:z+2])
    qc('PULSE_'+p,'FLANGE_SOLID_48','dS','MPa',h.stress(q['GU'][:,::10].astype(float),h.nu),q['stress'].astype(float)/1e6)
 case='NEW21_I7D_D05';g=event(case);n=len(g)
 assert n==21000 and np.max(abs(g))>0
 b=dict(np.load(live/'E_D05.npz'))
 m=h.response(g);t=grid(n,50);l=grid(n,10)
 assert np.max(abs(b['t']-t*.005))<5.e-6
 def check_signal(site,key,unit,x,v,indices):
    qc(case,site,key,unit,x,v)
    a=np.hypot(*x);ac=np.hypot(*v)
    peak.append(dict(location=site,field=key,unit=unit,n=len(a),peak_native=ac.max(),peak_reconstruction=a.max(),
      t_native_s=DT*indices[ac.argmax()],t_reconstruction_s=DT*indices[a.argmax()],max_norm_abs_error=abs(ac-a).max()))
 rs=h.rna_signal(g,m)
 check_signal('RNA','U','m',rs[:2],b['RNA'][:,:2].T,np.arange(n))
 check_signal('RNA','Aabs','m/s2',rs[2:],b['RNA'][:,2:].T+g.T,np.arange(n))
 ring=np.zeros((2,72,2,len(t)))
 for j,u,y in h.rings(g,m):
    ring[0,j:j+6]=u[:,:,t];ring[1,j:j+6]=y[:,:,t]
    for k,site in enumerate(h.nodes[j:j+6]):
       if site not in ['R46_33_L','R46_33_U','R46_36_U']:continue
       check_signal(site,'U','m',u[k],b[site][:,:2].T,np.arange(n))
       check_signal(site,'Aabs','m/s2',y[k],b[site][:,2:].T+g.T,np.arange(n))
 for i,k in enumerate(['U','A']):
    observed=b[k][:,:,[0,2]].astype(float)
    if i:observed+=g[t,None,:]
    qc(case,'RINGS_72','Aabs' if i else 'U','m/s2' if i else 'm',ring[i],observed.transpose(1,2,0))
 qc(case,'FLANGE_SOLID_48','dS','MPa',h.stress(m[0][:,l],h.nu),b['plate48'][h.pick].astype(float).transpose(0,2,1)/1.e6)
 for comp in ['CSEG_31','SSEG_01']:
    ids=[i for i,r in enumerate(h.ids) if r[0]==comp]
    actual=np.stack([b[comp+'_dS'][:,h.ids[j][1]-1,h.ids[j][2]-1,:] for j in ids]).astype('f8').transpose(0,2,1)/1.e6
    init=np.load(live/'initial90.npz')['Gravity_'+comp]
    s0=np.array([init[h.ids[j][1]-1,h.ids[j][2]-1] for j in ids],dtype=float)/1e6
    qc('GRAVITY',comp,'S0','MPa',h.s0[ids],s0)
    qc(case,comp+'_'+str(len(ids)),'dS','MPa',h.stress(m[0][:,t],ids),actual)
 save('basis_qc.csv',allrows);save('basis_peaks.csv',peak)
 q=dict(max_rel_Linf=max(x['rel_Linf'] for x in allrows),max_rel_L2=max(x['rel_L2'] for x in allrows),
        max_t_shift_s=max(abs(x['t_native_s']-x['t_reconstruction_s']) for x in peak),peak_channels=len(peak),
        groups=len(allrows),samples=sum(i['samples'] for i in allrows),steps='pulse X/Z and D05 pure E',
        sources={str(p):sha(p) for p in [P('basis90.npz'),P('basis90_X.npz'),P('basis90_Z.npz'),live/'initial90.npz',live/'E_D05.npz',old/'pulse_history.json',old/'stress_R05.npz']})
 print({k:v for k,v in q.items() if k!='sources'},flush=True)
 assert q['max_rel_Linf']<2.e-4 and q['max_rel_L2']<2.e-4 and q['max_t_shift_s']<.0051
 P('validation90.json').write_text(json.dumps(q,indent=2)+'\n')
if __name__=='__main__':main()
