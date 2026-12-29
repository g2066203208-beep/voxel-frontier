"""Audit existing 112 m prestress cases. No Abaqus job is submitted or changed."""
import csv, hashlib, json, math, re, sys, zipfile, io
from pathlib import Path as P
import numpy as np

if not __debug__:
    raise SystemExit("Run without -O so every check is active.")
b=P(sys.argv[1]) if len(sys.argv)>1 else P("D:/WT52/Bearing112_Review_20261229")
s=b/"pt_sensitivity"
outdir=P(sys.argv[2]) if len(sys.argv)>2 else P("archive20261229")
outdir.mkdir(exist_ok=True,parents=True)
def rd(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def js(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def close(a,b,tol=1.e-6):
    assert math.isfinite(float(a)) and math.isclose(float(a),float(b),rel_tol=1.e-9,abs_tol=tol),(a,b)
def code(d):
    return d.read_text(encoding="utf8",errors="replace")
def sha(data):
    return hashlib.sha256(data).hexdigest()

src=js(s/'source_sha256.json')
assert len(src)==34
for p,h in src.items():
    assert digest(P(p))==h,p
cfg=js(s/'inputs.json')
keys=['low','finite','high']
final=rd(s/'prestress_end.csv')
assert [i['case'] for i in final]==keys
ctrl=(b/'finite/trial.inp').read_bytes()
assert cfg['reference_sha']==sha(ctrl) and ctrl.count(b'*Step,')==1
assert b'nlgeom=YES' in ctrl and b'*Contact Pair' in ctrl and b'PT_BALANCE' in ctrl
base=b'PT_36X15P2-1.SET_PT_ALL_ELEMS, 1.28e+09, 0., 0.,'
assert ctrl.count(base)==1
audit={'cases':{},'source_hashes_verified':len(src),'screens':{}}
snapshots={}
store={}
def put(rel,path):
    assert rel not in store
    store[rel]=path
for j,k in enumerate(keys):
    home=b if k=='finite' else s
    d=home/k
    png=home/'native'/k
    row=final[j]
    sigma=[1267.2,1280.,1292.8][j]
    close(row['initial_MPa'],sigma)
    new=(d/'trial.inp').read_bytes()
    if k!='finite':
        assert cfg['cases'][k]['sha256']==sha(new)
        mod=base.replace(b'1.28e+09',('%.4e'%(sigma*1.e6)).encode())
        assert ctrl.replace(base,mod)==new
        put(k+'/change.diff',d/'change.diff')
    msg=code(d/'run.msg')
    for nm in ['check','run']:
        log=code(d/(nm+'.log'))
        assert 'Abaqus JOB '+nm+' COMPLETED' in log and 'Abaqus 2025' in log
        warnings=[x.strip() for x in code(d/(nm+'.dat')).splitlines() if '***WARNING:' in x]
        assert len(warnings)==8 and warnings==code(s/('reference_'+nm+'.txt')).splitlines()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in code(d/'run.sta')
    assert all('THE ANALYSIS HAS BEEN COMPLETED' in t for t in (code(d/'run.dat'),msg))
    for n,term in [(0,'ERROR MESSAGES'),(8,'WARNING MESSAGES DURING USER INPUT PROCESSING'),(0,'WARNING MESSAGES DURING ANALYSIS')]:
        assert re.search(r'^\s*'+str(n)+r'\s+'+term,msg,re.M)
    assert re.search(r'TOTAL OF\s+20\s+INCREMENTS',msg)
    for fi in ['trial.inp','check.log','check.dat','run.log','run.msg','run.sta','run.dat']:
        put(k+'/'+fi,d/fi)
    fields=home/'fields'/(k+'.csv')
    transfer=(b/'edge6' if k=='finite' else s)/('transfer_'+k+'.csv')
    put('fields/'+fields.name,fields)
    put('fields/'+transfer.name,transfer)
    F,T=rd(fields),rd(transfer)
    assert len(F)==len(T)==20
    for it,(f,t) in enumerate(zip(F,T),1):
        assert int(f['frame'])==int(t['frame'])==it and f['case']==t['case']==k
        close(f['step_fraction'],it*.05)
        close(t['progress'],it*.05)
        archive=home/'fields'/(k+'_%03d.npz'%it)
        with np.load(archive,allow_pickle=False) as v:
            ids=v['ids'].copy()
            assert np.array_equal(ids,np.arange(1297,2593))
            gaps=v['COPEN'].astype(float)*1.e3
            pressure=v['CPRESS'].astype(float)/1.e6
            close(gaps.max(),f['max_mm'],2.e-6)
            close(pressure.max(),f['max_MPa'],2.e-5)
            assert ids[gaps.argmax()]==int(f['node'])
            force=v['CNORMF'][:,1].astype(float)+v['CSHEARF'][:,1].astype(float)
            close(force.sum(),t['interface_vertical_N'],1.)
            if it==20:
                snapshots[k]=gaps
                close(force.sum()+float(t['tendon_RF2_N']),0.,1.)
                assert abs(float(t['compatibility_max_um']))<.01
                R=np.hypot(v['xyz'][:,0],v['xyz'][:,2])
                close(1.e3*np.average(R,weights=force),row['ref_vertical_R_mm'],3.e-4)
                close(100*force[:216].sum()/force.sum(),row['first_row_share_pct'],1.e-4)
                assert np.max(pressure[432:])==0
                assert abs(pressure[gaps.argmax()])<1.e-9
                put('fields/'+archive.name,archive)
    for m in ['max_mm','max_MPa','flange_peeq','concrete_maxPrincipal_MPa','steel_mises_MPa','CAREA','outer_avg_S22_MPa']:
        close(row[m],F[-1][m],1.e-7)
    for col,v in {'node':2399,'flange_peeq_el':6714,'flange_peeq_ip':7,'concrete_maxPrincipal_MPa_el':102,'concrete_maxPrincipal_MPa_ip':1,'steel_mises_MPa_el':9,'steel_mises_MPa_ip':5}.items():
        assert int(row[col])==v
    views=js(png/'views.json')
    section=js(png/'section.json')
    assert section['deformed_scale']==1 and section['cut'].startswith('Elements adjoining Z=0')
    put(k+'/views.json',png/'views.json')
    put(k+'/section.json',png/'section.json')
    for f in ['section_020.png','FLANGE_COPEN_020.png','FLANGE_CPRESS_020.png','FLANGE_PEEQ_020_actual.png','SSEG_S_020.png','CSEG_S_020.png']:
        file=png/f
        assert file.read_bytes().startswith(b'\x89PNG')
        if f!='section_020.png':
            vals=[v for v in views if v['file'].endswith(f)]
            assert len(vals)==1 and vals[0]['frame']==20 and vals[0]['step']=='PT_BALANCE'
        put(k+'/'+f,file)
        audit['screens'][k+'/'+f]=digest(file)
    audit['cases'][k]=dict(odb_sha256=digest(d/'run.odb'),inp_sha256=sha(new),prestress_MPa=sigma,
       increments=20,preprocessing_warnings=8,analysis_warnings=0,errors=0,max_COPEN_mm=gaps.max(),
       peak_node=int(ids[gaps.argmax()]),steel_VM_MPa=float(row['steel_mises_MPa']),
       concrete_principal_MPa=float(row['concrete_maxPrincipal_MPa']),flange_PEEQ=float(row['flange_peeq']),
       residual_N=force.sum()+float(t['tendon_RF2_N']),first_row_pct=float(row['first_row_share_pct']))
pairs=rd(s/'paired_end.csv')
assert [int(r['node']) for r in pairs]==list(range(1297,2593))
common=[r for r in pairs if r['normal_common']=='True']
assert len(common)==1176 and any(r['node']=='2399' for r in common)
for i,k in enumerate(keys):
    assert np.allclose(snapshots[k],np.array([float(z['COPEN_'+k]) for z in pairs]),rtol=1e-9,atol=1e-6)
    close(max(float(x['normal_'+k]) for x in common),final[i]['common_normal_max_mm'])
    close(max(float(x['COPEN_'+k]) for x in common),final[i]['max_mm'])
coeff={}
for r in rd(s/'sensitivity.csv'):
    m=r['metric']
    lo,z,hi=[float(xx[m]) for xx in final]
    for a,c in zip(['low','reference','high'],[lo,z,hi]):
        close(r[a],c)
    coeff[m]=(hi-lo)/(.02*z)
    close(r['S'],coeff[m],2.e-6)
    close(r['high_percent'],100*(hi/z-1),2.e-6)
assert len(coeff)==14
audit.update(normal_common=len(common),derivatives=coeff,frames=60,node_frame_checks=60*1296)
q=rd(b/'edge6'/'paired_nodes.csv')
assert len(q)==20*1296
joint=[r for r in q if r['frame']=='20' and r['four_normal_mm'] and r['six_normal_mm']]
assert len(joint)==1176
audit['four_six_common']={'count':len(joint)}
for u in ['four','six']:
    target=max(joint,key=lambda r:float(r[u+'_mm']))
    assert target['node']=='2399'
    audit['four_six_common'][u+'_mm']=float(target[u+'_mm'])
    audit['four_six_common'][u+'_geometric_normal_mm']=float(target[u+'_normal_mm'])
audit['four_six_common']['max_normal_delta_mm']=max(abs(float(r['four_normal_mm'])-float(r['six_normal_mm'])) for r in joint)
temp={r['case']:bool(r['normal_mm']) for r in rd(b/'results/nodes.csv') if r['node']=='2399' and r['frame']=='20'}
assert temp==dict(finite=True,finite_elastic=False,elastic=False,original=False)
audit['node2399_normal_available']=temp
for nm in ['inputs.json','study.py','projection.py','build.py','extract.py','transfer.py','native.py','section.py','reference_run.txt','reference_check.txt','prestress_end.csv','paired_end.csv','support_rows.csv','prestress_histories.csv','sensitivity.csv','tied_reference.csv','source_sha256.json','weights.csv']:
    put(nm,s/nm)
dest=outdir/'prestress112_verified.zip'
if dest.exists():
    raise SystemExit('Change the output directory to preserve the existing archive.')
with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    orig=[];names=[]
    for name,v in sorted(store.items()):
        body=v.read_bytes()
        orig.append(sha(body)+'  '+name)
        if name.endswith(('.dat','.msg','.log')):
            body=re.sub(rb'(?i)\bDESKTOP-[A-Z0-9]+\b',b'[HOST]',body)
        z.writestr(name,body)
        names.append(sha(body)+'  '+name)
    z.writestr('source-hashes.txt','\n'.join(orig)+'\n')
    z.writestr('sha256.txt','\n'.join(names)+'\n')
    z.writestr('archive_note.txt','Job log copies omit the host name. No input, response table, native image or original file was edited. ODB and preceding NPZ frames remain on D drive.')
with zipfile.ZipFile(dest) as z:
    assert z.testzip()==None
    for line in z.read('sha256.txt').decode().splitlines():
        assert sha(z.read(line[66:]))==line[:64]
    audit.update(archive_sha256=digest(dest),zip_entries=len(z.namelist()))
(outdir/'prestress112_verified.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
print(audit['archive_sha256'],dest.stat().st_size,audit['four_six_common'])
