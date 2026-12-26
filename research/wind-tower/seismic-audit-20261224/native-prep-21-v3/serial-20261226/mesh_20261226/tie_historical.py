"""Historical local model control. Compare scalar envelopes, not unidentified row pairs across Tie variants."""
from pathlib import Path as P
import json,hashlib,csv,sys
import numpy as np
sys.path.insert(0,str(P('../operating_20261226').resolve()))
from read_operating import vm,principal_extrema,fsha
assert __debug__
p=P('../../../Joint18')
def deck(case):return (p/case/'run.inp').read_text().splitlines()
a,b=map(deck,['B100','R100'])
diff=[(j,x,y) for j,(x,y) in enumerate(zip(a,b),start=1) if x!=y]
assert len(a)==len(b) and len(diff)==1 and diff[0][0]==20089
assert diff[0][1].split(', ')==diff[0][2].split(', ')[::-1]
results=[];report={'diff':diff[0],'files':{}}
with np.load('L3/initial.npz') as z:
 for name in ['A','B100','R100']:
  d=p/name
  report['files'][name]={k:fsha(d/k) for k in ['frames.json','fields.npz']}
  if name!='A':
   assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (d/'run.sta').read_text()
   report['files'][name]['run.inp']=fsha(d/'run.inp')
  with np.load(d/'fields.npz') as f:
   for key,stage in [('P','PT_BALANCE'),('G','Gravity')]:
    assert json.loads((d/'frames.json').read_text())['frames'][key][-1]==1
    f1=f[key+'SF'].astype(float)/1e6;s1=f[key+'SS'].astype(float)/1e6;c1=f[key+'SC'].astype(float)/1e6
    pe=f[key+'PEEQF'].astype(float).ravel();pt=f[key+'ST'][:,0].astype(float)
    assert f1.shape==(55296,6) and s1.shape==(768,6) and c1.shape==(384,6) and len(pt)==36
    if name=='A':
     errs=[np.max(abs(z[stage+'_'+reg].reshape(-1,6)/1.e6-v)) for reg,v in zip(['FLANGE_SOLID','CSEG_31','SSEG_01'],[f1,c1,s1])]
     report[stage+'_A_vs_L3_max_MPa']=float(max(errs))
     assert max(errs)<.0001
    m=vm(f1);up,lo=principal_extrema(c1)
    results.append([name,stage,pt.sum()*.00112e-6,m.max(),np.quantile(m,.99),pe.max(),np.mean(pe>1e-6)*100,vm(s1).max(),up.max(),lo.min()])
with P('tie_history.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('source state PT_MN flange_VM_MPa flange_VM_unweighted_p99_MPa flange_PEEQ_max pct_IP_PEEQ_gt_1e_6 S01_VM_MPa C31_P1_MPa C31_P3_MPa'.split());w.writerows(results)
P('tie_history_checks.json').write_text(json.dumps(report,indent=2)+'\n')
