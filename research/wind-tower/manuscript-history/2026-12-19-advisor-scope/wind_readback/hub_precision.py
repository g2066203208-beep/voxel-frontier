"""Compare archived hub means and sample standard deviations with float32 and float64 reductions."""
from pathlib import Path
import io,requests,hashlib,json
import numpy as np
root=Path(__file__).resolve().parent
archive=json.loads((root/'bts.json').read_text())
rows=[]
for case in ('NTM','1ETM'):
    url=archive['base']+'public/thesis-studio/wind-figures/native/native-full-11.4-'+case+'/'
    a=requests.get(url+'audit.json',timeout=60)
    b=requests.get(url+'hub_uvw.csv',timeout=60)
    a.raise_for_status()
    b.raise_for_status()
    record=next(r for r in archive['records'] if r['case']=='rated_'+case)
    assert hashlib.sha256(b.content).hexdigest()==record['csv_sha256']
    saved=a.json()
    x=np.loadtxt(io.BytesIO(b.content),delimiter=',',skiprows=1)
    assert x.shape==(12000,4) and np.max(abs(x[:,0]-100-.05*np.arange(len(x))))<1e-8
    for dtype in ('float32','float64'):
        values=np.ascontiguousarray(x[:,1:],dtype=dtype)
        assert np.array_equal(values,x[:,1:])
        avg=values.mean(axis=0)
        sd=values.std(axis=0,ddof=1)
        diff=np.max(abs(avg-saved['hub_mean']))
        diff_sd=np.max(abs(sd-saved['hub_std']))
        if dtype=='float32':assert diff==0 and diff_sd==0
        rows.append(dict(case=case,dtype=dtype,mean_uvw_ms=avg.tolist(),sample_sd_uvw_ms=sd.tolist(),
                         max_abs_difference_mean_ms=diff,max_abs_difference_sd_ms=diff_sd))
        print(case,dtype,diff,diff_sd,flush=True)
(root/'hub_precision.json').write_text(json.dumps(dict(numpy=np.__version__,rows=rows),indent=2)+'\n')
