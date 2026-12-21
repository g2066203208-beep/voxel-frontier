"""Read-only deck audit. Python 3.10+ and NumPy. Does not import FE input generators."""
from pathlib import Path
import re, json, hashlib, sys, zipfile
import numpy as np

OUT=Path(__file__).resolve().parent
REF=OUT.parents[2]/'2026-12-19-advisor-scope/global/data/input_verification.json'
here=OUT.parent
def digest(b):return hashlib.sha256(b).hexdigest()
def norm(s):
    return digest('\n'.join(x.strip() for x in s.splitlines() if x.strip() and not x.startswith('**')).encode())
def maximum(t):return float(np.max(np.abs(t)))
def orig(deck):
    p=deck.split('*Step, name=PT_BALANCE')[0]
    return re.sub(r'(?im)^\*Amplitude,[^\n]*\n[^*]+','',p)+'*Step, name=PT_BALANCE'+deck.split('*Step, name=PT_BALANCE')[1].split('*Step, name=R4_EQ05_ONLY')[0]
def rings(model):
    pts={}
    for part,txt in re.findall(r'(?ms)^\*Part, name=(\w+)\n(.*?)^\*End Part',model):
        if not part.startswith(('CSEG_','SSEG_','FLANGE_SOLID')):continue
        tr=re.search(r'(?ms)^\*Instance, name='+part+r'-1, part='+part+r'\n(.*?)^\*End Instance',model)[1]
        offset=np.fromstring(tr,sep=',') if tr.strip() else np.zeros(3)
        assert len(offset)==3
        xyz=np.fromstring(txt.split('*Node\n')[1].split('*')[0].replace(',',' '),sep=' ').reshape(-1,4)
        assert np.array_equal(xyz[:,0],np.arange(1,len(xyz)+1))
        for name,gen,lab in re.findall(r'(?m)^\*Nset, nset=(R46_\d+_[LU]), instance='+part+r'-1(, generate)?\n([^*]+)',model):
            ids=np.fromstring(lab.replace(',',' '),dtype=int,sep=' ')
            if gen:ids=np.arange(ids[0],ids[1]+1,ids[2])
            a=xyz[ids-1,1:]+offset
            assert len(set(ids))==len(a)==(24 if part.startswith('SSEG') else 48)
            assert np.ptp(a[:,1])<1e-5 and maximum(a[:,[0,2]].mean(0))<1e-5
            pts[name]=(part,len(a),a.mean(0))
    assert len(pts)==72 and '*Nset, nset=SET_RNA_RP\n 1,' in model
    rp=np.fromstring(model.rsplit('*Node\n',1)[1].split('\n')[0],sep=',')
    assert np.array_equal(rp,[1,0,160,0])
    return pts,rp[1:]
