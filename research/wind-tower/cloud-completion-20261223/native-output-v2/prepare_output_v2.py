"""R52 output-only upgrade for the verified A100/IR120 modal-dynamic inputs.
No FE solve. Work on a new job directory. Source package prepare_native.py is required.
Use Python 3.11 and NumPy. Do not use python -O.
"""
from pathlib import Path as P
import argparse,csv,hashlib,importlib.util,io,json,re,shutil,sys,zipfile
import numpy as np
MODELS=('A100','IR120')
CORE_SHA={'A100':'f20dcb42a3be510861cdaf20bddf62463a7a1e973747c183c33974f0249ab2fa','IR120':'a7952e85687b741b6f73c54da90a0921cde559cf63605b0b72f59f336ca69e27'}
RINGS=['R46_%02d_%s'%(i,k) for i in range(1,37) for k in ('L','U')]
PARTS=['CSEG_%02d'%i for i in range(1,32)]+['FLANGE_SOLID']+['SSEG_%02d'%i for i in range(1,5)]+['PT_36X15P2']
SUPPORTS=['CSEG_01-1.FACE_BOTTOM','PT_36X15P2-1.SET_PT_BOTTOM_GEOM']
ELSETS=['SET_CSEG_ALL_ACTIVE','SET_SSEG_ALL_ACTIVE','FLANGE_SOLID-1.SET_ALL','PT_36X15P2-1.SET_PT_ALL_ELEMS']

