"""From the finished case directory: abaqus python ../read_light.py
Only opens a verified native ODB in read-only mode. No job submission.
Keep the original full static fields and the 48 dynamic monitor IPs shared with
the reference. No dynamic flange envelope, CUT125 force or moment can be
inferred from this output set. Support moments use nodal RF only.
"""
import os,sys
sys.dont_write_bytecode=True
from pathlib import Path
batch_dir=Path(__file__).resolve().parent
sys.path.insert(0,str(batch_dir.parent/'readback'))
from joint_common import *
from plate_fields import Plate
from odbAccess import openOdb
src=P.cwd().resolve()
assert src.parent==batch_dir and batch_dir.parent==root and batch_dir.name=='localE_20261228'
assert re.fullmatch(r'(ES01|EC31)_(99|101)',src.name),src
manifest=j(batch_dir/'inputs.json')
unit,=[v for v in manifest['jobs'] if v['job']==src.name]
receipt=j(src/'verified_solve.json')
assert receipt['case']==src.name and receipt['status']=='native Abaqus/Standard complete'
assert receipt['errors']==receipt['warnings_during_analysis']==0
assert receipt['input_sha256'].lower()==unit['sha256']
assert unit['reverted_sha256']==manifest['reference_sha256']==fsha(ref/'run.inp')
assert (src/'run.odb').resolve().parent==src and not (src/'run.odb').is_symlink()
out=src/'out'
if not out.exists():out.mkdir()
assert out.resolve().parent==src and not out.is_symlink()
for n in ('initial.npz','local.npz','readback.json','frames.csv','envelope.csv'):
    check_file(out/n)
check_reference()
source=src/'run.odb'
assert not (src/'run.lck').exists()
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (src/'run.sta').read_text(errors='replace')
before=(source.stat().st_size,source.stat().st_mtime_ns)
deckhash=fsha(src/'run.inp')
assert deckhash==unit['sha256']
assert before[0]==receipt['size']
odbhash=fsha(source)
assert odbhash==receipt['odb_sha256'].lower()
old_data=np.load(ref/'C48/initial.npz',allow_pickle=False)
db=openOdb(path=str(source),readOnly=True)
full={};q={};data={};missing={};loc={}
try:
    check_rings(db)
    st=db.steps['WE_114_D05']
    assert len(st.frames)==541
    def save_mesh(k,part,ecount,etype):
        obj=db.rootAssembly.instances[inst(part)]
        el=sorted(obj.elements,key=lambda e:e.label)
        nodes=sorted(obj.nodes,key=lambda n:n.label)
        assert all(e.type==etype for e in el)
        assert len(el)==ecount and np.array_equal([e.label for e in el],np.arange(1,ecount+1))
        assert np.array_equal([v.label for v in nodes],np.arange(1,len(nodes)+1))
        nk='plate_xyz' if k=='plate' else k+'_nodes'
        data[nk]=np.array([n.coordinates for n in nodes])
        data[k+'_conn']=np.array([list(e.connectivity) for e in el])
        for tag in [nk,k+'_conn']:
            if tag in old_data.files:assert np.array_equal(data[tag],old_data[tag]),tag
    save_mesh('plate',plate,13824,'C3D8I')
    save_mesh('steel',ss,192,'C3D8I')
    save_mesh('concrete',cc,384,'C3D8R')
    data['freq']=np.asarray([float(f.frequency)for f in db.steps['MODAL_30'].frames if f.mode>0])
    assert data['freq'].shape==(30,) and np.all(data['freq']>0)
    for step in ['PT_BALANCE','Gravity']:
        f=db.steps[step].frames[-1]
        assert abs(f.frameValue-1.)<1e-6
        d=field(f,'S',parts)
        for p in parts:data[step+'_'+p]=d[p]
        for key,regions in [('PEEQ',[plate,cc,ss]),('DAMAGET',[cc]),('DAMAGEC',[cc])]:
            available={bl.instance.name for bl in f.fieldOutputs[key].bulkDataBlocks if bl.instance} if key in f.fieldOutputs else set()
            select=[p for p in regions if inst(p) in available]
            miss=[p for p in regions if p not in select]
            assert all(p==cc for p in miss),(step,key,miss)
            if miss:missing[step+'_'+key]=miss
            if select:
                for p,a in field(f,key,select).items():data[step+'_'+key+'_'+p]=a
        data[step+'_plate_U']=read_field(f,'U',{inst(plate)},'node')[inst(plate)][1]
        data[step+'_RF'],data[step+'_support_M_Nm'],data[step+'_RF_by_node_N']=supports(f)
        print(step,'PT_MN',d[pt].sum()*1.12e-9,'PEEQ',data[step+'_PEEQ_'+plate].max(),flush=True)
    h=st.historyRegions['Node ASSEMBLY.1'].historyOutputs
    sig=[np.asarray(h[k].data,float)for k in ['U1','U3','A1','A3']]
    assert all(a.shape==(27000,2) and np.max(abs(a[:,0]-trna))<1.e-5 for a in sig)
    data['response']=np.column_stack([a[:,1]for a in sig])
    names=[];hs=[]
    for key in sorted(st.historyRegions.keys()):
        h=st.historyRegions[key].historyOutputs
        keys=['S'+k for k in ('11','22','33','12','13','23')]
        if not all(z in h for z in keys):continue
        a=np.asarray([h[z].data for z in keys],float)
        assert a.shape==(6,2701,2) and np.max(abs(a[:,:,0]-thist))<1e-5
        names.append(key);hs.append(a[:,:,1].T)
    assert np.array_equal(names,old_data['names'])
    data.update(hist=np.asarray(hs),names=np.asarray(names))
    e,pip=ids48(names).T
    monitor_ids=np.column_stack([e,pip])+1
    assert len(set(e))==6 and np.all((pip>=0)&(pip<8))
    pg=Plate(data)
    n_zone={zone:int(mask[e,pip].sum()) for zone,mask in pg.masks.items()}
    assert n_zone=={'inner':32,'outer':16},n_zone
    full['plate_monitor_dS_Pa']=np.empty((541,48,6),'f4')
    for part in (cc,ss,pt):
        for v in ('S','E'):full[part+'_d'+v]=np.empty((541,)+d[part].shape,'f4')
    ii=np.r_[np.arange(0,2700,5),2700]
    maxgap=0.
    for i,f in enumerate(st.frames):
        assert abs(f.frameValue-tfield[i])<1e-5
        stress=field(f,'S',[cc,ss,pt])
        strain=field(f,'E',[cc,ss,pt])
        for part in (cc,ss,pt):
            full[part+'_dS'][i]=stress[part]
            full[part+'_dE'][i]=strain[part]
        # Bulk data order is not history region order; match both element and IP.
        idx,sval=read_field(f,'S',{inst(plate)},'element')[inst(plate)]
        assert idx.shape==(48,2) and sval.shape==(48,6),(i,idx.shape,sval.shape)
        lookup={tuple(pair):k for k,pair in enumerate(idx)}
        take=[lookup[tuple(pair)] for pair in monitor_ids]
        assert len(set(take))==48 and np.array_equal(idx[take],monitor_ids)
        sampled=sval[take]
        full['plate_monitor_dS_Pa'][i]=sampled
        gap=float(abs(sampled-data['hist'][:,ii[i],:]).max())
        maxgap=max(maxgap,gap)
        assert gap==0.,(i,gap)
        vals=joint(f)
        cap=ring_names[-1]
        accel=read_field(f,'A',{ring_instance(cap)},'node')
        vals[cap+'_A']=at_nodes(accel,ring_instance(cap),g[cap+'_ids'])
        vals['RF'],vals['base_M_Nm'],vals['RF_by_node_N']=supports(f)
        collect(q,vals)
        if i%100==0:print('matched frame',i,'plate IP',len(sampled),flush=True)
