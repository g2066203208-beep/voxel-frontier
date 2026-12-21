"""Extract unsolved assembly templates from archived A-series Abaqus input. No loading or steps."""
from pathlib import Path
import sys,hashlib,re,json,csv
import numpy as np
p=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def block(txt,key,end):
    start=txt.index(key)
    return txt[start:txt.index(end,start)+len(end)]
def section(txt,key):
    start=txt.index(key)
    return txt[start:txt.index('\n*',start)+1]
def parse(part,inst,elset,face):
    def matrix(token):return np.asarray([[float(z) for z in row.split(',')] for row in section(part,token).splitlines()[1:]])
    x=matrix('*Node\n');e=matrix('*Element, type=').astype(int)
    assert np.array_equal(e[:,0],np.arange(len(e))+1) and np.array_equal(x[:,0],np.arange(len(x))+1)
    tr=np.fromstring(inst.splitlines()[1],sep=',')
    x=x[:,1:]+tr
    b=section(part,'*Elset, elset='+elset+',')
    tags=np.fromstring(' '.join(b.splitlines()[1:]).replace(',',' '),sep=' ',dtype=int)
    if 'generate' in b.splitlines()[0]: tags=np.arange(tags[0],tags[1]+1,tags[2])
    assert len(np.unique(tags))==len(tags)
    conn=e[tags-1][:,face]
    X=x[conn-1]
    assert abs(X[:,:,1]-112).max()<1.e-6
    radius=np.hypot(X[:,:,0],X[:,:,2])
    lengths=np.linalg.norm(X-np.roll(X,1,axis=1),axis=2)
    ax=X[:,:,0];az=X[:,:,2]
    area=abs(np.sum(ax*np.roll(az,1,1)-az*np.roll(ax,1,1),axis=1))*.5
    assert np.min(area)>0
    return dict(facets=len(tags),nodes=len(np.unique(conn)),elevation_m=float(X[:,:,1].mean()),r_min_m=float(radius.min()),r_max_m=float(radius.max()),area_m2=float(area.sum()),mean_facet_m2=float(area.mean()),min_edge_m=float(lengths.min()),max_edge_m=float(lengths.max())),X,tags
def make(tag,values):
    src=Path(sys.argv[1])/tag
    mm=100 if tag=='A' else 120
    deck=src/'run.inp'; dat=src/'run.dat'
    assert sha(deck)==json.loads((p.parent/f'solve/A{mm}/model.json').read_bytes())['sha256']
    with deck.open(encoding='ascii') as fp:s=fp.read(4800000)
    parts={};inst={};mats=[]
    for name in ['CSEG_31','FLANGE_SOLID','SSEG_01','PT_36X15P2']:
        parts[name]=block(s,'*Part, name='+name+'\n','*End Part\n')
        inst[name]=block(s,'*Instance, name='+name+'-1, part='+name+'\n','*End Instance\n')
        mat=re.search(r'^\*Solid Section, .*material=(.+)$',parts[name],re.M).group(1)
        part=s[s.index('*Material, name='+mat+'\n'):]
        mats.append(re.split(r'\n\*Material,|\n\*\*',part)[0]+'\n')
    ns=re.findall(r'^\*Nset, nset=(?:FL_A\d\d_[1-4]|SET_PT_TOP_NODE_\d\d), instance=.+\n[^\n]*\n',s,re.M)
    eq=re.findall(r'^\*Equation\n5\nSET_PT_TOP_NODE_.+\n(?:FL_A.+\n){4}',s,re.M)
    assert len(ns)==180 and len(eq)==108,(len(ns),len(eq))
    labels={line.split(',')[1].strip().split('=')[1]for line in ns}
    assert all(row.split(',')[0] in labels for q in eq for row in q.splitlines()[2:])
    ties=[section(s,'*Tie, name=TIE_'+j+'_FLANGE-1,') for j in ['C31','S01']]
    assert ties[0].splitlines()[1]=='CSEG_31-1.SURF_TOP, FLANGE_SOLID-1.SURF_BEARING'
    assert 'adjust=no' in ties[0]
    out=p/f'joint_{mm}.inp'
    buf='*Heading\nJoint at Y=112 m. Assembly only. No steps, loads, initial fields or BCs.\n** Retain original tendon length and weighted top constraints.\n'+''.join(parts.values())+'*Assembly, name=Assembly\n'+''.join(inst.values())+''.join(ns+eq+ties)+'*End Assembly\n'+''.join(mats)
    assert '*Step' not in buf and '*Boundary' not in buf
    out.write_bytes(buf.encode('ascii'))
    lines=dat.read_text('ascii',errors='replace').splitlines()
    pos=next(i for i,l in enumerate(lines) if '(ASSEMBLY_CSEG_31-1_SURF_TOP,ASSEMBLY_FLANGE_SOLID-1_SURF_BEARING)' in l)
    warn='\n'.join(lines[pos-2:pos+4])
    assert 'SECONDARY SURFACE' in warn
    info=dict(source=tag,input_sha256=sha(deck),output_sha256=sha(out),message_sha256=sha(dat),message_line=pos-1,warning=warn,anchors=len(eq),ties=ties)
    for name,el,face in [('CSEG_31','_SURF_TOP_S4',[2,6,7,3]),('FLANGE_SOLID','_SURF_BEARING_S1',[1,2,3,4])]:
        assert el+', S'+el[-1] in parts[name]
        stat,X,tags=parse(parts[name],inst[name],el,face)
        info[name]=stat
        for t,x in zip(tags,X):
            for j,point in enumerate(x):values.append([mm,name,t,j+1,*point])
    return info
vals=[]
result={k:make(k,vals) for k in ('A','A120')}
assert np.allclose(np.array([v[4:]for v in vals[:len(vals)//2]]),np.array([v[4:]for v in vals[len(vals)//2:]]),atol=1e-8,rtol=0)
(p/'audit.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
with (p/'surfaces.csv').open('w',encoding='utf8',newline='') as fp:
    w=csv.writer(fp,lineterminator='\n');w.writerow(['mm','part','element','corner','x_m','y_m','z_m']);w.writerows(vals)
print(result['A']['CSEG_31'],result['A']['FLANGE_SOLID'])
