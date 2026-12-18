from odbAccess import openOdb
from make_n import *
p=P('K05/run.odb')
assert json.load(open('results/K05_native.json'))['odb']=='31cfd13512e0fccd3ca3745a7e07e045451ce9a044f4c54a067dda81095866b1'
o=openOdb(path=str(p.resolve()),readOnly=True);a=o.rootAssembly.instances['CSEG_29-1'];f=o.steps['PT_BALANCE'].frames[-1];z=a.nodeSets['FACE_BOTTOM'];u={v.nodeLabel:np.array(v.data,float) for v in f.fieldOutputs['U'].getSubset(region=z).values}
print(len(u),z.nodes[0].coordinates);assert len(u)==144
s=P('K05/run.inp').read_text();assert sha('K05/run.inp')=='63d63135215bcc8bb46e1b7ce3c624b1a93aeccf95bbbeb552aa27bae0f87cf6'
a29=part(s,'CSEG_29');assert 'material=C65' in a29
ins=re.search(r'(?ms)^\*Instance, name=CSEG_29-1,.*?^\*End Instance',s)[0]
j=P('J05/run.inp').read_text().split('*Step,name=Gravity')[0]
j=j.replace('*Assembly,name=Assembly',a29+'\n*Assembly,name=Assembly\n'+ins)
j=j.replace('*End Assembly','*Tie, name=C29_C30, adjust=no\nCSEG_29-1.SURF_TOP, CSEG_30-1.SURF_BOTTOM\n*End Assembly')
v=sorted(u)
def face(m):
 i=int(m[2])-1;return m[1]+'CSEG_29-1\n'+str(v[i])+',\n'
j,n=re.subn(r'(\*Nset,nset=B(\d+),instance=)CSEG_30-1\n\d+,\n',face,j);assert n==144
def amp(m):
 i,h=int(m[2])-1,int(m[3])-1
 return m[1]+('%.12g\n'%(u[v[i]][h] if i<144 else float(m[4])))
j,n=re.subn(r'(\*Amplitude,name=U(\d+)_(\d),time=TOTAL TIME\n0\.,0\.,1\.,)([^,]+),.*\n',amp,j);assert n==864
save('Cut',j,dict(K05_odb=json.load(open('results/K05_native.json'))['odb'],J05_inp=sha('J05/run.inp'),scope='C29 lower boundary from R4 PT, retain C29/30 Tie and J05 30/31 contact and C31 upper PT. No gravity/dynamics.',bottom_m=float(z.nodes[0].coordinates[1])))
o.close()