def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):
    with P(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
    with P(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(p,rr):
    assert rr
    with P(p).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
def dump(p,x):P(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def checked_module(pkg):
    spec=importlib.util.spec_from_file_location('prior_prepare_native',pkg/'prepare_native.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def parse_cards(s):
    # Strip Abaqus comment lines; each yielded data record belongs to its keyword.
    head=None;body=[]
    for line in s.splitlines():
        t=line.strip()
        if not t or t.startswith('**'):continue
        if t.startswith('*'):
            if head is not None:yield head,body
            head=t;body=[]
        else:body.append(t)
    if head is not None:yield head,body

def args(h):
    fields=h[1:].split(',');d={}
    for x in fields[1:]:
        q=x.strip().split('=',1);d[q[0].upper()]=q[1].strip().upper() if len(q)==2 else True
    return fields[0].strip().upper(),d

def nums(lines,typ):return [[typ(v.strip()) for v in l.split(',') if v.strip()] for l in lines]
def setdata(lines,generate):
    rr=nums(lines,int)
    return np.array([v for q in rr for v in (range(q[0],q[1]+1,q[2] if len(q)>2 else 1) if generate else q)],int)

def mesh_data(core,model):
    raw=(core/(model+'_base.inp')).read_bytes();assert sha(raw)==CORE_SHA[model]
    s=raw.decode('ascii');parts={};instances={};rings={};assembly=False;part=None;instance=None;aset={}
    for head,body in parse_cards(s):
        k,a=args(head)
        if k=='PART':part=a['NAME'];parts[part]={'nodes':None,'elements':[],'nsets':{},'elsets':{},'material':None}
        elif k=='END PART':part=None
        elif k=='ASSEMBLY':assembly=True
        elif k=='END ASSEMBLY':assembly=False
        elif k=='INSTANCE':
            instance=a['NAME'];trans=nums(body,float);assert len(trans)<=1,(instance,'rotation not supported');instances[instance]=(a['PART'],np.array(trans[0] if trans else [0.,0.,0.]));assert instances[instance][1].shape==(3,)
        elif k=='END INSTANCE':instance=None
        elif part and part in PARTS:
            p=parts[part]
            if k=='NODE':p['nodes']=np.array(nums(body,float))
            elif k=='ELEMENT':p['elements'].append((a['TYPE'],np.array(nums(body,int))))
            elif k in ('NSET','ELSET'):
                name=a[k];p['nsets' if k=='NSET' else 'elsets'][name]=setdata(body,'GENERATE' in a)
            elif k=='SOLID SECTION':p['material']=a['MATERIAL'];p['section_data']=body
        elif assembly and k in ('NSET','ELSET') and 'INSTANCE' in a:
            n=a[k];inst=a['INSTANCE'];d=setdata(body,'GENERATE' in a)
            aset.setdefault((k,n),[]).append((inst,d))
    assert set(PARTS)<=set(parts) and len(instances)==38
    for name in RINGS:
        rr=aset['NSET',name];assert len(rr)==1
        inst,ids=rr[0];p,dx=instances[inst];n=parts[p]['nodes'];ix=np.searchsorted(n[:,0],ids)
        assert np.array_equal(n[ix,0],ids);coords=n[ix,1:]+dx
        assert np.ptp(coords[:,1])<1e-5 and len(ids)>=24
        rings[name]={'instance':inst,'ids':ids,'coords':coords}
    for p in PARTS:
        assert parts[p]['nodes'] is not None and len(parts[p]['elements'])==1
        n=parts[p]['nodes'];e=parts[p]['elements'][0][1];assert np.all(np.diff(n[:,0])>0) and np.all(np.diff(e[:,0])>0)
        assert set(e[:,1:].ravel())<=set(n[:,0].astype(int))
    for name,pp in [('SET_CSEG_ALL_ACTIVE',[x for x in PARTS if x.startswith('CSEG')]),('SET_SSEG_ALL_ACTIVE',[x for x in PARTS if x.startswith('SSEG')])]:
        found={i:set(v) for i,v in aset['ELSET',name]}
        assert set(found)=={p+'-1' for p in pp}
        for p in pp:assert found[p+'-1']==set(parts[p]['elements'][0][1][:,0])
    return parts,instances,rings,s

EDGES=((0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7))
CORNER=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)

def cut_polygon(xyz,y):
    pts=[]
    for a,b in EDGES:
        p,q=xyz[a],xyz[b];lo,hi=sorted([p[1],q[1]])
        if lo<y<hi:pts.append((p+(q-p)*(y-p[1])/(q[1]-p[1]))[[0,2]])
    assert 3<=len(pts)<=6,(len(pts),y,xyz)
    a=np.array(pts);center=a.mean(0);a=a[np.argsort(np.arctan2(a[:,1]-center[1],a[:,0]-center[0]))];b=np.roll(a,-1,axis=0)
    cross=a[:,0]*b[:,1]-b[:,0]*a[:,1];A=cross.sum()/2
    assert A>0
    c=((a+b)*cross[:,None]).sum(0)/(6*A)
    return A,c

def geometry(core,model,out):
    parts,inst,ring,s=mesh_data(core,model);out.mkdir(parents=True,exist_ok=False)
    arrays={};meta={'model':model,'core_sha256':CORE_SHA[model],'rings':{},'regions':{},'cuts':[],'supports':{},'scope':'Actual reference mesh, straight hex cuts using polygon area/centroid; solid stress averaged over integration points in each intersected element; PT force from axial stress and actual truss area/direction. Approximate reference section demand, not exact nonlinear balance.'}
    mesh=[];tp=parts['PT_36X15P2'];tn=tp['nodes'];te=tp['elements'][0][1];tpos=tn[np.searchsorted(tn[:,0],te[:,1:]),1:]+inst['PT_36X15P2-1'][1]
    area=float(tp['section_data'][0].split(',')[0]);assert abs(area-.00112)<1e-12 and len(te)==36
    for i,(n,r) in enumerate(ring.items()):
        arrays[n+'_ids']=r['ids'];arrays[n+'_xyz']=r['coords'];meta['rings'][n]={'instance':r['instance'],'count':len(r['ids']),'y_m':float(r['coords'][:,1].mean())}
    for j,ss in enumerate(SUPPORTS):
        p,n=ss.split('.');pn,dx=inst[p];ids=parts[pn]['nsets'][n];a=parts[pn]['nodes'];xyz=a[np.searchsorted(a[:,0],ids),1:]+dx
        arrays['SUP%d_ids'%j]=ids;arrays['SUP%d_xyz'%j]=xyz;meta['supports'][str(j)]={'instance':p,'count':len(ids)}
    # Construct actual section cuts, all axial layers; also assign IP coordinates for flange zoning.
    for p in PARTS:
        v=parts[p];typ,e=v['elements'][0];n=v['nodes'];xyz=n[:,1:]+inst[p+'-1'][1];connect=np.searchsorted(n[:,0],e[:,1:]);X=xyz[connect];ek=e[:,0]
        arrays[p+'_elements']=ek;meta['regions'][p]={'instance':p+'-1','type':typ,'elements':len(ek),'nodes':len(n),'material':v['material'],'ip_per_element':1 if typ in ('C3D8R','T3D2') else 8}
        mesh.append(dict(model=model,part=p,element_type=typ,nodes=len(n),elements=len(ek),material=v['material'],y_min_m=float(xyz[:,1].min()),y_max_m=float(xyz[:,1].max())))
        if p=='PT_36X15P2':continue
        if p=='FLANGE_SOLID':
            natural=CORNER[[0,1,3,2,4,5,7,6]]/np.sqrt(3.);weight=np.prod(1+natural[:,None,:]*CORNER[None,:,:],axis=2)/8
            ipxyz=np.einsum('in,end->eid',weight,X);arrays['FLANGE_IP_RADIUS']=np.hypot(ipxyz[:,:,0],ipxyz[:,:,2])
        yy=np.unique(xyz[:,1]);y0=X[:,:,1].min(1);y1=X[:,:,1].max(1)
        cut_heights=[112.0200001,112.0500001,112.0800001] if p=='FLANGE_SOLID' else [(a+b)/2 for a,b in zip(yy[:-1],yy[1:])]
        for hh in cut_heights:
            y=float(hh);hit=np.flatnonzero((y0<y)&(y1>y))
            if not len(hit):continue
            key='CUT%03d'%len(meta['cuts']);w=[cut_polygon(X[i],y) for i in hit];A=np.array([x[0] for x in w]);c=np.array([x[1] for x in w]);r=np.c_[c[:,0],np.zeros(len(c)),c[:,1]]
            arrays[key+'_element_ids']=ek[hit];arrays[key+'_area']=A;arrays[key+'_r']=r
            tt=np.flatnonzero((tpos[:,:,1].min(1)<y)&(tpos[:,:,1].max(1)>y));line=tpos[tt,1]-tpos[tt,0];u=line/np.linalg.norm(line,axis=1)[:,None];assert np.all(u[:,1]>0)
            pos=tpos[tt,0]+line*((y-tpos[tt,0,1])/line[:,1])[:,None];pos[:,1]=0
            arrays[key+'_pt_ids']=te[tt,0];arrays[key+'_pt_r']=pos;arrays[key+'_pt_dir_area']=area*u
            meta['cuts'].append(dict(key=key,part=p,height_m=y,solid_area_m2=float(A.sum()),solid_elements=len(A),PT_crossing=len(tt)))
    assert len(meta['rings'])==72 and len(meta['regions'])==37
    np.savez_compressed(out/'geometry.npz',**arrays);dump(out/'geometry.json',meta);table(out/'mesh_inventory.csv',mesh);table(out/'cut_inventory.csv',meta['cuts'])
    # Uniform unit traction self-test: area and moment are recovered from the actual polygons.
    with np.load(out/'geometry.npz',allow_pickle=False) as a:
        for r in meta['cuts']:
            k=r['key'];w=a[k+'_area'];xyz=a[k+'_r'];T=np.tile([2.,3.,5.],(len(w),1))*w[:,None]
            assert np.allclose(T.sum(0),np.array([2.,3.,5.])*r['solid_area_m2'],rtol=1e-12)
            assert np.isfinite(np.cross(xyz,T).sum(0)).all()
    return meta

def dynamic_output(profile):
    stride={'fine':10,'screen':50}[profile]
    # One common field interval makes each frame self-contained. RF is requested only at the physical supports.
    out=['*Output, field, op=NEW, frequency=%d'%stride,'*Node Output','U','*Node Output, nset=SET_RNA_RP','V,A']
    for n in RINGS:out+=['*Node Output, nset='+n,'A']
    for n in SUPPORTS:out+=['*Node Output, nset='+n,'RF']
    for n in ELSETS:out+=['*Element Output, elset='+n+', directions=YES','S' if n.startswith('FLANGE') else 'S,E']
    out+=['*Output, history, op=NEW, frequency=1','*Node Output, nset=SET_RNA_RP','U1,U3,A1,A3','*Output, history, frequency=10','*Element Output, elset=PLATE_CHECK','S11,S22,S33,S12,S13,S23']
    return '\n'.join(out)+'\n'

def upgrade(deck,step,profile):
    s=deck.decode('ascii');m=re.search(r'(?m)^\*Step, name='+re.escape(step)+r', perturbation\s*\n',s);assert m
    a=s[:m.end()];b=s[m.end():];assert b.count('*End Step')==1 and b.strip().endswith('*End Step')
    pos=re.search(r'(?im)^\*Output, field, op=NEW, frequency=\d+\s*\n',b);assert pos
    physics=a+b[:pos.start()];out=physics+dynamic_output(profile)+'*End Step\n'
    assert out.startswith(physics) and out.count('*Step,')==s.count('*Step,') and out.count('*Equation')==108
    assert out.count('*Base Motion')==s.count('*Base Motion') and out.count('*Cload')==s.count('*Cload')
    assert out.count('*Amplitude,')==s.count('*Amplitude,') and out.count('*Modal Dynamic')==1
    return out.encode('ascii'),sha(physics.encode('ascii'))

def prior_deck(pkg,r,mod,cache):
    raw=(pkg/r['input_file']).read_bytes();assert sha(raw)==r['input_sha256']
    if r['kind']=='eq':block=raw
    else:
        assert r['kind']=='wind'
        key=r['input_sha256']
        if key not in cache:
            names=list(mod.js(pkg/'core/mapping.json'));t,v=mod.wload(raw,names);cache.clear();cache[key]=mod.wind_block(t,v,names)
        block=cache[key]
    b=mod.assemble(pkg/'core',r['model'],r['kind'],r['step'],float(r['duration_s']),block)
    assert sha(b)==r['deck_sha256'] and len(b)==int(r['deck_bytes'])
    return b

def job_receipt(r,b,phys,profile):
    frames=int(np.ceil(float(r['duration_s'])/(.05 if profile=='fine' else .25)))+1
    return dict(case_id=r['case_id'],model=r['model'],kind=r['kind'],step=r['step'],duration_s=float(r['duration_s']),source_deck_sha256=r['deck_sha256'],source_input_sha256=r['input_sha256'],deck_sha256=sha(b),physics_prefix_sha256=phys,deck_bytes=len(b),profile=profile,field_interval_s=.05 if profile=='fine' else .25,expected_max_frames=frames,native_datacheck=False,native_solve=False)

def materialize(pkg,cid,model,dest,profile):
    matches=[r for r in rows(pkg/'queue.csv') if r['case_id']==cid and r['model']==model];assert len(matches)==1
    r=matches[0];old=prior_deck(pkg,r,checked_module(pkg),{});b,h=upgrade(old,r['step'],profile);rec=job_receipt(r,b,h,profile)
    if profile=='fine' and (pkg/'upgrade_receipts.csv').is_file():
        check=[x for x in rows(pkg/'upgrade_receipts.csv') if x['case_id']==cid and x['model']==model];assert len(check)==1 and check[0]['deck_sha256']==rec['deck_sha256']
    dest.mkdir(parents=True,exist_ok=False);(dest/'run.inp').write_bytes(b);dump(dest/'job.json',rec)
    geom=pkg/'geometry'/model
    if geom.is_dir():shutil.copytree(geom,dest/'geometry')
    else:geometry(pkg/'core',model,dest/'geometry')
    for name in ('extract_full_v2.py','RUN_CHECK.ps1'):
        if (P(__file__).parent/name).is_file():shutil.copy2(P(__file__).parent/name,dest/name)
    # Actual base motion values preserved for absolute acceleration extraction.
    if r['kind']=='eq':
        raw=(pkg/r['input_file']).read_bytes();m=checked_module(pkg);x=m.amplitude(raw,'PE_X');z=m.amplitude(raw,'PE_Z');assert np.array_equal(x[:,0],z[:,0]);np.savetxt(dest/'base_motion.csv',np.c_[x,z[:,1]],delimiter=',',fmt='%.17g',header='t_s,A_X_mps2,A_Z_mps2',comments='')
    print(cid,model,profile,rec['deck_sha256']);return rec

def batch(pkg,out):
    out.mkdir(parents=True,exist_ok=False);(out/'priority').mkdir();mod=checked_module(pkg);cache={};receipts=[]
    for model in MODELS:geometry(pkg/'core',model,out/'geometry'/model)
    for r in rows(pkg/'queue.csv'):
        old=prior_deck(pkg,r,mod,cache);b,h=upgrade(old,r['step'],'fine');rec=job_receipt(r,b,h,'fine');receipts.append(rec)
        if r['kind']=='eq' and r['case_id'].startswith('I8R_'):
            p=out/'priority'/(r['case_id']+'_'+r['model']+'.inp');p.write_bytes(b);assert fsha(p)==rec['deck_sha256']
    table(out/'upgrade_receipts.csv',receipts);dump(out/'completion.json',{'verified_candidates':len(receipts),'priority_standalone_decks':len(list((out/'priority').glob('*.inp'))),'native_datacheck':False,'native_solve':False})
    return receipts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True)
    q=s.add_parser('batch');q.add_argument('package',type=P);q.add_argument('out',type=P)
    q=s.add_parser('materialize');q.add_argument('--package',type=P,required=True);q.add_argument('--case',required=True);q.add_argument('--model',choices=MODELS,required=True);q.add_argument('--dest',type=P,required=True);q.add_argument('--profile',choices=['fine','screen'],default='fine')
    a=p.parse_args()
    if a.mode=='batch':batch(a.package,a.out)
    else:materialize(a.package,a.case,a.model,a.dest,a.profile)
