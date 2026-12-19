import numpy as np,json,csv,hashlib,sys
from pathlib import Path as P
folder=P(__file__).resolve().parent
if len(sys.argv)>1:
 root=P(sys.argv[1])
else:
 root=next((q for q in (folder,folder.parent.parent/'modes',folder.parent/'reset'/'figs') if (q/'mode_points.csv').is_file() and (q/'modal_evidence.json').is_file()),None)
 if root is None:raise SystemExit('Pass the directory with the archived R57 mode_points.csv and modal_evidence.json as the first argument.')
r4=P(sys.argv[2]) if len(sys.argv)>2 else folder/'R4_obs.csv'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(root/'mode_points.csv')=='386b5bd21b513a946e0782cf53eace23275e4cf377edc712c07d835a4430af55'
assert sha(root/'modal_evidence.json')=='6b445c6b877de8e086f71066d78bfb6d84e0e00b363e3047c5d1436def52f8a1'
if len(sys.argv)<3:assert sha(r4)=='82c8d65e62a2d9c5c009444d617806b67e7e8deac7e60c4bb95c572824903b41'
a=list(csv.DictReader((root/'mode_points.csv').open(encoding='utf8')))
b=list(csv.DictReader(r4.open()))
ids=[r['point'] for r in a if r['mode']=='1']
assert len(set(ids))==len(ids)==190
def block(data,j):
 d={r['point']:r for r in data if int(r['mode'])==j}
 return [d[k] for k in ids]
def V(vals,names):
 return np.array([[[float(r[k]) for k in names] for r in vals[j]] for j in range(4)])
A=[block(a,j) for j in range(1,5)]
B=[block(b,j) for j in range(1,5)]
XYZ=V(A,['x_m','y_m','z_m']);X4=V(B,'xyz')
assert max(abs(XYZ-X4).flatten())<.0001
T=V(A,['Ux','Uz'])[:,:35];R=V(B,['ux','uz'])[:,:35]
U=V([v[35:] for v in A],['Ux','Uy','Uz'])
W=V([v[35:] for v in B],['ux','uy','uz'])
F=np.array([m['freq'] for m in json.loads((root/'modal_evidence.json').read_text())['R57']])
G=np.array([float(x[0]['freq']) for x in B])
def norm(q):
 z=q.reshape(len(q),-1);return z/np.linalg.norm(z,axis=1)[:,None]
def mac(q,p):return (norm(q)@norm(p).T)**2
def space(q,p):
 x,y=[np.linalg.qr(norm(z[:2]).T)[0] for z in (q,p)];return np.linalg.svd(x.T@y,compute_uv=False)**2
h=XYZ[0,:35,1]/158.
ref=np.array([np.polyval(c+[0,0],h) for c in [[-.99689,3.31473,-4.57971,3.08299,.17888],[.36850,-2.55828,3.47648,-1.87776,1.59106]]]);ref=ref/ref[:,[-1]]
summary=dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'mode_points.csv',root/'modal_evidence.json',r4]},max_abs_coordinate_error_m=abs(XYZ-X4).max(),R57_Hz=F,R4_Hz=G,relative_pct=(G/F-1)*100,MAC_35rings_xz=mac(T,R),MAC_155rna_xyz=mac(U,W),MAC_153blades_xyz=mac(U[:,:153],W[:,:153]),tower_X_fraction_R4=(R[:,:,0]**2).sum(axis=1)/(R**2).sum(axis=(1,2)),tower_pair_cos2=space(T,R),rna_pair_cos2=space(U,W),shape_MAC_col1_He_col2_Xu=mac(np.stack([T[0,:,0],T[1,:,1]]),ref),shape_maxdiff_He_Xu_applying_same_height_norm=abs(ref[0]-ref[1]).max(),shape_112=ref[:,30])
s=json.dumps(summary,default=lambda x:x.tolist(),indent=2)
path=folder/'MAC4.json'
if '--record' in sys.argv[3:]:
 (folder/'MAC4_rebuilt.json').write_text(s)
elif path.is_file():
 expected=json.loads(path.read_text())
 for k,x in summary.items():
  if k!='source_sha256':np.testing.assert_allclose(expected[k],x,atol=1e-12,rtol=1e-12)
 print('Checked against archived MAC4.json at absolute and relative tolerance 1e-12.')

print(s)
