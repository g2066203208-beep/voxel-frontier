"""Abaqus 2025 Python read-only, after both rated cases in a job have completed."""
import sys,os,json,re,csv,hashlib
from pathlib import Path as P
import numpy as np
from odbAccess import openOdb
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'solve'))
from extract import fields,F,save,site,vm,report,keys
def prior(wd):
    m=json.loads((wd/'model.json').read_bytes())
    if 'split_F11' not in m:return None
    ref=m['split_F11'];prev=wd/'savedF'
    for ext,key in [('inp','input'),('odb','odb'),('sta','sta')]:
        with (prev/('cont.'+ext)).open('rb') as fp:
            hh=hashlib.sha256()
            for b in iter(lambda:fp.read(2**20),b''):hh.update(b)
            assert hh.hexdigest()==ref[key+'_sha256']
    st=(prev/'cont.sta').read_text()
    assert 'THE ANALYSIS HAS NOT BEEN COMPLETED' in st and re.search(r'^\s*4\s+55799\s',st,re.M)
    return prev/'cont.odb'
def audit(wd,post):
    src=prior(wd)
    if not src:return
    db=openOdb(path=str(src),readOnly=True);step=db.steps['F11']
    assert len(db.steps['C11'].frames)==0 and len(step.frames)==280
    assert abs(step.frames[-1].frameValue-278.995)<.0001
    from collections import Counter
    counts=Counter()
    for reg in step.historyRegions.values():
        for nm,output in reg.historyOutputs.items():
            h=np.asarray(output.data)
            assert np.isfinite(h).all() and abs(h[-1,0]-278.995)<.0001 and h[0,0]==0 and np.all(np.diff(h[:,0])>0)
            counts[nm+'_'+str(len(h))]+=1
    expected={nm+'_55800':1 for nm in ('U1','U3','A1','A3')}
    expected.update({nm+'_11161':312 for nm in ('A1','A3')})
    expected.update({nm+'_5581':48 for nm in keys})
    assert counts==expected
    info=dict(case='F11',step=4,job_completed=False,following_step_frames=0,n_frames=len(step.frames),
              last_time=step.frames[-1].frameValue,n_finite_history_series=dict(counts),odb_sha256=json.loads((wd/'model.json').read_bytes())['split_F11']['odb_sha256'])
    (post/'savedF_check.json').write_text(json.dumps(info,indent=2))
    db.close()
    print(info,flush=True)
def rings(wd,post):
    m=json.loads((wd/'model.json').read_bytes())
    db=openOdb(path=str(wd/'cont.odb'),readOnly=True)
    src=prior(wd)
    old=openOdb(path=str(src),readOnly=True) if src else None
    for name in ['C11','F11']:
        active=old if name=='F11' and old is not None else db
        sets=active.rootAssembly.nodeSets
        st=active.steps[name]
        out=[];geo=[];stats=[]
        for ring in m['rings']:
            nodes=sets[ring].nodes[0]
            acc=[];pos=[]
            inst=sets[ring].instanceNames[0]
            for node in nodes:
                hx=st.historyRegions['Node '+inst+'.'+str(node.label)].historyOutputs
                rows=np.array([hx[k].data for k in ['A1','A3']],dtype=float)
                if not acc:ts=rows[0,:,0]
                assert abs(rows[:,:,0]-ts[None,:]).max()<.0001
                acc.append(rows[:,:,1].T);pos.append(node.coordinates)
            acc=np.array(acc);pos=np.array(pos)
            assert len(acc)in (24,48) and np.ptp(pos[:,1])<.001 and max(abs(pos.mean(0)[[0,2]]))<.001
            assert abs(ts[-1]-278.995)<.0001 and max(abs(ts[:-1]-.025*np.arange(len(ts)-1)))<.0001
            avg=acc.mean(axis=0)
            out.append(avg);geo.append(float(pos[:,1].mean()))
            stats.append(dict(name=ring,instance=inst,points=len(pos),height_m=geo[-1],max_xy_centroid_m=float(max(abs(pos.mean(0)[[0,2]]))),n=len(ts)))
        np.savez_compressed(str(post/(name+'_rings.npz')),t=ts,h=np.asarray(geo),rel=np.asarray(out))
        (post/(name+'_geometry.json')).write_text(json.dumps(stats,indent=2))
        print(name,geo,flush=True)
    if old is not None:old.close()
    db.close()