def wind(root,speed,amp,loads,points,rp):
    folder=root/('native-full-'+speed+'-NTM')
    tower=folder/'paired_endpoint_loads.npz'
    rotor=folder/'rotor.csv'
    label='V%02d_'%int(float(speed))
    t=np.arange(5581)*.05
    ramp=np.minimum(t/10.,1.); ramp=ramp**2*(3-2*ramp)
    # Independently rotate raw rotor loads to global X,Y,Z and sum moments at O=(0,0,0).
    assert rotor.open(encoding='utf-8-sig').readline().strip().split(',')[:7]==['time_s']+['RtAero'+k+j+'i' for k in 'FM' for j in 'xyz']
    raw=np.loadtxt(rotor,delimiter=',',skiprows=1,max_rows=len(t))
    assert maximum(raw[:,0]-100-t)<1e-8
    ref_F=raw[:,[2,3,1]]*ramp[:,None]
    hub=np.array([0.,161.36880577351,-7.0729823564514])
    ref_M=raw[:,[5,6,4]]*ramp[:,None]+np.cross(hub,ref_F)
    def series(n):
        z=amp[label+n];assert len(z)==len(t) and maximum(z[:,0]-t)<1e-9
        return z[:,1]
    rna=np.column_stack([series('R55_RNA_'+k) for k in ('FX','FY','FZ','MX','MY','MZ')])
    for k,j in zip(('FX','FY','FZ','MX','MY','MZ'),range(1,7)):
        assert loads[label+'R55_RNA_'+k]==('SET_RNA_RP',j,1.)
    fe_F=rna[:,:3].copy();fe_M=rna[:,3:]+np.cross(rp,fe_F)
    rotor_err=[maximum(fe_F-ref_F),maximum(fe_M-ref_M)]
    assert rotor_err[0]<1e-5 and rotor_err[1]<.001
    deck_F=np.zeros_like(fe_F);deck_M=deck_F.copy()
    tower_F=deck_F.copy();tower_M=deck_M.copy()
    height_err=axis_err=weight_err=channel_err=0.
    with np.load(tower,allow_pickle=False) as w:
        assert maximum(w['time_s'][:len(t)]-100-t)<1e-8
        for side,key in [('L','lower'),('U','upper')]:
            forces=w[key+'_uv_N'][:len(t)]*ramp[:,None,None]
            for j,(part,y) in enumerate(zip(w['part'],w['z_'+key+'_m'])):
                n='R46_%02d_'%(j+1)+side
                p,num,pos=points[n]; assert p==part
                height_err=max(height_err,abs(float(y-pos[1])))
                axis_err=max(axis_err,maximum(pos[[0,2]]))
                force=np.zeros_like(deck_F); actual=force.copy()
                for suffix,dof,sign,ind in [('D1',3,1,0),('D3',1,-1,1)]:
                    nm=n+'_'+suffix;node,axis,k=loads[label+nm]
                    assert node==n and axis==dof and sign*k>0
                    weight_err=max(weight_err,abs(k*num-sign))
                    val=series(nm)
                    channel_err=max(channel_err,maximum(sign*val-forces[:,j,ind]))
                    force[:,axis-1]=forces[:,j,ind]
                    actual[:,axis-1]=val*k*num
                deck_F+=actual;deck_M+=np.cross(pos,actual)
                tower_F+=force;tower_M+=np.cross([0,y,0],force)
    assert height_err<1e-5 and weight_err<1.61e-6 and channel_err<1e-5
    def residual(actual,reference):
        e=maximum(actual-reference)
        return [e,e/maximum(reference)]
    result=dict(wind=speed,points=len(t),rotor_sha256=digest(rotor.read_bytes()),tower_sha256=digest(tower.read_bytes()),
        max_endpoint_offset_m=height_err,max_ring_centroid_offset_m=axis_err,max_abs_weight_error=weight_err,
        max_ring_amplitude_error_N=channel_err,rotor_errors_N_Nm=rotor_err,
        tower_F_N=residual(deck_F,tower_F),tower_M_Nm=residual(deck_M,tower_M),
        whole_F_N=residual(fe_F+deck_F,ref_F+tower_F),whole_M_Nm=residual(fe_M+deck_M,ref_M+tower_M))
    assert all(result[k][1]<4e-6 for k in ['tower_F_N','tower_M_Nm','whole_F_N','whole_M_Nm'])
    return result

