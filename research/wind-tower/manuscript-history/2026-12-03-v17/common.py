import numpy as np
def score(times, displacement_xz, acceleration_absolute_xz, strand_delta_mpa, onset_s, expected_end_s):
 t=np.asarray(times,dtype=float)
 arrays=[np.asarray(x) for x in (displacement_xz,acceleration_absolute_xz,strand_delta_mpa)]
 assert t.ndim==1 and len(t)>1 and np.all(np.diff(t)>=0) and t[-1]>t[0] and np.all(np.isfinite(t))
 assert all(x.shape==(len(t),n) and np.all(np.isfinite(x)) for x,n in zip(arrays,(2,2,36)))
 if t[0]>1e-6 or abs(t[-1]-expected_end_s)>max(1e-5,expected_end_s*1e-6) or t[-1]<onset_s:
  return dict(status='incomplete',last_time_s=float(t[-1]),expected_end_s=expected_end_s)
 mask=t>=onset_s-1e-8
 if not np.any(mask):raise ValueError('Empty comparison window')
 u,a,stress=[x[mask] for x in arrays];ut=np.linalg.norm(u,axis=1);at=np.linalg.norm(a,axis=1);i,j=np.unravel_index(stress.argmax(),stress.shape)
 return dict(status='complete_window',coincident_time_pairs=int(np.count_nonzero(np.diff(t)==0)),U_m=float(ut.max()),U_time_s=float(t[mask][ut.argmax()]),A_ms2=float(at.max()),A_time_s=float(t[mask][at.argmax()]),delta_MPa=float(stress[i,j]),stress_time_s=float(t[mask][i]),stress_column=int(j))

