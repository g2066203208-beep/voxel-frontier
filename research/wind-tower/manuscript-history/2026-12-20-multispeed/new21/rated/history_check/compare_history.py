"""Compare signed reference histories. Run with archive folder holding W/run.inp and FE21 root.
No solver. Small historical CSV exports missing from the archive folder are read from a pinned revision.
"""
from pathlib import Path as P
import csv,sys,re,gzip,io,hashlib,json
import numpy as np
here=P(__file__).resolve().parent
inp=here.parent/'input'
old=here.parents[3]/'2026-12-19-advisor-scope'
archive=P(sys.argv[1]); fe=P(sys.argv[2])
rev='255a8f9c5ab4187ac61144dfd511aadcf413a33a'
mapping={r[0]:r for r in csv.reader((old/'history.csv').open(encoding='utf-8-sig'))}
sha=lambda b:hashlib.sha256(b).hexdigest()
src=[];metrics=[];initial=[];plate=[];loads=[]
def evidence(name,b):
    src.append(dict(source=name,bytes=len(b),sha256=sha(b)))
    return b
def fbytes(root,rel,label=''):
    return evidence(label+rel,(root/rel).read_bytes())
def save(n,rows):
    with (here/n).open('w',encoding='utf8',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def oldhist(tag):
    rel='research/wind-tower/manuscript-history/2026-12-18-native-i9/data/'+tag+'.csv.gz'
    local=archive/(tag+'.csv.gz')
    item=mapping[rel]
    assert int(item[3])<1500000
    if local.exists():b=local.read_bytes()
    else:
        import requests
        resp=requests.get('https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/'+rev+'/'+rel,timeout=(10,40))
        resp.raise_for_status();b=resp.content
    assert sha(b)==item[4]
    q=np.loadtxt(io.BytesIO(gzip.decompress(evidence(rev+'/'+rel,b))),delimiter=',',skiprows=1)
    assert q.shape==(22001,13) and np.max(abs(q[:,0]-np.arange(22001)*.005))<1e-5
    return q[:,1:5]
def current(name,n):
    with np.load(io.BytesIO(fbytes(fe,name,'FE21/')),allow_pickle=False) as z:
        t=z['t'];vals=z['rel'].astype(float)
    assert vals.shape==(n,4) and np.max(abs(t-.005*np.arange(n)))<2.e-5 and np.isfinite(vals).all()
    return vals
def residues(model,case,data,start,dt=.005):
    r=dict(model=model,difference=case,first_s=start,last_s=round(start+(len(data)-1)*dt,3),N=len(data))
    for j,n in enumerate(['U1_m','U3_m','A1_ms2','A3_ms2']):
        v=data[:,j]
        r[n+'_maxabs']=abs(v).max()
        r[n+'_t_s']=round(start+abs(v).argmax()*dt,3)
    r['U3_mean_m']=data[:,1].mean()
    metrics.append(r)
def amplitude(s,prefix):
    return {k:np.fromstring(b.replace(',',' '),sep=' ').reshape(-1,2) for k,b in re.findall(
        r'(?mi)^\*Amplitude, name='+prefix+r'(R(?:46|55)_\w+), time=STEP TIME\n([^*]+)',s)}
def cload(s,prefix):
    rows=re.findall(r'(?im)^\*Cload, op=NEW, amplitude='+prefix+r'(.+)\n([^*]+)',s)
    assert len(rows)==150
    return sha('\n'.join(k+'\n'+v.strip() for k,v in rows).encode())
wmeta=json.loads((inp/'legacy_windows.json').read_bytes())
deck=fbytes(archive,'run.inp','A52i9_W_20261218.zip/W/')
assert sha(deck)==wmeta['W']['inp']
deck=deck.decode('ascii').replace('\r','')
oldamps=amplitude(deck,'')
oldstep=deck.rsplit('*Step,',1)[1]
assert oldstep.count(', GRAV, 9.81, 0., -1., 0.')==1
assert deck.count(', GRAV, 9.81, 0., -1., 0.')==2
sig=cload(oldstep,'')
assert sig=='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
eq04=np.loadtxt(io.BytesIO(gzip.decompress(fbytes(old,'global/data/E_matched.csv.gz','2026-12-19-advisor-scope/'))),delimiter=',',skiprows=1)
assert len(eq04)==16000 and np.max(abs(eq04[:,0]-np.arange(16000)*.005))<1.e-5
legacy_fields=list(csv.DictReader(io.StringIO(fbytes(inp,'legacy_fields.csv','rated/input/').decode('utf8'))))
for suffix,variant in [('100',''),('','120')]:
    model='IR120' if variant else 'Original'
    name='R'+variant+'/'
    j=json.loads(fbytes(fe,name+'model.json','FE21/'))
    k=j['ratio']
    actual=fbytes(fe,name+'cont.inp','FE21/')
    assert sha(actual)==j['sha256']
    txt=actual.decode('ascii').replace('\r','')
    newamps=amplitude(txt,'V11_')
    assert len(newamps)==150 and set(newamps)==set(oldamps)
    for step in txt.split('*Modal Dynamic,')[1:]:
        assert cload(step,'V11_')==sig and '*Dload' not in step
    for g in ['R46_', 'R55_RNA_F','R55_RNA_M']:
        diff=[];rel=[]
        for ch,q in newamps.items():
            if not ch.startswith(g):continue
            a=oldamps[ch][:len(q)]
            assert len(q)==5581 and np.array_equal(a[:,0],q[:,0])
            ds=abs(a[:,1]-q[:,1]).max()
            diff.append(ds);rel.append(ds/abs(a[:,1]).max())
        assert max(rel)<1e-10
        loads.append(dict(deck=name[:-1],channels=g,n=len(diff),nodes_each=5581,time_error_s=0,
            max_abs_change_N_or_Nm=max(diff),max_scaled_difference=max(rel),cload_sha256=sig))
    c=current(name+'post/C11_reference.npz',55800)
    f=current(name+'post/F11_reference.npz',55800)
    e=current('A'+variant+'/post/E07_reference.npz',49800)
    w=(f-k*c)/(1-k)
    wo=oldhist('W'+suffix);co=oldhist('C'+suffix)
    residues(model,'legacy_C-W_before_EQ04',co[:6001]-wo[:6001],0)
    if variant:residues(model,'legacy_C-W-E04',co[6000:22000]-wo[6000:22000]-eq04[:,1:5],30)
    residues(model,'F11-C11_before_EQ07',f[:6001]-c[:6001],0)
    residues(model,'(C11-F11)/(1-k)-E07',(c[6000:]-f[6000:])/(1-k)-e,30)
    delta=w[:22001]-wo
    residues(model,'recovered_W11-legacy_W_pre',delta[:6001],0)
    residues(model,'recovered_W11-legacy_W_full_overlap',delta[6000:22001],30)
    residues(model,'recovered_W11-legacy_W_integer_only',delta[6000:22001:200],30,1)
    for i in [0,1,10,200,6000,11400,22000]:
        for source,a in [('W'+suffix,wo),('C'+suffix,co),('F11',f),('C11',c),('W11_recovered',w)]:
            initial.append(dict(model=model,source=source,t_s=.005*i,U1_m=a[i,0],U3_m=a[i,1],A1_relative_ms2=a[i,2],A3_relative_ms2=a[i,3]))
    older={float(q['step_s']):float(q['flange']) for q in legacy_fields if q['model']=='W'+suffix}
    newer={float(q['t_s']):float(q['wind_MPa']) for q in csv.DictReader(io.StringIO(fbytes(fe,name+'post/wind_check.csv','FE21/').decode('utf8')))}
    assert set(older)==set(range(30,111)) and set(older)<=set(newer)
    for t in sorted(older):
        plate.append(dict(model=model,t_s=t,legacy_W_MPa=older[t],recovered_W11_MPa=newer[t],difference_MPa=newer[t]-older[t]))
save('residuals.csv',metrics);save('selected_times.csv',initial);save('flange_overlap.csv',plate)
save('wind_terms.csv',loads);save('sources.csv',src)
for q in metrics:print(q['model'],q['difference'],q['U3_m_maxabs'],q['A3_ms2_maxabs'])
