"""Pack only the required integration-point records. Arguments: FE21 root. No solver."""
from pathlib import Path
import sys,json,hashlib,numpy as np
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parents[2]/'sections'))
import section as sec
src=Path(sys.argv[1])
out=p/'data';out.mkdir(exist_ok=True)
def load(f):return json.loads(f.read_bytes())
def store(s):return hashlib.sha256(s.read_bytes()).hexdigest()
def pack(x):
    # The exports were converted Pa -> MPa in float64. Store the original single precision Pa.
    y=(x*1.e6).astype('<f4')
    assert np.max(abs(y.astype(float)*1.e-6-x))<1e-10
    return y
sigs={};xyz=None; tags={'A':['E07','W09','C09','W19','C19'],'B':['W15','W24','C15','C24'],'R':['F11','C11']}
for tag in ['A','A120','B','B120','R','R120']:
    f=src/tag;meta=load(f/'model.json');q=f/'post';npz=q/'section_fields.npz'
    deck=f/('cont.inp' if tag.startswith('R') else 'run.inp')
    assert store(deck)==meta['sha256']
    geom=src/('A'+tag[1:])/'run.inp'
    if tag.startswith('R'): assert store(geom)==meta['standalone_parent_sha256']
    else:geom=deck
    with geom.open(encoding='ascii') as fd: body=fd.read(4300000)
    points=sec.parse(body,'CSEG_31','C3D8R',384).mean(1)
    if xyz is None:
        xyz=points
        np.savetxt(out/'points.csv',np.c_[np.arange(1,385),xyz],delimiter=',',fmt=['%d','%.16g','%.16g','%.16g'],header='element,x_m,y_m,z_m',comments='')
    assert np.max(abs(xyz-points))<1e-9
    order=load(q/'order.json')
    assert all((v['names'] if isinstance(v,dict) else v)==['S11','S22','S33','S12','S13','S23'] for v in order.values())
    sigs[tag]=dict(input_sha256=meta['sha256'],field_sha256=store(npz),order=order,ratio=meta.get('ratio'),retained={})
    with np.load(npz,allow_pickle=False) as v:
        for c in tags[tag[0]]:
            parts='CST' if c in ['E07','F11','C11'] else 'C'
            data={'t':v[c+'_t'][-250:]}
            assert len(data['t'])==250 and data['t'][0]==(0 if c=='E07' else 30)
            for part in parts:
                data['g'+part]=pack(v['g_'+part])
                data[part]=pack(v[c+'_'+part][-250:])
            fil=out/(tag+'_'+c+'.npz')
            np.savez_compressed(fil,**data)
            sigs[tag]['retained'][fil.name]=store(fil)
    print(tag,len(sigs[tag]['retained']),flush=True)
(out/'sources.json').write_text(json.dumps(dict(coordinates=store(out/'points.csv'),models=sigs),indent=2,sort_keys=True)+'\n',encoding='utf8')
