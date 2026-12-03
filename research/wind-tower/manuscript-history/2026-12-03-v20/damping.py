from pathlib import Path
import csv
import numpy as np,pandas as pd
w20=Path('work/v20')
text=Path('work/v17/study.py').read_text(encoding='utf-8-sig')
text=text[:text.index('   if opt.damping==.01')]
text=text.replace('for n in [6,7,8,9,10]:','for n in [8,9,10]:')
text=text.replace('   q,v=s[', '   xi=.014523/(2*frequency)+.00342442*frequency/2\n   q,v=s[')
text=text.replace(' def calculate(',''' for mode,om in enumerate(np.sqrt(lam),1):modal_rows.append([n,mode,om/(2*np.pi),.014523/(2*om)+.00342442*om/2])
 def calculate(''')
modal_rows=[]
exec(text)
df=pd.DataFrame(rows,columns='strands wind eq U_m A_ms2 delta_MPa'.split())
res=df.query("wind=='1ETM' and eq=='EQ04'").copy()
b=pd.read_csv('work/v17/cases.csv').query("wind=='1ETM' and eq=='EQ04' and strands>=8")
res.merge(b,on=['strands','wind','eq'],suffixes=('_proportional','_one_percent')).to_csv(w20/'mode-damping-comparison.csv',index=False)
pd.DataFrame(modal_rows,columns='strands mode frequency_Hz modal_damping'.split()).to_csv(w20/'modal-damping.csv',index=False)
print(res.to_string(index=False))
