"""Input checks and priority only. No native submission. Run from D:/WT52/I8R."""
from pathlib import Path
import numpy as np
import zipfile,io,json,hashlib,csv
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p,h):
    b=Path(p).read_bytes()
    assert sha(b)==h
    return zipfile.ZipFile(io.BytesIO(b))
q=load('NEW21_receipts_17766014673.zip','1354997ea7c43e0ce2cac09d27a451964835e9c2dee9521ae1c35a660c48bafa')
outer=load('NEW21_native_HOLD_17767700935.zip','de4f7844c67c82874327c16236998f292cec94d2daaeb6f42e7d8e80bf061ed1')
pkg=json.loads(q.read('package_receipt.json'))
inner=outer.read(pkg['file'])
assert sha(inner)==pkg['sha256'] and not pkg['formal_release']
z=zipfile.ZipFile(io.BytesIO(inner))
assert z.testzip() is None
def rows(f):
    raw=q.read(f+'.csv')
    assert raw==z.read(f+'.csv')
    return list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
inp=rows('input_manifest63')
modes=rows('modal_spectra630')
screen=rows('screen_receipts')
suites=sorted(rows('suite_diagnostics'),key=lambda r:-float(r['target_instrument_PGA_mps2']))
assert len(inp)==len({i['input_sha256'] for i in inp})==63 and len(screen)==126 and len(modes)==630
assert len(suites)==9 and all(i['formal_release']=='HOLD' for i in suites)
assert all(i['status']=='HOLD_RESEARCH_CANDIDATE' for i in inp)
decks={}; rank=[]
for row in screen:
    if row['case_id'].startswith('NEW21_I8R_'):
        key=row['case_id']+'_'+row['model']
        d=z.read('priority/'+key+'.inp')
        assert sha(d)==row['deck_sha256'] and len(d)==int(row['deck_bytes'])
        assert d.count(b'*Base Motion')==2 and d.count(b'*Modal Dynamic')==1
        decks[key]=d
assert len(decks)==14
for order,s in enumerate(suites,1):
    group=s['scenario']
    subset=[i for i in inp if i['scenario']==group]
    assert len(subset)==7
    for item in subset:
        key=item['case_id']
        raw=z.read(item['input_file'])
        assert sha(raw)==item['input_sha256']
        if group=='I8R':
            for model in ['A100','IR120']:
                assert raw in decks[key+'_'+model]
        data=raw.decode('ascii').split('*Amplitude, name=PE_')
        assert len(data)==3 and data[1].startswith('X,') and data[2].startswith('Z,')
        n=int(item['npts'])
        for axis,col in zip('XZ',data[1:]):
            a=np.loadtxt(io.StringIO(col.split('\n',1)[1]),delimiter=',')
            assert a.shape==(n,2) and np.isfinite(a).all()
            assert np.allclose(a[:,0],np.arange(n)*.005,rtol=0,atol=1e-8) and abs(a[-1,0]-float(item['end_s']))<1e-7
            assert abs(np.max(np.abs(a[:,1]))-float(item['PGA_'+axis+'_mps2']))<1e-7
        sp=sorted((r for r in modes if r['case_id']==key),key=lambda x:-float(x['period_s']))
        assert len(sp)==10 and float(item['target_instrument_PGA_mps2'])==float(s['target_instrument_PGA_mps2'])
        rank.append(dict(scenario_order=order,scenario=group,target_instrument_PGA_mps2=s['target_instrument_PGA_mps2'],case_id=key,
          T1_s=sp[0]['period_s'],T1_target_mps2=sp[0]['target_Tminus1'],**{'RotD50_T%d_mps2'%(i+1):float(v['RotD50_global']) for i,v in enumerate(sp[:4])},
          duration_s=item['end_s'],input_sha256=item['input_sha256'],release='HOLD'))
rank.sort(key=lambda t:(t['scenario_order'],-t['RotD50_T1_mps2']))
high=rank[:7]
for mode in range(1,5):
    assert max(high,key=lambda t:t['RotD50_T%d_mps2'%mode])['case_id']=='NEW21_I8R_R05'
assert min(high,key=lambda t:abs(t['RotD50_T1_mps2']-float(t['T1_target_mps2'])))['case_id']=='NEW21_I8R_R03'
out=Path('review19')
out.mkdir(exist_ok=True)
def save(p,data):
    if p.exists(): assert p.read_bytes()==data
    else: p.open('xb').write(data)
for wave in ['R05','R03']:
    key='NEW21_I8R_'+wave+'_A100'
    save(out/(key+'.inp'),decks[key])
    print(key,sha(decks[key]))
buf=io.StringIO()
w=csv.DictWriter(buf,fieldnames=list(rank[0]),lineterminator='\n')
w.writeheader()
w.writerows(rank)
save(out/'input_order63.csv',buf.getvalue().encode('ascii'))
print([(r['scenario'],r['target_instrument_PGA_mps2'],r['T1_target_mps2']) for r in rank[::7]])
print([(r['case_id'],r['RotD50_T1_mps2']) for r in high])

