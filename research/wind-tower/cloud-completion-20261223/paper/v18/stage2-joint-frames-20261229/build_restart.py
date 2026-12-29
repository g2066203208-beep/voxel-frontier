"""Build a controlled continuation from a verified saved A100 prestress. No edits to the parent jobs."""
from pathlib import Path as P
import hashlib, json,sys,re,shutil
h=P(__file__).resolve().parent
assert __debug__ and h.drive.upper()=='D:' and h.name=='stage2_transfer_20261229'
q=h.parent
prior=q/'stage2_joint_20261227'/'localE_20261228'/'balanceA100'
base=q/'stage1_synthesis_20261226'/'run.inp'
def sha(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(path):return json.loads(path.read_text(encoding='utf-8-sig'))
digest=lambda s:hashlib.sha256(s.encode('ascii')).hexdigest()
def create(k):
    assert k in ['R4','I4','I2','R8']
    assert not (q/'PAUSE_EQ').exists() and shutil.disk_usage(h).free>5*2**30
    orig=prior/('I2_recovery' if k=='I2' else k)
    meta=js(orig/'case.json')
    assert meta['key']==k and meta['sha256']==sha(orig/'run.inp')
    assert meta['reference']==sha(base)=='c9b35fe1c448093203e5ba92a5346bb8ad72710997e6057221b8bba3c5575a50'
    assert sha(orig/'run.odb')==js(prior/(k+'_verify.json'))['sha256']
    assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (orig/'run.sta').read_text()
    assert re.search(r'RESTART INFORMATION WRITTEN IN STEP\s+1\s+AFTER INCREMENT\s+20\b',(orig/'run.msg').read_text())
    s=base.read_bytes().decode('ascii')
    p=(orig/'run.inp').read_bytes().decode('ascii')
    assert s.count('*Amplitude')==p.count('*Amplitude')==154
    # Strip only the C31 mesh and the membership of the two corresponding assembly sets.
    def strip(t):
        t=re.sub(r'(?s)\*Part, name=CSEG_31\n.*?\*End Part','C31',t)
        return re.sub(r'(?m)^(\*(?:Nset|Elset), \w+=(?:AUDIT_C_TOP|SET_CSEG_ALL_ACTIVE), instance=CSEG_31-1[^\n]*\n)[^*]*',r'\1',t)
    a,b=s.split('*End Step',1)
    assert strip(p)==strip(a+'*End Step\n')
    assert b.count('*Step,')==3 and b.count('*Amplitude')==0
    assert '0.005,134.995' in b and '*Step, name=WE_114_D05, perturbation' in b
    i=b.index('*Output, field, op=NEW',b.index('*Step, name=WE_114_D05,'))
    j=b.index('*Output, history, op=NEW',i)
    fields=js(prior.parent/'inputs.json')['field_output']
    assert 'CSEG_31-1.SET_ALL' in fields and 'SSEG_01-1.SET_ALL' in fields
    fields=fields.replace('S,E\n','S\n')
    assert fields.count('frequency=50')==1
    body=b[:i]+fields+b[j:]
    assert body.replace(fields,b[i:j])==b
    inp='*Heading\nA100 prestress continuation. '+k+' D05. Inherited transfer verification.\n*Restart, read, step=1, inc=20\n'+body
    dest=h/k
    assert not dest.is_symlink()
    dest.mkdir(exist_ok=True)
    if (dest/'case.json').exists():raise FileExistsError('already prepared')
    manifest={'key':k,'parent':str(orig.relative_to(q)),'parent_inp':meta['sha256'],'base':meta['reference'],'map':meta['map_hash'],'sha256':digest(inp),'restart':{},'post_original_to_field':digest(b[:i]),'history':digest(b[j:]),'fields':fields,'parent_increments':20}
    for ext in ('res','mdl','stt','prt','odb','sim'):
        src=orig/('run.'+ext)
        dst=dest/('parent.'+ext)
        assert src.is_file() and not dst.exists()
        shutil.copyfile(src,dst)
        assert sha(src)==sha(dst)
        manifest['restart'][ext]=sha(dst)
    assert not (dest/'restart.inp').exists()
    (dest/'restart.inp').write_bytes(inp.encode('ascii'))
    (dest/'case.json').write_text(json.dumps(manifest,indent=2))
    print(k,manifest['sha256'],digest(b[:i]),len(inp))
if __name__=='__main__':create(sys.argv[1])