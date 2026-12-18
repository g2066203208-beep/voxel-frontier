from make_n import *
p=P('mother.inp');s=p.read_text()
assert sha(p)=='63d63135215bcc8bb46e1b7ce3c624b1a93aeccf95bbbeb552aa27bae0f87cf6'
j=P('J03/run.inp');u=j.read_text();assert sha(j)==json.load(open('J03/source.json'))['input_sha256']
a=re.sub(r'(?im)^\*Amplitude,.*\n[^*]*','',s.split('*Step, name=MODAL_30')[0])
for n in ['CSEG_30','CSEG_31']:
 b=part(a,n);assert b==part(u,n);a=a.replace(b,b.replace('material=C65','material=C65_LOC'))
a=a.replace('*Tie, name=TEST_TIE_30, adjust=no\nCSEG_30-1.SURF_TOP, CSEG_31-1.SURF_BOTTOM\n','')
mat=u[u.index('*Material, name=C65'):u.index('*Surface Interaction')].replace('name=C65','name=C65_LOC')
pair=u[u.index('*Contact Pair'):u.index('*Amplitude')]
assert 'CC_DRY_MU050' in pair and a.count('*Surface Interaction, name=CC_DRY_MU050')==1
a=a.replace('*Material, name=C70',mat+'*Material, name=C70').replace('*Step, name=PT_BALANCE',pair+'*Step, name=PT_BALANCE')
a=a.replace('*Output, history, frequency=1','*Contact Output\nCSTRESS,CDISP,CSTATUS\n*Output, history, frequency=1\n*Contact Output, secondary=CSEG_31-1.SURF_BOTTOM, main=CSEG_30-1.SURF_TOP\nCFN,CFS,CAREA').replace('*Output, field, frequency=10','*Output, field, frequency=4')
assert a.count('*Equation')==108 and a.count('*Tie, name=TEST')==29 and a.count('material=C65_LOC')==2
save('Bridge',a,dict(R4=sha(p),J03=sha(j),steel='original Q355 100',PT0_MPa=1280,variant='remove artificial end displacements; R4 full tower, replace only C30 and C31 with J03 CDP, Tie30 with J03 dry contact; U RF S E contact energies; PT and gravity, no earthquake'))
