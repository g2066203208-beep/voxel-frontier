"""Build the compact input from an R52-07 checkout or its public Git blobs."""
from pathlib import Path
import hashlib, csv, io, json, urllib.request, sys
import numpy as np
P=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1])
C='d5a1dace6389ada826968ff845f4d060a104d5f3'
F='research/wind-tower/manuscript-history/2026-12-18-followup/'
M='public/thesis-studio/editor-data/manuscript-advisor-v31.json'
src={}
def get(path,commit=C,blob=None):
    local=ROOT/path
    data=local.read_bytes() if local.exists() else urllib.request.urlopen('https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+commit+'/'+path,timeout=60).read()
    b=hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()
    if blob: assert b==blob,path
    src[path]=dict(commit=commit,sha256=hashlib.sha256(data).hexdigest(),git_blob=b)
    return data
def read(data):return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
d=json.loads(get(M))
assert d['online_revision']['version']=='V31-R52-07'
p={b['id']:b.get('rows') for c in d['chapters'] for b in c['blocks'] if b['id'] in ['r52-site-tab','r53-spectrum-tab','r52-combined-tab','r52-levels-tab']}
assert len(p)==4
s=json.loads(get(F+'independent-review/spectrum_screen.json'))
f=s['source_blob_sha']
def source(k):
    path,= [i for i in f if i.endswith('/'+k)]
    return read(get(path,s['reviewed_commit'],f[path]))
raw=source('raw_spectra.csv')
grid=np.array([float(r['T_s']) for r in raw if r['eq']=='EQ07' and .1<=float(r['T_s'])<=9])
records=[]
for r in s['records']:
    k=r['id']
    if k.startswith('EQ'):
        x=[z for z in raw if z['eq']==k];col='RotD50'
    else:
        x=source('spec_'+k+'.csv');col='RotD50_PSA'
    u=np.array([float(z['T_s']) for z in x])
    assert np.all(np.diff(u)>0) and u[0]<=grid[0] and u[-1]>=grid[-1]
    vi=np.interp(grid,u,[float(z[col]) for z in x])
    assert abs(vi[grid==s['T1_s']].item()-r['T1'])<1.e-10
    records.append(dict(id=k,event=r['event'],RotD50=vi.tolist()))
site=source('site.csv')
targets=source('targets.csv')
sel=['scenario','degree','design_basic_g','level','site','group','tg_s','alpha_max','target_at_6','T1_s','CD_at_T1','CV_at_T1']
levels=[{k:r[k] for k in sel} for r in site]
for r in levels:
    z=[w for w in targets if w['scenario']==r['scenario'] and .1<=float(w['T_s'])<=9]
    assert np.array_equal(grid,[float(w['T_s']) for w in z])
    r['CD']=[float(w['CD_target']) for w in z]
mn=read(get(F+'independent-review/minimax_screen.csv'))
comb=read(get(F+'spec/combined.csv'))
peaks=read(get(F+'spec/levels/peaks.csv'))
data=np.load(io.BytesIO(get(F+'spec/histories.npz')))
t=data['t_s']; h=data['T1_CD']
assert h.shape==(49800,13) and np.allclose(t,30+.005*np.arange(len(t)))
j=int(np.linalg.norm(h[:,2:4],axis=1).argmax())
idx={j}
for w in peaks:
    for k in ['U_time_s','A_time_s']:
        idx.add(int(round((float(w[k])-30)/.005)))
keys=sorted(idx)
vectors=[dict(t=float(t[i]),W_U=h[i,2:4].tolist(),W_A=h[i,4:6].tolist(),E_U=h[i,6:8].tolist(),E_A=h[i,8:10].tolist()) for i in keys]
out=dict(sources=src,printed=p,periods=grid.tolist(),records=records,levels=levels,minimax=mn,combined=comb,peaks=peaks,vectors=vectors)
(P/'input.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