def check(base,tag,oldwind,reference,eq):
    folder=base/'FE21'/tag
    path=folder/'run.inp'
    record=json.loads((folder/'model.json').read_bytes())
    deck=path.read_text('ascii')
    sha=digest(deck.encode());assert sha==record['sha256']
    group=tag[0];thick=120 if tag.endswith('120') else 100
    assert thick==record['thickness_mm']
    head,steps=deck.split('*Step, name=PT_BALANCE')
    amp={k:np.fromstring(data.replace(',',' '),sep=' ').reshape(-1,2)
         for k,data in re.findall(r'(?m)^\*Amplitude, name=(\w+), time=STEP TIME\n([^*]+)',head)}
    assert len(amp)==head.count('*Amplitude,')==(304 if group=='A' else 302)
    core=orig(head+'*Step, name=PT_BALANCE'+steps.split('*Step, name='+('E07' if group=='A' else 'W15'))[0])
    core,n=re.subn(r'(?m)^\*Elset, elset=PLATE_CHECK.*\n[^*]+','',core)
    assert n==1 and core.count('*Step,')==3
    if thick==120:
        assert norm(core.replace('*Material, name=C65',oldwind+'*Material, name=C65'))==reference['main_digest']
    else:
        src=(base/'pt52/mother.inp').read_bytes()
        assert digest(src)=='63d63135215bcc8bb46e1b7ce3c624b1a93aeccf95bbbeb552aa27bae0f87cf6'
        assert norm(core)==norm(orig(src.decode().replace('\r','')))
    points,rp=rings(core)
    assert norm(core)==record['structure']
    event_err=0.
    for j,axis in enumerate('XZ'):
        for pref in (['CE','PE'] if group=='A' else ['CE']):
            a=amp[pref+'_'+axis]; offset=0
            if pref=='CE':
                assert np.array_equal(a[:2],[[0.,0.],[29.995,0.]])
                a=a[2:]; offset=30
            assert a.shape==(49800,2) and maximum(a[:,0]-offset-eq[:,0])<1e-9
            event_err=max(event_err,maximum(a[:,1]-eq[:,1+j]))
    assert event_err<1e-12
    speeds={'19':'19.20214','09':'9.343881'} if group=='A' else {'15':'15','24':'24'}
    branches=re.findall(r'(?ms)^\*Step, name=(\w+), perturbation\n(.*?)^\*End Step',steps)
    assert len(branches)==(5 if group=='A' else 4)
    assert {t for t,b in branches}=={k+s for k in 'WC' for s in speeds}|({'E07'} if group=='A' else set())
    data={}
    for name,step in branches:
        code=name[1:];prefix='V'+code+'_'
        assert '*Modal Dynamic, CONTINUE=NO\n0.005,'+('248.995' if name=='E07' else '278.995')+'\n' in step
        motions=re.findall(r'(?m)^\*Base Motion, dof=(\d), type=ACCELERATION, amplitude=(\w+)$',step)
        prefix_eq='PE' if name=='E07' else 'CE'
        req=[] if name.startswith('W') else [('1',prefix_eq+'_X'),('3',prefix_eq+'_Z')]
        assert motions==req and len(motions)==step.count('*Base Motion')
        c=re.findall(r'(?m)^\*Cload, op=NEW, amplitude=(\w+)\n([^*]+)',step)
        assert len(c)==step.count('*Cload')==(0 if name=='E07' else 150)
        if name=='E07':continue
        assert all(k.startswith(prefix) for k,v in c)
        assert norm('\n'.join(k[len(prefix):]+'\n'+v for k,v in c))==reference['wind_cloads_digest']
        loads={k:(n,int(ax),float(w)) for k,txt in c for n,ax,w in [txt.strip().split(', ')]}
        if code not in data:data[code]=wind(base/('Pair20261220' if group=='A' else 'Wind21'),speeds[code],amp,loads,points,rp)
    report=dict(deck_sha256=sha,source_model_sha256=norm(core),thickness_mm=thick,steps=[n for n,_ in branches],
                input_tables=len(amp),shift_s=30,peak_ground_error_ms2=event_err,wind=data,
                loading_sha256=digest((head.split('*Amplitude,',1)[1]+''.join(b for _,b in branches)).encode()))
    print(tag,report['loading_sha256'],flush=True)
    return report

def main(base,group):
    assert group in ('A','B')
    reference=json.loads(REF.read_bytes())['inputs']['C']
    with zipfile.ZipFile(base/'quake/higher-seismic-candidate-INPs.zip') as z:
        source=z.read('K2_CAP3/R57_K2_CAP3_NTM_EQ04.inp').decode().replace('\r','')
    oldwind=''.join(re.findall(r'(?im)^\*Amplitude, name=R(?:46|55)_.*\n[^*]+',source));del source
    quake=here/'seismic/I7R_EQ07.csv'
    assert digest(quake.read_bytes())=='6d8b3f0637591b48818250d8aa94a313b8012c4c4ba1e7ed1612fbf8697d6eb4'
    eq=np.loadtxt(quake,delimiter=',',skiprows=1)
    baseline=group if (base/'FE21'/group/'model.json').exists() else group+'100'
    pair=[check(base,tag,oldwind,reference,eq) for tag in (baseline,group+'120')]
    assert pair[0]['loading_sha256']==pair[1]['loading_sha256'] and pair[0]['wind']==pair[1]['wind']
    out=dict(archive_control=reference,earthquake_sha256=digest(quake.read_bytes()),decks=pair)
    (OUT/(group+'_balance.json')).write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not use -O')
    for group in sys.argv[2:] or ['A']:main(Path(sys.argv[1]),group)
