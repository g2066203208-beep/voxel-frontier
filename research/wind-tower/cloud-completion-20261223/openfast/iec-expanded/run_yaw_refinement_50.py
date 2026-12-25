"""Only nine supplementary 50 m/s fixed-yaw cases. Reuse exact original field."""
from pathlib import Path as P
import csv, json, hashlib, struct, re, zipfile, sys, os
import numpy as np
prepared,method,data,out,reuse,oldroot,code=map(lambda s:P(s).resolve(),sys.argv[1:8])
seed=int(sys.argv[8]); assert seed in (1,2,3)
sys.path.insert(0,str(code))
import run_batch_shard as batch
oldhash={1:'c3202535d3dd36f764b178368e95139beeb20d72f140ddd81aaca6c2a9ca6222',2:'a7db37c7592d5525136a450f84814b8a360b747dcb949db552be17fe98f6d172',3:'30561089ca71f7f62f2a5745fb06a0906816b23f6fc6670dafa7e76fb1614b88'}
bundlehash={1:'781c0e73371b1771a4b8424b4c9c78ee6f79d3326c95727a15b9cddeaa79eeac',2:'073a314f510bc379779e678ea86b7c94546810f12bfdbb99bcfdd242c92caddf',3:'89baecc5692ba970f824e5247112a6a18583ffce4a0228408de0b452bae9d32e'}
prefix=f'U50_1EWM50_S{seed:02d}'
neg=next(oldroot.rglob(prefix+'_YM8.zip'));assert batch.sha(neg)==bundlehash[seed]
with zipfile.ZipFile(neg) as z:
    original_ed=z.read('native/case/DTU_10MW_RWT_ElastoDyn.dat').decode()
    original_log=z.read('native/openfast.log')
    prior=json.loads(z.read('report.json'))
assert prior['BTS_preflight']['bts_sha256']==oldhash[seed]
original_make=batch.make_parked_field
def restore_field(*args):
    bts,pre=original_make(*args)
    if batch.sha(bts)!=oldhash[seed]:
        # TurbSim BTS header records date/time; recover only the original header
        # string from the original OpenFAST log, then require complete byte identity.
        raw=bts.read_bytes(); n=struct.unpack_from('<i',raw,66)[0]
        assert 0<n<1000, n
        fresh=raw[70:70+n]
        print('Generated BTS metadata:',fresh,flush=True)
        # Rebuild the COMPLETE metadata string, not the substring starting at
        # TurbSim.  Preserve the exact newly generated version/prefix, and
        # recover the old date/time from the original archived solver output.
        stamp=rb'\d{1,2}-[A-Za-z]{3}-\d{4}\s+at\s+\d{2}:\d{2}:\d{2}'
        m_fresh=re.search(stamp,fresh)
        assert m_fresh, fresh
        flat=re.sub(rb'\s+',b' ',original_log)
        candidates=[]
        for m in re.finditer(stamp,flat):
            date=re.sub(rb'\s+',b' ',m.group())
            candidates.append(fresh[:m_fresh.start()]+date+fresh[m_fresh.end():])
            # Fortran may blank-pad the single-digit day.
            if re.match(rb'\d-',date):
                for pad in (b'0',b' '):
                    candidates.append(fresh[:m_fresh.start()]+pad+date+fresh[m_fresh.end():])
        print('Archived timestamp candidates:',len(set(candidates)),flush=True)
        found=None
        for x in dict.fromkeys(candidates):
            candidate=raw[:66]+struct.pack('<i',len(x))+x+raw[70+n:]
            if hashlib.sha256(candidate).hexdigest()==oldhash[seed]:
                found=candidate;break
        assert found is not None, 'HOLD: regenerated field does not match original entire BTS; no mixed-field comparison'
        bts.write_bytes(found)
        pre['bts_sha256']=oldhash[seed]
        pre['field_origin']='reconstructed exact original BTS bytes including archived timestamp; SHA matches'
        batch.dump(bts.parent/'BTS_preflight.json',pre)
    assert batch.sha(bts)==pre['bts_sha256']==oldhash[seed]
    assert pre['research_preflight_pass']
    print('Original field recovered exactly:',seed,flush=True)
    return bts,pre
batch.make_parked_field=restore_field
original_prep=batch.parked_prep
def prep(case,data,row,bts):
    identity=original_prep(case,data,row,bts)
    for k,v in prior['actual_modified_inputs'].items():
        if not k.endswith('ElastoDyn.dat'):assert identity[k]==v,(k,identity[k],v)
    def no_yaw(t):
        return re.sub(r'(?m)^\s*[-+0-9.eE]+(?=\s+NacYaw\b)','<yaw>',t.replace('\r\n','\n'))
    assert no_yaw((case/'DTU_10MW_RWT_ElastoDyn.dat').read_text())==no_yaw(original_ed),'unexpected changes beyond NacYaw'
    return identity
