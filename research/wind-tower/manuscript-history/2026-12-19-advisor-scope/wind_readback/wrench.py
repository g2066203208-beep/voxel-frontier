"""Compare table 3-11 and actual R55 reference-point amplitudes to the rotated R54 forces."""
from pathlib import Path
import io,hashlib,json,re,zipfile,requests
import numpy as np
base='g2066203208-beep/voxel-frontier/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/'
r54='R54_GLOBAL_WRENCH/'
r55='R55_FULL_WIND_EQ_DIAGNOSTIC/'
def get(path):
    r=requests.get('https://raw.githubusercontent.com/'+base+path,timeout=90)
    r.raise_for_status()
    if r.content[:7]==b'version':
        r=requests.get('https://media.githubusercontent.com/media/'+base+path,timeout=90)
        r.raise_for_status()
    return r.content
def sha(b):
    return hashlib.sha256(b).hexdigest()
r=json.loads(get(r55+'receipt.json'))
q=np.array(r['reference_point_m'])
p=np.array(r['nominal_hub_m'])
assert (q==[0,160,0]).all() and (p==[0,161.36880577351,-7.0729823564514]).all()
rotated=json.loads(get(r54+'receipt.json'))['cases']
published={'NTM':[109.847,230.128,1729.850,17.924,12.830,15.885],
           '1ETM':[153.205,269.856,1945.307,24.938,19.083,18.474]}
output=[]
for a in r['cases']:
    c=a['case']
    d=get(r54+c+'_R44_axes_moving_hub.csv')
    assert sha(d)==rotated[c]['rotated_csv_sha256']
    data=np.loadtxt(io.BytesIO(d),skiprows=1,delimiter=',')
    assert data.shape==(12001,7) and np.max(abs(data[:,0]-100-.05*np.arange(12001)))<1e-8
    t=data[:-1,0]-100
    f=data[:-1,1:4]
    mp=data[:-1,4:7]
    mq=np.array([mp[:,0]+(p[1]-q[1])*f[:,2]-p[2]*f[:,1],
                 mp[:,1]+p[2]*f[:,0],mp[:,2]-(p[1]-q[1])*f[:,0]]).T
    w=np.column_stack((f,mq))
    peaks=np.max(abs(w),axis=0)
    table=np.round(peaks/np.array([1e3]*3+[1e6]*3),3)
    assert np.all(table==published[c])
    residual=np.max(abs(mp+np.cross(p,f)-mq-np.cross(q,f)))
    assert residual<1e-6
    s=np.minimum(1,t/10)
    expected=w*(3*s**2-2*s**3)[:,None]
    body=get(r55+a['archive'])
    assert sha(body)==a['sha256']
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        amp=z.read('wind_amplitudes.inc')
        cl=z.read('cload_aligned.inc')
    assert sha(amp)==a['files']['wind_amplitudes.inc'] and sha(cl)==a['files']['cload_aligned.inc']
    assert len(re.findall(rb'(?mi)^\*Amplitude,',amp))==len(re.findall(rb'(?mi)^\*Cload,',cl))==150
    checks=[]
    for j,name in enumerate(('FX','FY','FZ','MX','MY','MZ')):
        key='R55_RNA_'+name
        start=('*Amplitude, name='+key+', time=STEP TIME\n').encode('ascii')
        assert amp.count(start)==1
        series=amp.split(start)[1].split(b'*')[0]
        arr=np.fromstring(b','.join(series.strip().splitlines()),sep=',').reshape(-1,2)
        assert arr.shape==(12000,2) and np.max(abs(arr[:,0]-t))<1e-8
        errors=np.max(abs(arr[:,1]-expected[:,j]))
        assert errors<1e-7
        assert ('amplitude='+key+'\nSET_RNA_RP, %d, 1.'%(j+1)).encode('ascii') in cl
        checks.append(float(errors))
    item=dict(case=c,source_sha256=sha(d),archive=r55+a['archive'],archive_sha256=sha(body),amplitudes_sha256=sha(amp),
              cload_sha256=sha(cl),table_3_11_kN_MNm=table.tolist(),t_peak_s=t[np.argmax(abs(w),axis=0)].tolist(),
              table_post_ramp_kN_MNm=np.round(np.max(abs(expected),axis=0)/np.array([1e3]*3+[1e6]*3),3).tolist(),
              peak_origin_moment_error_Nm=residual,amplitude_max_abs_difference_N_Nm=checks)
    output.append(item)
    print(c,item,flush=True)
Path(__file__).with_suffix('.json').write_text(json.dumps(dict(base=base,P=p.tolist(),Q=q.tolist(),N=len(t),cases=output),indent=2)+'\n')