finally:
    db.close()
    old_data.close()
assert before==(source.stat().st_size,source.stat().st_mtime_ns)
assert not (src/'run.lck').exists()
full.update(checked(q))
assert 'M125_MNm' not in full and 'N125_MN' not in full
assert full['RF_by_node_N'].shape==(541,180,3) and full['kappa'].shape==(541,2)
assert full['ring'].shape==(541,3)
assert full['plate_monitor_dS_Pa'].shape==(541,48,6)
assert np.array_equal(full['plate_monitor_dS_Pa'],data['hist'][:,ii,:].transpose(1,0,2))
assert all(np.all(np.isfinite(v)) for tag,v in data.items() if tag!='names')
assert all(np.isfinite(v).all() for v in full.values())
full['t']=tfield
full['t_history']=thist
full['t_RNA']=trna
from joint_metrics import metrics,save_rows
envelope,ts,selected=metrics(src.name,data,full,pg)
assert len(ts)==421 and 'K_norm_1pm' in envelope and 'support_M_norm_MNm' in envelope
assert not any('field_total_VM' in k or 'M125' in k for k in envelope)
for file,content in [('initial.npz',data),('local.npz',full)]:
    with (out/file).open('xb') as stream:np.savez_compressed(stream,**content)
save_rows(out/'envelope.csv',list(envelope.values()))
save_rows(out/'frames.csv',ts)
report=dict(job=src.name,source=str(source),run_inp_sha256=deckhash,source_size=before[0],
            step='WE_114_D05',frames=541,common_field_frames=421,common_history_samples=2101,
            common_RNA_samples=21000,all_monitors=len(names),stress_overlap_values=int(541*48*6),
            stress_overlap_max_abs_diff_Pa=maxgap,unavailable_field_instances=missing,
            initial_sha256=fsha(out/'initial.npz'),local_sha256=fsha(out/'local.npz'),
            source_sha256=odbhash,parameter=unit['parameter'],E_Pa=unit['E_Pa'],
            rings=ring_names,mode_count=len(data['freq']),flange_points=len(names),
            initial_flange_points=13824*8,dynamic_flange_points_by_zone=n_zone,
            dynamic_flange_ip_ids=monitor_ids.tolist(),dynamic_flange_full_field=False,
            dynamic_cut125_available=False,unavailable_dynamic=['M125_MNm','N125_MN','flange_full_field'],
            support_nodes=180,rotation_span_m=14.3,ring_heights_m=[109.2,123.5,158.],
            frames_sha256=fsha(out/'frames.csv'),envelope_sha256=fsha(out/'envelope.csv'),
            signed_tensor_components=['11','22','33','12','13','23'],
            field_time_bounds_s=[30.,134.995],all_ring_node_counts=[48,24,24])
with (out/'readback.json').open('x',encoding='utf-8') as stream:
    json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False)
print('READ_OK',src.name,len(ts),len(envelope),flush=True)