batch.parked_prep=prep
matrix=prepared/'candidate_matrix.csv'
with matrix.open(encoding='utf-8',newline='') as f:
    reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
src=next(r for r in rows if r['id']==prefix+'_YM8')
assert src['field_id']==prefix and src['speed_mps']=='50' and src['yaw_deg']=='-8'
ids=[]
for yaw,tag in [(-4,'YM4'),(0,'Y0'),(4,'YP4')]:
    r=dict(src,id=prefix+'_'+tag,yaw_deg=str(yaw));ids.append(r['id']);rows.append(r)
with matrix.open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
batch.run(prepared,method,data,out,ids,reuse)
# Compute comparable actual output summaries, including reused endpoints.
def stats(raw,cid,yaw,bts):
    lines=raw.decode(errors='strict').splitlines()
    i=next(i for i,l in enumerate(lines) if l.split()[:1]==['Time'])
    names=lines[i].split(); units=lines[i+1].split()
    a=np.loadtxt(lines[i+2:]);assert a.shape==(12001,len(names)) and np.isfinite(a).all()
    assert np.max(abs(a[:,0]-(100+np.arange(12001)*.05)))<1e-7
    for k,v in [('NacYaw',yaw),('Azimuth',30),('RotSpeed',0),('BldPitch1',90),('BldPitch2',90),('BldPitch3',90)]:
        assert np.max(abs(a[:,names.index(k)]-v))<.05
    picked=['RtAero'+k+j+'i' for k in 'FM' for j in 'xyz']+['TwrBsMxt','TwrBsMyt','TwrBsFxt','TwrBsFyt','YawBrTDxt','YawBrTDyt']
    output=[]
    def add(k,x,u):
        ix=int(np.argmax(abs(x))); output.append(dict(seed_index=seed,case_id=cid,yaw_deg=yaw,channel=k,unit=u,mean=float(x.mean()),std=float(x.std(ddof=1)),peak_abs=float(abs(x[ix])),peak_time_s=float(a[ix,0]),bts_sha256=bts))
    for k in picked:
        if k in names:add(k,a[:-1,names.index(k)],units[names.index(k)])
    for k,x,y in [('base_moment_h','TwrBsMxt','TwrBsMyt'),('base_force_h','TwrBsFxt','TwrBsFyt'),('tower_top_H','YawBrTDxt','YawBrTDyt')]:
        if x in names and y in names:add(k,np.hypot(a[:-1,names.index(x)],a[:-1,names.index(y)]),units[names.index(x)])
    return output
metrics=[]
with zipfile.ZipFile(neg) as z:metrics.extend(stats(z.read('native/case/DTU_10MW_RWT.out'),prefix+'_YM8',-8,oldhash[seed]))
if seed==1:
    plus=next((reuse/'evidence').rglob('EWM_50_native_and_tower_evidence.zip'))
    rep=json.loads((reuse/'evidence'/'EWM_50_report.json').read_text())
    assert batch.sha(plus)==rep['native_and_tower_evidence_zip_sha256']
    assert rep['wind_field']['bts_sha256_before_openfast']==oldhash[seed]
    nativepath='native/DTU_10MW_RWT.out'
else:
    plus=next(oldroot.rglob(prefix+'_YP8.zip'));nativepath='native/case/DTU_10MW_RWT.out'
with zipfile.ZipFile(plus) as z:
    if seed!=1:
        rep=json.loads(z.read('report.json')); assert rep['BTS_preflight']['bts_sha256']==oldhash[seed]
    metrics.extend(stats(z.read(nativepath),prefix+'_YP8',8,oldhash[seed]))
receipt=[]
for cid,yaw in zip(ids,[-4,0,4]):
    r=json.loads((out/'receipts'/(cid+'.json')).read_text());receipt.append(r)
    if r['state']=='VERIFIED_TRANSFER':
        assert r['transfer']['bts_sha256']==oldhash[seed]
        p=out/'bundles'/(cid+'.zip');assert batch.sha(p)==r['bundle_sha256']
        with zipfile.ZipFile(p) as z:metrics.extend(stats(z.read('native/case/DTU_10MW_RWT.out'),cid,yaw,oldhash[seed]))
with (out/'receipts'/'five_angle_metrics.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
batch.dump(out/'receipts'/'completion.json',dict(seed_index=seed,old_field_sha256=oldhash[seed],new_cases=ids,states={r['case_id']:r['state'] for r in receipt},verified_count=sum(r['state']=='VERIFIED_TRANSFER' for r in receipt),scope='Only fixed-yaw OpenFAST; no Abaqus; direct rotor loads and rotor-driven tower response.'))
assert all(r['state']=='VERIFIED_TRANSFER' for r in receipt),[(r['case_id'],r['state']) for r in receipt]
