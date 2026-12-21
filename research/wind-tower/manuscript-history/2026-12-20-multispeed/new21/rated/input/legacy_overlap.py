"""Collect and validate the historical no-seismic comparison values. Does not reconstruct responses or start a solver.
Use a local checkout of the pinned commit, or read only the four small CSV exports from GitHub by passing --remote.
"""
import csv,io,json,sys,gzip,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
history=root.parents[3]
old=history/'2026-12-19-advisor-scope'
commit='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
origin='research/wind-tower/manuscript-history/2026-12-18-native-i9/data/'
manifest={row[0]:row for row in csv.reader((old/'history.csv').open(encoding='utf-8-sig'))}
sources={}
def load(path):
    key=origin+path
    entry=manifest[key]
    assert int(entry[3])<1300000
    if sys.argv[1]=='--remote':
        import requests
        r=requests.get('https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+commit+'/'+key,timeout=(9,22))
        r.raise_for_status()
        b=r.content
    else:b=(Path(sys.argv[1])/key).read_bytes()
    assert hashlib.sha256(b).hexdigest()==entry[4]
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==entry[1]
    sources[path]=dict(commit=commit,path=key,sha256=entry[4],bytes=len(b))
    return list(csv.DictReader(io.StringIO((gzip.decompress(b) if path.endswith('.gz') else b).decode('utf-8-sig'))))
def save(file,rows):
    with (root/file).open('w',encoding='utf8',newline='') as stream:
        wr=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
meta=json.loads((root/'legacy_windows.json').read_bytes())
peaks={(r['tag'],float(r['t_s'])):r for r in csv.DictReader((old/'v07/analysis/flange_frame_check.csv').open())}
check={r['tag']:r for r in csv.DictReader((old/'global/data/native_check.csv').open())}
history_rows=[];joint_rows=[]
for k,ref in [('W100','base_MPa'),('W','IR120_MPa')]:
    joints=load(k+'.csv')
    raw=load(k+'.csv.gz')
    print(k, 'columns',list(joints[0])[:32])
    assert np.array_equal([float(q['t']) for q in joints],np.arange(111))
    ticks=np.array([float(q['time']) for q in raw])
    assert len(ticks)==22001 and np.max(abs(ticks-.005*np.arange(22001)))<1e-5
    assert all(float(q['agX'])==float(q['agZ'])==0 for q in raw)
    assert meta[k]['odb']==check[k]['odb_sha256'] and sources[k+'.csv.gz']['sha256']==check[k]['history_sha256']
    for pair,prefix in [(('U1','U3'),'rp_U_m'),(('A1','A3'),'rp_Aabs_ms2')]:
        v=np.array([np.hypot(*[float(r[u]) for u in pair]) for r in raw])
        assert abs(v.max()-float(check[k][prefix]))<1e-7 and abs(ticks[v.argmax()]-float(check[k][prefix+'_t']))<1.e-5
    for j in range(30,111):
        r=raw[200*j];q=joints[j]
        assert float(q['t'])==float(r['time'])==j
        assert abs(float(q['flange'])-float(peaks['W',j][ref]))<1e-7
        history_rows.append(dict(model=k,step_s=j,eq_phase_s=j-30,**{key:float(r[key]) for key in ('U1','U3','A1','A3','RF1','RF3','M1','M3')}))
        joint_rows.append(dict(model=k,step_s=j,eq_phase_s=j-30,**q))
    print(k,'checked',len(raw),len(joints))
save('legacy_rp.csv',history_rows);save('legacy_fields.csv',joint_rows)
(root/'legacy_sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf8')
