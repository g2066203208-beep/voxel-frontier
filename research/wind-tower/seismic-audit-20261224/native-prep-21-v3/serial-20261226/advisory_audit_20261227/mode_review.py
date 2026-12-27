"""A100 modal audit. Run after extract_modes.py. All time constants in seconds."""
from pathlib import Path as P
import numpy as np, json,hashlib,re,csv
from scipy import linalg
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def table(p,rows):
 with P(p+'.csv').open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
  w.writeheader();w.writerows(rows)
def read_modes(dat,n):
 t=P(dat).read_text(errors='replace')
 mass=float(re.search(r'TOTAL MASS OF MODEL\s+(\S+)',t)[1])
 def block(mark,a,col):
  j=t.split(mark)[1].splitlines()
  rows=[x.split() for x in j if len(x.split())==col and x.split()[0].isdigit()][:n]
  assert [int(z[0]) for z in rows]==list(range(1,n+1))
  return np.array(rows,float)[:,a:]
 e=block('E I G E N V A L U E    O U T P U T',1,6)
 m=block('E F F E C T I V E   M A S S',1,7)
 assert np.all(e[:,3]==1)
 return mass,e,m
def era(resp,start,stride,k,rank=60):
 # Hankel H(i,j)=h[start+stride*(i+j)], two inputs and four outputs. Scale A vs U for conditioning only.
 dt=.005*stride
 z=resp[:,start::stride].copy()
 z[2:]*=.15
 h=z[:,np.add.outer(np.arange(k),np.arange(k+1)),:].transpose(1,0,2,3).reshape(4*k,2*k+2)
 U,s,Vt=linalg.svd(h[:,:-2],full_matrices=False)
 # Similar to the balanced ERA transition via a diagonal change of coordinates.
 A=U[:,:rank].T@h[:,2:]@Vt[:rank].T/s[:rank]
 lam=np.linalg.eigvals(A)
 p=np.log(lam.astype(complex))/dt
 p=p[p.imag>1.e-6];p=p[np.argsort(abs(p))]
 assert len(p)==rank//2 and np.all(p.real<0)
 freq=abs(p)/2/np.pi;zeta=-p.real/abs(p)
 # Test held-out data at the original 0.005 s interval. Fit on [start,40), validate over [40,240].
 def model(t):
  phi=np.exp(np.outer(t,p))
  return np.c_[phi.real,phi.imag]
 y=resp.transpose(1,0,2).reshape(-1,8)
 at=np.arange(start,8000,4);bt=np.arange(8000,len(y))
 W=np.linalg.lstsq(model(at*.005),y[at],rcond=1e-11)[0]
 errs=np.zeros(8);maxerr=np.zeros(8)
 for chunk in np.array_split(bt,10):
  delta=model(chunk*.005)@W-y[chunk]
  errs+=(delta*delta).sum(0);maxerr=np.maximum(maxerr,abs(delta).max(0))
 return freq,zeta,dict(start_s=start*.005,hankel_step_s=dt,blocks=k,H1_last_s=(start+(2*k-1)*stride)*.005,rank=rank,sv60_61=float(s[rank-1]/s[rank]),test_L2_per_channel=np.sqrt(errs/np.sum(y[bt]**2,0)).tolist(),test_max_per_channel=(maxerr/abs(y[bt]).max(0)).tolist())
