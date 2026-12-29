"""Independent two-point through-thickness quadrature on the fixed hole-edge line.
Optional module: NumPy, archived six-layer inputs, base and trial tensor arrays.
Use: python -B plate_line_check.py [root of NEW21_pilot_20261226]
"""
import csv, hashlib, json, sys
from math import sqrt
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent
root=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent
job=root/'stage2_isolation_20261229'/'F103844'
ori=root/'stage1_synthesis_20261226'
F=job.parent
assert __debug__
def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as st:
        for b in iter(lambda:st.read(1048576),b''): h.update(b)
    return h.hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
original={r['state']:r for r in rows(out/'plate_probe.csv')}
series_path=F/'results'/'series.csv'
series={(r['case'],int(r['frame'])):r for r in rows(series_path)}
q=1/sqrt(3)
N=np.array([(1-q)**2,(1+q)*(1-q),(1+q)**2,(1+q)*(1-q)])/4
elements=np.arange(384,13825,2304)
results={}
manifest={}
for code,deck,d in [('A100',ori/'run.inp',ori/'C48'),('F103844',job/'run.inp',job/'readback')]:
    paths=[deck,d/'initial.npz',d/'FLANGE_SOLID_dS.npy']
    for path in paths: manifest[path.relative_to(root).as_posix()]=digest(path)
    ini=np.load(paths[1],allow_pickle=False); frames=np.load(paths[2],mmap_mode='r')
    s=deck.read_text('ascii').split('*Part, name=FLANGE_SOLID\n*Node\n')[1]
    nodes=s.split('*Element, type=C3D8I\n')[0]
    xyz=np.array([[float(v) for v in row.split(',')[1:]] for row in nodes.splitlines()])
    cells=np.array([[int(v) for v in row.split(',')[1:]] for row in s.split('*Element, type=C3D8I\n')[1].split('*')[0].splitlines()])
    assert np.array_equal(cells,ini['plate_conn'])
    # The six elements in this local stack have flat upper and lower faces.
    # Integration point 4 is on the lower Gaussian plane, point 8 on the upper.
    block=xyz[cells[elements-1]-1]
    faces=block.reshape(6,2,4,3)
    assert np.ptp(faces[:,:,:,1],axis=2).max()<1e-9
    loc=faces.transpose(0,1,3,2)@N
    assert np.ptp(loc[:,:,[0,2]],axis=(0,1)).max()<1e-9
    X,Z=loc[0,0,[0,2]];R=np.hypot(X,Z);theta=np.degrees(np.arctan2(Z,X))%360
    assert abs(R-1.72759300888)<1e-6 and abs(theta-279.896215525)<1e-5
    y0,y1=loc[:,:,1].T
    dy=y1-y0
    assert min(dy)>0 and abs(dy.sum()-(max(y1)-min(y0)))<1e-8
    weights=dy[:,None]/2
    eta=(y0+y1)[:,None]/2+weights*np.array([-q,q])-(max(y1)+min(y0))/2
    h=dy.sum()
    assert abs((eta*weights).sum())<1e-11 and abs((eta**2*weights).sum()-h**3/12)<1e-11
    def stress(M):
        return M[elements-1][:,[3,7],:].astype(np.float64)*1.e-6
    G=stress(ini['Gravity_FLANGE_SOLID'])
    for k in [None,*range(len(frames))]:
        S=G if k is None else G+stress(frames[k])
        state='G' if k is None else 'WE_'+str(k)
        # Circumferential projection with +Y as the tower axis.
        T=(Z*Z*S[:,:,0]+X*X*S[:,:,2]-2*X*Z*S[:,:,4])/(R*R)
        mem=(T*weights).sum()/h
        m=(T*eta*weights).sum()*1000
        bend=.006*m/h**2
        assert mem<0 and m<0
        if k is not None:
            target=series[code,k]
            for key,val in [('m_tt_kNm_m',m),('membrane_tt_MPa',mem),('bend_tt_top_MPa',bend)]:
                assert abs(float(target[key])-val)<5.e-5,(code,k,key,val,target[key])
        if code=='A100' and state in original:
            for key,val in [('m_tt_kNm_per_m',m),('membrane_tt_MPa',mem)]:
                label='moment_tt_kNm_per_m' if key.startswith('m_') else key
                assert abs(float(original[state][label])-val)<5.e-5
        results[code,state]=(h,mem,m,bend)
rows_out=[]
g=results['A100','G'];G=results['F103844','G']
for k in ['G']+['WE_'+str(i) for i in range(120,541)]:
    h,a,m,b=results['A100',k]
    H,A,M,B=results['F103844',k]
    c=H/h
    b_fixed=b/(c*c)
    assert abs((M/m)/(c*c)-B/b)<1.e-10
    rows_out.append(dict(state=k,time_s='' if k=='G' else float(series['A100',int(k[3:])]['time_s']),source_h_mm=1000*h,trial_h_mm=1000*H,
        A100_m_tt=m,trial_m_tt=M,m_change_pct=(M/m-1)*100,A100_mem_MPa=a,trial_mem_MPa=A,
        A100_bend_MPa=b,fixed_old_m_bend_MPa=b_fixed,trial_bend_MPa=B,trial_bend_pct=(B/b-1)*100,
        A100_lin_upper_MPa=a+b,trial_lin_upper_MPa=A+B,trial_lin_upper_pct=((A+B)/(a+b)-1)*100,
        fixed_m_delta_bend_MPa=b_fixed-b,redistribution_delta_bend_MPa=B-b_fixed,
        signed_initial_M_shift_kNm_per_m=G[2]-g[2],signed_M_dynamic_shift_kNm_per_m=M-G[2]-(m-g[2]),
        signed_A100_dynamic_bending_MPa=b-g[3],signed_trial_dynamic_bending_MPa=B-G[3],
        cancellation_pct=100*(b_fixed-B)/(b_fixed-b)))
with (out/'plate_line_check.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows_out[0]))
    w.writeheader()
    w.writerows([r for r in rows_out if r['state'] in original])
with (out/'line5018_421.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows_out[0]));w.writeheader();w.writerows(rows_out[1:])
manifest[series_path.relative_to(root).as_posix()]=digest(series_path)
for key in ['m_change_pct','trial_bend_pct','cancellation_pct']:
    y=[row[key] for row in rows_out[1:]]
    print(key,len(y),min(y),max(y))
(out/'plate_line_sources.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
print('Two-point quadrature independently checked over 6 layers, 541 frames x 2 models and 2 gravity states. Moments in kN m / m.')