def check(wd,post):
    m=json.loads((wd/'model.json').read_bytes());k=float(m['ratio'])
    base=wd.parent/m['standalone_parent']
    db=openOdb(path=str(wd/'cont.odb'),readOnly=True)
    old=openOdb(path=str(base/'cont.odb'),readOnly=True)
    src=prior(wd)
    fdb=openOdb(path=str(src),readOnly=True) if src else db
    c=db.steps['C11'];f=fdb.steps['F11'];e=old.steps['E07']
    assert len(c.frames)==len(f.frames)==280 and len(e.frames)==250
    g=np.load(str(post/'gravity.npz'));s0=g[F]
    radius=np.hypot(g['xyz'][:,0],g['xyz'][:,2]);outer=np.where(radius>=2.35)[0]
    rows=[];order={};sensitivity=[]
    with (here.parent/'resultsA/100_intensity.csv').open() as fp:
        ratios={q['scenario']:float(q['relative_scale']) for q in csv.DictReader(fp) if q['wind_id']=='00'}
    assert abs(ratios['I7F']-k)<1.e-10 and ratios['I7R']==1. and len(ratios)==5
    for step in [c,f,e]:
        names=list(step.frames[-1].fieldOutputs['S'].componentLabels)
        assert names==keys
        order[step.name]=names
    for i in range(250):
        cc=c.frames[i+30];ff=f.frames[i+30];ee=e.frames[i]
        assert abs(cc.frameValue-ff.frameValue)<1.e-5 and abs(cc.frameValue-30-ee.frameValue)<.0001
        x,y,z=fields(cc)[F],fields(ff)[F],fields(ee)[F]
        e1=(x-y)/(1.-k)
        w=(y-k*x)/(1.-k)
        v=vm(s0+w);j=int(v.argmax())
        for label,beta in ratios.items():
            pred=vm(s0+w+beta*z)
            stress=vm(s0+x) if label=='I7R' else vm(s0+y) if label=='I7F' else pred
            ii=int(stress.argmax())
            sensitivity.append(dict(scenario=label,ratio=beta,t_s=cc.frameValue,phase_s=ee.frameValue,
                source='actual_combination' if label in ('I7R','I7F') else 'linear_reconstruction',
                plate_MPa=stress[ii],site=site(ii),outer_MPa=max(stress[outer]),
                direct_residual_MPa=max(abs(pred-stress)) if label in ('I7R','I7F') else ''))
        rows.append(dict(t_s=cc.frameValue,phase=ee.frameValue,wind_MPa=v[j],wind_ip=site(j),wind_outer_MPa=max(v[outer]),
          eq_max_component_err_MPa=np.max(np.abs(e1-z)),eq_component_max_MPa=np.max(np.abs(z)),
          freq_from_rare_MPa_maxdiff=np.max(abs(vm(s0+y)-vm(s0+x-(1-k)*z))),
          **{keys[l]:q for l,q in enumerate(s0[j]+w[j])}))
    save(post/'wind_check.csv',rows)
    save(post/'intensity11.csv',sensitivity)
    (post/'order.json').write_text(json.dumps(order))
    print('E verification',max(r['eq_max_component_err_MPa']for r in rows),flush=True)
    if src:fdb.close()
    db.close();old.close()
if __name__=='__main__':
    wd=P(sys.argv[1]);post=wd/'post'
    post.mkdir(exist_ok=True)
    if 'audit' in sys.argv:
        audit(wd,post)
        sys.exit(0)
    if prior(wd) is not None:assert (post/'savedF_check.json').exists()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in (wd/'cont.sta').read_text()
    if 'extract' in sys.argv:report(wd,post,False,False,prior(wd))
    if 'rings' in sys.argv:rings(wd,post)
    if 'check' in sys.argv:check(wd,post)
    if (post/'wind_check.csv').exists()and(post/'F11_rings.npz').exists():(post/'finished.json').write_text('{"signed_check":true}')
