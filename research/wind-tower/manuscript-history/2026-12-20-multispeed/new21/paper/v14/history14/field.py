"""Abaqus 2025 Python. Only openOdb(readOnly=True). No analysis submission.
Compare EQ07-delayed responses over quake time 0..228 s at 229 integer times.
"""
from pathlib import Path as P
import os,sys,hashlib,json,csv
import numpy as np
from odbAccess import openOdb
dest=P(__file__).resolve().parent
n=dest.parents[2]
sys.path.insert(0,str(n/'solve'))
from extract import F,fields,loc,site,save
root=P(sys.argv[1]).resolve()
mm=int(sys.argv[2]);assert mm in (100,120)
def read(p):return json.loads(p.read_bytes())
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def folder(group):return root/(group+('120' if mm==120 else ''))
log={'checked':{},'cases':{}}
def verify(file,group,kind):
    manifest=n/'native'/(group+str(mm))/(kind+'.json')
    h=hashlib.sha256()
    with file.open('rb') as fp:
        for block in iter(lambda:fp.read(4194304),b''):h.update(block)
    assert h.hexdigest()==read(manifest)['contents_sha256'][file.name],(group,kind)
    log['checked'][group+str(mm)+'/'+kind+'/'+file.name]=h.hexdigest()
def db(group,prev=False):
    f=folder(group)/('savedF' if prev else '')/'cont.odb'
    verify(f,group,'incomplete_job_F11' if prev else 'dynamic')
    o=openOdb(path=str(f),readOnly=True)
    assert np.max(abs(loc(o.rootAssembly.instances[F])-xyz))<1.e-6
    return o
def mp(frame,t):
    assert abs(float(frame.frameValue)-t)<2.e-5
    assert tuple(frame.fieldOutputs['S'].componentLabels)==('S11','S22','S33','S12','S13','S23')
    return np.ascontiguousarray(fields(frame)[F].T)
def vm(s):
    a,b,c,x,y,z=s
    # 3 J2 in MPa^2
    return .5*((a-b)**2+(a-c)**2+(b-c)**2)+3*(x*x+y*y+z*z)
def area(out,vals,label,ix):
    j=int(np.argmax(vals)) if ix is None else int(ix[np.argmax(vals[ix])])
    out[label+'_MPa']=float(np.sqrt(vals[j]));out[label+'_site']=site(j)
def check_data(g):
    file=folder(g)/'post'/'gravity.npz'
    verify(file,g,'history')
    with np.load(str(file)) as z:return np.ascontiguousarray(z[F].T),z['xyz']
s0,xyz=check_data('A')
r=np.hypot(xyz[:,0],xyz[:,2])
outer=np.flatnonzero(r>=2.35)
assert s0.shape==(6,55296) and len(outer)==10368
probe=np.array([(int(j)-1)*8+k for j in (4849,4992,6082,6114,6546,6756) for k in range(8)])
coarse=rows(n/'rated/results/five_speed.csv')
output=[]
o=db('A')
s=o.steps['E07']
assert len(s.frames)==250
e=np.empty((249,6,55296),dtype='float64')
for j in range(249):
    e[j]=mp(s.frames[j],j)
o.close()
print('read E07',mm,flush=True)
for group,tags in [('B',['24','15']),('A',['09','19']),('R',['11'])]:
    x,y=check_data(group)
    assert np.max(abs(s0-x))<1e-6 and np.max(abs(y-xyz))<1e-6
    o=db(group)
    prior=db(group,True) if group=='R' and mm==100 else None
    for tag in tags:
        case='C'+tag
        wind='W'+tag
        ct=o.steps[case]
        if tag=='11':
            k=read(n/'rated'/(str(mm)+'_model.json'))['ratio']
            wt=(prior if prior is not None else o).steps['F11']
            controls=rows(n/'rated/results'/(str(mm)+'_C11_frames.csv'))
        else:
            wt=o.steps[wind]
            controls=rows(n/('results'+group)/(str(mm)+'_'+case+'_fields.csv'))
        assert len(ct.frames)==len(wt.frames)==len(controls)==280
        miss=0.;parts=0.;fielddiff=0.
        start=len(output)
        for j in range(249):
            time=30+j
            w=mp(wt.frames[time],time)
            c=mp(ct.frames[time],time)
            if tag=='11':w=(w-k*c)/(1.-k)
            parts=max(parts,float(np.max(abs(w+e[j]-c))))
            base=s0+w
            ref=controls[time]
            assert abs(float(ref['t_s'])-time)<2e-5
            pred=vm(base+e[j])
            miss=max(miss,abs(float(np.sqrt(np.max(pred)))-float(ref['plate_MPa'])),abs(float(np.sqrt(np.max(pred[outer])))-float(ref['outer_MPa'])))
            fielddiff=max(fielddiff,float(np.max(abs(np.sqrt(pred)-np.sqrt(vm(s0+c))))))
            for delay in range(max(0,j-228),min(j,20)+1):
                rec=dict(mm=mm,case=case,onset_s=30+delay,quake_s=j-delay,wind_s=time)
                vals=vm(base+e[j-delay]) if delay else pred
                area(rec,vals,'plate',None);area(rec,vals,'outer',outer);area(rec,vals,'selected',probe)
                output.append(rec)
        local=output[start:]
        assert len(local)==21*229 and parts<5e-5 and fielddiff<6e-5 and miss<6e-5,(case,parts,fielddiff,miss)
        zero=[v for v in local if v['onset_s']==30]
        ref,=[v for v in coarse if int(v['mm'])==mm and v['case']==case]
        for key in ('plate','outer'):
            rec=max(zero,key=lambda q:q[key+'_MPa'])
            assert abs(rec[key+'_MPa']-float(ref[key+'_MPa']))<6.e-5 and rec['wind_s']==int(float(ref[key+'_t_s']))
        log['cases'][case]=dict(rows=len(local),max_component_error_MPa=parts,max_VM_error_MPa=fielddiff,max_envelope_error_MPa=miss)
        print('case',case,mm,log['cases'][case],flush=True)
    if prior is not None:prior.close()
    o.close()
assert len(output)==24045
save(dest/('field_'+str(mm)+'.csv'),output)
(dest/('odb_checks_'+str(mm)+'.json')).write_text(json.dumps(log,indent=2)+'\n')
