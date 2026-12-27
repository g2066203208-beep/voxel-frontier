"""Audit assigned sections and geometry rather than material names or obsolete job labels."""
from pathlib import Path as P
import numpy as np,pandas as pd,json,hashlib,collections,re
assert __debug__
d=P('../operating_20261226')
inp=(d/'run.inp').read_bytes(); sha=hashlib.sha256(inp).hexdigest()
assert sha=='5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7'
s=inp.decode('ascii',errors='replace'); pre=s.split('*Amplitude')[0]
r=collections.Counter()
for z in pre.split('*Element, type=')[1:]:
    key=z.splitlines()[0].split(',')[0]
    r[key]+=len(z.split('*')[0].strip().splitlines())-1
mat=collections.Counter(re.findall(r'material=([^,\n]+)',pre))
decl=re.findall(r'^\*Material, name=(.+)',s,re.M)
never=[n for n in decl if n not in mat]
assert set(never)=={'HPB300_TIE','HRB400','HRB500_R44_IDEAL'}
assert all(s.upper().count(n)==1 for n in never)
assert not re.search(r'^\*(?:Embed|Rebar|Include|Contact Pair|Contact,)',s,re.I|re.M)
assert r['T3D2']==36 and r['B31']==150 and mat['STRAND_1860']==1
assert '*Solid Section, elset=SET_PT_ALL_GEOM, material=STRAND_1860\n0.00112,' in s
assert 'PT_36X15P2-1.SET_PT_ALL_ELEMS, 1.28e+09' in s
for n in ['C65','C70']:
    part=s.split('*Material, name='+n+'\n')[1].split('*Material, name=')[0]
    assert '*Elastic' in part and '*Concrete' not in part and '*Plastic' not in part
tie=re.findall(r'^\*Tie, name=([^,\n]+)',pre,re.M)
assert len(tie)==35 and sum(q.startswith('TEST_TIE')for q in tie)==30
eql=pre.split('*Equation')[1:];assert len(eql)==108
for eq in eql:
    lines=eq.split('*')[0].strip().splitlines()
    assert int(lines[0])==5 and 'SET_PT_TOP_NODE_' in lines[1] and all('FL_A' in l for l in lines[2:])
    assert len(set(l.split(',')[1] for l in lines[1:]))==1 and abs(sum(float(l.split(',')[2])for l in lines[1:]))<1.e-6
m=sum(float(z.splitlines()[1].split(',')[0])for z in pre.split('*Mass,')[1:])
assert abs(m-676727.234)<.001 and r['ROTARYI']==r['MASS']==155
steps=s.split('*Step, name=')[1:]
assert len(steps)==6
load=[]
for j,q in enumerate(steps[-3:]):
    cd=re.findall(r'^\*Cload, op=NEW, amplitude=([^\n]+)\n([^\n]+)',q,flags=re.M)
    base=re.findall(r'^\*Base Motion, dof=(\d+), type=ACCELERATION, amplitude=([^\n]+)',q,re.M)
    assert len(cd)==[0,150,150][j] and len(base)==[2,0,2][j]
    if cd:
        assert len(set(c[0]for c in cd))==150 and sum('SET_RNA_RP' in c[1] for c in cd)==6
        assert len(set(c[1].split(',')[0]for c in cd if 'SET_RNA_RP'not in c[1]))==72
        if j==1:store=cd
        else:assert cd==store
    if base:assert [l[0]for l in base]==['1','3']
    dyn=q.split('*Modal Dynamic, CONTINUE=NO\n')[1].splitlines()[0]
    load.append(dict(step=q.splitlines()[0].split(',')[0],wind=len(cd),motions=len(base),dynamics=dyn))
mass=float((d/'run.dat').read_text(encoding='ascii',errors='ignore').split('TOTAL MASS OF MODEL')[1].strip().split()[0])
initial=json.loads((d/'WE_114_D05/initial.json').read_text())
rf0,rf1=[z[1]for z in initial['gravity_reactions_N_Nm']]
assert abs(rf0+rf1-mass*9.81)<4.
obs=np.load(d/'whole_frames.npz')
rows=[]
for name in [f'CSEG_{i+1:02d}'for i in range(31)]+['FLANGE_SOLID']+[f'SSEG_{i+1:02d}'for i in range(4)]:
    part=pre.split('*Part, name='+name+'\n')[1].split('*End Part')[0]
    solid=re.findall(r'^\*Solid Section.*material=([^\n,]+)',part,re.M);assert len(solid)==1
    assert 'orientation=' not in part.lower()
    typeid=re.search(r'^\*Element, type=([^\n,]+)',part,re.M)[1]
    xyz=obs[name+'_xyz_m'].astype(float)
    rr=np.hypot(xyz[:,0],xyz[:,2])
    row=dict(part=name,material=solid[0],element_type=typeid,elements=len(obs[name+'_elements']),nodes=len(xyz))
    for op,v in [('low',xyz[:,1].min()),('top',xyz[:,1].max())]:
        a=rr[abs(xyz[:,1]-v)<1.e-4];assert a.size>0
        row.update({op+'_m':v,op+'_outer_m':2*a.max(),op+'_inner_m':2*a.min(),op+'_radial_mm':1.e3*(a.max()-a.min())})
    rows.append(row)
pd.DataFrame(rows).to_csv('as_modelled_geometry.csv',index=False,lineterminator='\n',float_format='%.10g')
doc=dict(sha256=sha,counts=dict(r),materials_assigned=dict(mat),materials_unused=never,ties=len(tie),pt_equations=len(eql),dynamic_steps=load,mass_kg_DAT=mass,point_mass_RNA_kg=m,vertical_reaction_N=[rf0,rf1],vertical_residual_N=rf0+rf1-9.81*mass,force_in_PT_MN=initial['initial_PT_force_MN'])
print(r,mat,never,doc['vertical_residual_N'])
print(pd.DataFrame(rows).iloc[[0,1,30,31,32,-1],[0,4,5,6,8,9,10,12]].round(3).to_string(index=False))
P('as_modelled.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8')
