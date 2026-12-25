"""Read back archived JiaYu ERA5 derived hourly series; retain full precision internally."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
p=Path(sys.argv[1])
sha=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha=='c230432b2dafc92de4e0c03da3b4359c356393dc323aaf1ce5090bca08478ac1'
with np.load(p,allow_pickle=False) as f:
 t=f['time_utc'];u10=f['u10'];u100=f['u100'];uh=f['uhub'];a=f['alpha'];v=f['alpha_valid']
 assert len(t)==184080 and v.sum()==180768
 assert t[0]==np.datetime64('2005-01-01T00:00:00') and t[-1]==np.datetime64('2025-12-31T23:00:00')
 assert np.all(np.diff(t)==np.timedelta64(1,'h'))
 err_alpha=float(np.max(abs(a[v]-np.log(u100[v]/u10[v])/np.log(100/10))))
 err_U=float(np.max(abs(uh[v]-u100[v]*(161.368806/100)**a[v])))
 assert err_alpha<1e-12 and err_U<1e-12
 mask=v&np.isfinite(a)&(uh>=10)&(uh<14)
 assert mask.sum()==5532
 p5,med,p95=np.quantile(a[mask],[.05,.5,.95])
 nominal=.2;raw=.1*(p95-p5)
 alphas=np.round([nominal-raw,nominal,nominal+raw],3)
 assert np.array_equal(alphas,[.183,.2,.217])
 d=(alphas[2]-alphas[1])/(p95-p5)
 result=dict(source_sha256=sha,source_ref='0f0c3dd9dea49cdfe103a15e579c0b40c53a55c9',source_path='public/thesis-studio/figure-audit/R53/hourly_site_series.npz',site_lon_lat=[113.925,30.2],total_hours=len(t),valid_alpha_hours=int(v.sum()),near_rated_bin_hours=int(mask.sum()),
   bin='10<= extrapolated Uhub <14 m/s',P05=float(p5),P50=float(med),P95=float(p95),raw_step=float(raw),
   rounded_alpha=alphas.tolist(),actual_normalized_step=float(d),profile_ref_height_m=100.,hub_height_m=161.368806,
   independent_max_alpha_reconstruction_error=err_alpha,independent_max_hub_velocity_reconstruction_error_mps=err_U,
   limitation='ERA5 10-100m-derived shear proxy; hub extrapolated; representative empirical percentile interval, not direct in-situ rotor-height measurement or regulatory tolerance.')
 print(json.dumps(result,indent=2))
