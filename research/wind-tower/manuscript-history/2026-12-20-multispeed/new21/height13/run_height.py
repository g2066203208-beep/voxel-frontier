"""Build only missing IR120 fields: 11.4 normal turbulence and the corresponding I7D combination."""
from pathlib import Path as P
import os,sys,numpy as np,json,shutil,subprocess,hashlib,time,re
here=P(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'solve'))
from run_job import environment
from build import amps
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def make(root):
    wd=root/'H120'
    parent=root/'A120'
    assert not wd.exists() and parent.resolve()==parent
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (parent/'cont.sta').read_text()
    m=json.loads((root/'R120/model.json').read_bytes())
    assert m['standalone_parent']=='A120' and sha(parent/'run.inp')==m['standalone_parent_sha256']
    old=root/'R120/cont.inp'
    assert sha(old)==m['sha256']=='d96f434b43ad39925df4ee07034faa0522db0642c921ac7e4163ae4c4d97c3ab'
    s=old.read_text('ascii')
    prefix=s[s.index('*Restart, read'):s.index('*Step, name=MODAL_30')]
    first=prefix.index('*Amplitude, name=FE_')
    prefix=prefix[:first]
    assert prefix.count('*Amplitude,')==150
    prefix='*Heading\nIR120 height output; W11 alone and D11 wind + EQ07 I7D. No gravity increment.\n'+prefix
    ref=json.loads((here.parent/'seismic/inputs.json').read_bytes())['inputs']
    arrays={}
    for key in ['I7D','I7R']:
        f=here.parent/'seismic'/(key+'_EQ07.csv')
        r=next(i for i in ref if i['output']==f.name)
        assert sha(f)==r['sha256']
        arrays[key]=np.loadtxt(f,delimiter=',',skiprows=1)
    ts=arrays['I7D'][:,0]
    assert len(ts)==49800 and np.max(abs(ts-np.arange(49800)*.005))<1e-7
    q=arrays['I7D'][:,1:];p=arrays['I7R'][:,1:];beta=float((p*q).sum()/(p*p).sum())
    assert (abs(q-beta*p)).max()<1.e-9 and abs(beta-.4451539907426544)<1e-9
    for j,ax in enumerate('XZ'):
        prefix+=amps('DES_'+ax,np.r_[0.,29.995,ts+30.],np.r_[0.,0.,q[:,j]])
    prefix+=s[s.index('*Step, name=MODAL_30'):s.index('*Step, name=F11')]
    body=s.split('*Step, name=C11,')[1].split('*End Step')[0]
    loads=body.split('*Base Motion,')[0]
    assert loads.count('*Cload,')==150
    outputs='*Restart, write, frequency=0\n*Output, field, op=NEW, frequency=200\n*Node Output, nset=SET_RNA_RP\nU,V,A\n'
    parentText=(parent/'run.inp').read_text('ascii')
    rings={}
    for j in list(range(1,32))+[33,34,35,36]:
        ring='R46_%02d_U'%j;part=('CSEG_%02d'%j) if j<=31 else ('SSEG_%02d'%(j-32))
        assert '*Nset, nset='+ring+', instance='+part+'-1,' in parentText
        assert '*Elset, elset=SET_ALL,'in parentText.split('*Part, name='+part+'\n')[1].split('*End Part')[0]
        rings[ring]=part+'-1'
        outputs+='*Node Output, nset='+ring+'\nU,A\n'
    for part in rings.values():outputs+='*Element Output, elset='+part+'.SET_ALL\nS\n'
    outputs+='*Element Output, elset=FLANGE_SOLID-1.SET_ALL\nS\n*Element Output, elset=PT_36x15p2-1.SET_PT_ALL_ELEMS\nS\n'
    outputs+='*Output, history, op=NEW, frequency=1\n*Node Output, nset=SET_RNA_RP\nU1,U3,A1,A3\n*End Step\n'
    inc=body[body.index('*Base Motion,'):body.index('*Restart, write')].replace('amplitude=CE_', 'amplitude=DES_')
    deck=prefix+'*Step, name=W11,'+loads+outputs+'*Step, name=D11,'+loads+inc+outputs
    assert deck.count('*Base Motion,')==2 and deck.count('*Modal Dynamic, CONTINUE=NO')==2 and deck.count('*Cload,')==300
    assert not re.search(r'(?im)^\s*(?:\*Dload|,\s*GRAV)',deck)
    assert shutil.disk_usage(root).free>12*10**9
    wd.mkdir()
    (wd/'cont.inp').write_bytes(deck.encode('ascii'))
    for name,expected in m['source_files'].items():
        assert sha(parent/name)==expected
        shutil.copyfile(parent/name,wd/name)
        assert sha(wd/name)==expected
    m.update(sha256=sha(wd/'cont.inp'),parent_rated_input=sha(old),ratio=beta,rings=rings,
       cases=[dict(name='W11',wind=11.4,eq=None),dict(name='D11',wind=11.4,eq='I7D')],dt=.005,
       ring_dt=1.,step_end=278.995,field_sampling='integer seconds and final increment',seismic_file_sha256=sha(here.parent/'seismic/I7D_EQ07.csv'))
    (wd/'model.json').write_text(json.dumps(m,indent=2))
    print('prepared',m['sha256'],len(deck),len(rings),flush=True)
def solve(root):
    wd=root/'H120'
    m=json.loads((wd/'model.json').read_bytes())
    assert sha(wd/'cont.inp')==m['sha256'] and not (wd/'cont.odb').exists()
    assert shutil.disk_usage(root).free>12*10**9
    cmd=['D:/Abaqus/Commands/abaqus.bat','job=cont','oldjob=run','input=cont.inp','cpus=2','memory=5300 mb','scratch='+str(wd/'temp'),'interactive']
    env=environment(wd)
    with (wd/'cont.log').open('xb') as f:ret=subprocess.call(cmd,env=env,cwd=wd,stdout=f,stderr=subprocess.STDOUT)
    assert ret==0 and 'JOB cont COMPLETED' in (wd/'cont.log').read_text()
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY'in(wd/'cont.sta').read_text()
    print('completed',time.strftime('%T'))
if __name__=='__main__':
    base=P(sys.argv[1]).resolve()
    assert base==P('D:/WT52/FE21')
    if sys.argv[2]=='prepare':make(base)
    elif sys.argv[2]=='solve':solve(base)
