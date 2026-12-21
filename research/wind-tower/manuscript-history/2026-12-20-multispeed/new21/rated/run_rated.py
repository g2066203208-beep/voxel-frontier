"""Two new combinations for each of the original and thickened rings. No W-only or E-only steps."""
from pathlib import Path as P
import sys,hashlib,shutil,numpy as np,json,re,subprocess,os,concurrent.futures as cf,time
here=P(__file__).resolve().parent
site=here.parent
sys.path.insert(0,str(site/'solve'))
from build import amps
from run_job import environment
def sig(f):
    with f.open('rb')as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def save(p,data):p.write_text(json.dumps(data,indent=2),encoding='utf8')
def build(root,tag):
    source=root/'FE21'/('A'+tag[1:])
    wd=root/'FE21'/tag
    assert not wd.exists()
    model=json.loads((source/'model.json').read_bytes())
    assert model['sha256']==sig(source/'run.inp')
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (source/'cont.sta').read_text()
    deck=(source/'run.inp').read_text('ascii')
    high=deck.split('*Step, name=C09,')[1].split('*End Step')[0]
    assert high.count('*Cload,')==150 and high.count('*Base Motion,')==2
    wind=root/'Wind21/native-full-11.4-NTM.npz'
    with np.load(wind,allow_pickle=False)as z:
        names=[str(v)for v in z['names']];t=z['time_s'];f=z['values']
        assert str(z['turbulence'])=='NTM' and float(z['speed_mps'])==11.4
    assert f.shape==(150,12000)and np.allclose(f[:,0],0)and np.allclose(t,np.arange(12000)*.05)
    assert sig(wind)=='c62ab14d1ed31022b41d0e446fb10673bf5ccdc965813936fc6221f781080cb8'
    assert set(re.findall(r'(?m)^\*Cload, op=NEW, amplitude=V09_(.+)$',high))==set(names)
    cases=['F11','C11']
    start='*Heading\n11.4 m/s, same wind, two EQ07 target levels and signed ring acceleration.\n*Restart, read, step=2\n'
    nf=np.searchsorted(t,278.995)+1
    assert t[nf-1]==279.
    for name,v in zip(names,f):start+=amps('V11_'+name,t[:nf],v[:nf])
    eq={}
    for k in ('I7F','I7R'):
        p=site/'seismic'/(k+'_EQ07.csv')
        r=next(i for i in json.loads((site/'seismic/inputs.json').read_bytes())['inputs']if i['output']==p.name)
        assert sig(p)==r['sha256']
        eq[k]=np.loadtxt(p,delimiter=',',skiprows=1)
    ratio=np.sum(eq['I7R'][:,1:]*eq['I7F'][:,1:])/np.sum(eq['I7R'][:,1:]**2)
    assert np.allclose(eq['I7R'][:,1:]*ratio,eq['I7F'][:,1:],rtol=0,atol=1.e-9)
    tt=np.r_[0.,29.995,eq['I7F'][:,0]+30.]
    for j,axis in enumerate('XZ',1):
        assert amps('CE_'+axis,tt,np.r_[0.,0.,eq['I7R'][:,j]])in deck
        start+=amps('FE_'+axis,tt,np.r_[0.,0.,eq['I7F'][:,j]])
    nsets=['R46_%02d_U'%i for i in [1,8,16,24,31,33,35,36]]
    for s in nsets:assert ('*Nset, nset='+s+',')in deck
    # 312 ring nodes, two horizontal components at 0.025 s. 916 histories including reference and flange.
    extra='*Output, history, frequency=5\n'+''.join('*Node Output, nset='+s+'\nA1,A3\n' for s in nsets)
    high=high.replace('amplitude=V09_','amplitude=V11_')
    # Gravity checkpoint precedes frequency extraction. Retain the parent's entire frequency step.
    modal='*Step, name=MODAL_30'+deck.split('*Step, name=MODAL_30')[1].split('*End Step')[0]+'*End Step\n'
    assert '*Frequency, eigensolver=Lanczos' in modal and '30, , , , ,' in modal
    start+=modal
    for name in cases:
        body=high if name=='C11'else high.replace('amplitude=CE_','amplitude=FE_')
        start+='*Step, name='+name+','+body+extra+'*End Step\n'
    assert start.count('*Modal Dynamic, CONTINUE=NO')==2 and start.count('*Cload,')==300 and start.count('*Amplitude,')==152
    wd.mkdir()
    (wd/'cont.inp').write_bytes(start.encode('ascii'))
    meta=dict(standalone_parent=source.name,standalone_parent_sha256=model['sha256'],sha256=sig(wd/'cont.inp'),structure=model['structure'],cloads=model['cloads'],wind_sha256=sig(wind),ratio=ratio,dt=.005,ring_dt=.025,rings=nsets,cases=[dict(name=k,wind=11.4,eq='I7F' if k=='F11' else 'I7R')for k in cases],source_files={})
    for ext in ('mdl','stt','res','prt','sim','odb'):
        file='run.'+ext
        shutil.copyfile(source/file,wd/file)
        meta['source_files'][file]=sig(source/file)
        assert sig(wd/file)==meta['source_files'][file]
    save(wd/'model.json',meta)
    print(tag,meta['sha256'],ratio,shutil.disk_usage(root).free,flush=True)
def solve(root,tag):
    wd=root/'FE21'/tag
    meta=json.loads((wd/'model.json').read_bytes())
    assert sig(wd/'cont.inp')==meta['sha256']
    assert not (wd/'cont.odb').exists()
    cmd=['D:/Abaqus/Commands/abaqus.bat','job=cont','oldjob=run','input=cont.inp','cpus=2','memory=5300 mb','scratch='+str(wd/'temp'),'interactive']
    env=environment(wd)
    with (wd/'cont.log').open('xb')as fp:rc=subprocess.call(cmd,cwd=wd,env=env,stdout=fp,stderr=subprocess.STDOUT)
    assert rc==0 and 'JOB cont COMPLETED'in(wd/'cont.log').read_text()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in (wd/'cont.sta').read_text()
    for name,h in meta['source_files'].items():
        if name!='run.odb':
            dest=wd/name
            src=wd.parent/meta['standalone_parent']/name
            assert dest.resolve().parent==wd and sig(src)==h==sig(dest)
            dest.unlink() # Only the copies created above. Original restart files and ODB remain.
    print(tag,'computed',time.strftime('%T'),flush=True)
if __name__=='__main__':
    root=P(sys.argv[1]).resolve()
    assert root.drive=='D:' and root.name=='WT52'
    tags=sys.argv[3:] or ['R','R120']
    assert all(t in ('R','R120') for t in tags)
    if sys.argv[2]=='prepare':
        for tag in tags:build(root,tag)
    elif sys.argv[2]=='solve':
        for tag in tags:solve(root,tag)