def main():
 d=P('../operating_20261226');p=P('../stage1_20261226')
 recorded=json.loads(P('modes_native.json').read_text())
 for f in ['run.inp','run.dat','modes_raw.npz']:
  assert sha(f if 'npz' in f else d/f)==recorded['sha256'][f]
 prior=json.loads((p/'native_evidence.json').read_text())
 for f in ['run.inp','run.dat']:assert sha(p/f)==prior['sha256'][f]
 hist={v['check']:v['value'] for v in csv.DictReader((d/'reuse_checks.csv').open(encoding='utf-8-sig'))}
 for f in ['rna_X.npy','rna_Z.npy','pulse_history.json']:
  assert sha(p/f)==hist[f+'_SHA256']
 mass,e,m=read_modes(d/'run.dat',30)
 mp,ep,pm=read_modes(p/'run.dat',30)
 assert mass==mp and np.array_equal(e,ep) and np.max(abs(m-pm))<1e-7
 raw=np.load('modes_raw.npz')
 f=raw['freq'];u=raw['ring_disp'];q=raw['rna_disp'];nodes=raw['rna_id']
 assert np.max(abs(f-e[:,2]))<1e-6 and u.shape==(30,73,3)
 assert (raw['counts'][:64]==48).all() and (raw['counts'][64:-1]==24).all()
 x=np.stack([np.load(p/('rna_'+ax+'.npy')) for ax in 'XZ'],axis=-1)
 assert x.shape==(4,48001,2)
 tests=[era(x,*a) for a in [(4,10,320),(7,8,360),(201,10,300)]]
 F,Z=np.array([a[0] for a in tests]),np.array([a[1] for a in tests])
 fs=F.mean(0); z=Z.mean(0)
 omega=2*np.pi*f
 zr=.014523/(2*omega)+.00342442*omega/2
 accum=np.cumsum(m[:,:3],axis=0)
 small=[]
 for j in range(30):
  top=u[j,-2]; amp=np.linalg.norm(q[j],axis=1); ix=amp.argmax()
  tip=[int(np.where(nodes==label)[0][0]) for label in [200051,201051,202051]]
  small.append(dict(mode=j+1,Hz=f[j],T_s=1/f[j],tipX_over_top=top[0]/np.linalg.norm(top),tipZ_over_top=top[2]/np.linalg.norm(top),peakRNA_label=nodes[ix],maxRNA_over_U158=amp[ix]/np.linalg.norm(top),UZ200051=q[j,tip[0],2],UZ201051=q[j,tip[1],2],UZ202051=q[j,tip[2],2],eff_X_kg=m[j,0],eff_Z_kg=m[j,2],sum_X_over_printed_total=accum[j,0]/mass,sum_Z_over_printed_total=accum[j,2]/mass,ERA_Hz=fs[j],ERA_Hz_spread=np.ptp(F[:,j]),zeta_pct=100*z[j],zeta_range_pp=100*np.ptp(Z[:,j]),if_uniform_Rayleigh_pct=100*zr[j],ERA_freq_delta_pct=100*(fs[j]/f[j]-1)))
 assert np.max(abs(fs[:4]/f[:4]-1))<5e-4 and np.max(np.ptp(Z[:,:4],axis=0))<1e-5
 table('mode30',small)
 table('mode4_rings',[dict(mode=i+1,ring=name,nodes=n,h_m=y,U1=a,U2=b,U3=c) for i in range(4) for name,n,y,(a,b,c) in zip(raw['labels'],raw['counts'],raw['centroid'][:,1],u[i])])
 table('mode4_blades',[dict(mode=i+1,node=node,x=X,y=Y,z=Z,U1=a,U2=b,U3=c) for i in range(4) for node,(X,Y,Z),(a,b,c) in zip(nodes,raw['rna_xyz'],q[i])])
 summary=dict(max_printed_mass_entry_difference=float(np.max(abs(m-pm))),printed_total_kg=mass,eff_kg_printed_row_sums_XYZ=accum[-1].tolist(),normalized_to_printed_total_XYZ=(accum[-1]/mass).tolist(),pulse_sha256={f:sha(p/f) for f in ['run.inp','run.dat','rna_X.npy','rna_Z.npy']},channels='U1X U1Z U3X U3Z A1X A1Z A3X A3Z',training_end_exclusive_s=40,tests=[t[2] for t in tests],scope='internal numerical consistency, no experimental calibration')
 P('mode_id.json').write_text(json.dumps(summary,indent=2)+'\n')
 print('modes',np.c_[f[:4],fs[:4],z[:4]*100,zr[:4]*100],'relative validation errors',[(max(t[2]['test_L2_per_channel']),max(t[2]['test_max_per_channel'])) for t in tests])
if __name__=='__main__':main()