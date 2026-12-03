from pathlib import Path
import sys, numpy as np,pandas as pd
p=Path('outputs/简化论文定稿审阅'); root=Path('work/plate-study');v2=p/'inputs';sys.argv=['run.py',str(next(Path('D:/浏览器下载').glob('R56_ALL_CASES_DELIVERY.zip'))),str(v2),str(v2)]
src=(p/'run.py').read_text(encoding='utf8');src=src[:src.index(" tests.append(dict(branch=")]
src=src.replace("branches=[('R57',30),('BF8',30),('BF8',20),('BF8',10)]","branches=[('R57',30),('BF8',30)]")
src=src.replace("   if design and n==30", """   if w=='1ETM':
    np.savez_compressed(root/(branch+'-'+e+'.npz'),t=np.arange(len(y))*dt,u=y[:,:2],a=y[:,2:4])
   if design and n==30""")
scope={'__file__':str(p/'run.py'),'root':root};exec(src,scope)
new=pd.DataFrame(scope['rows'],columns='branch modes wind eq npts window_start_s U_m A_ms2 tendon_delta_MPa wall_s'.split())
base=pd.read_csv(p/'cases.csv');merged=new.merge(base,on=['branch','modes','wind','eq'],validate='one_to_one');assert len(merged)==46
for col in ['U_m','A_ms2','tendon_delta_MPa']:np.testing.assert_allclose(merged[col+'_x'],merged[col+'_y'],rtol=1e-8)
print('46 cases checked')
