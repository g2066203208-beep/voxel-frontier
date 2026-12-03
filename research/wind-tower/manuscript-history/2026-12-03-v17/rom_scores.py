from pathlib import Path
import sys
from common import score
import pandas as pd
w=Path('work/v17');raw=(w/'study.py').read_text(encoding='utf-8-sig')
raw=raw[:raw.index('d=pd.DataFrame(rows,columns=')].replace('for n in [6,7,8,9,10]:','for n in [8]:')
src="m=metrics(y);rows.append([n,wind,eq,*m])"
dst="""complete=h[wind][:end].copy();complete[tick:]+=h[eq]
   result=score(np.arange(end)*dt,complete[:,:2],complete[:,2:4],complete[:,4:],delay,float(s['quake'][eq][0][-1])+delay)
   assert result['status']=='complete_window'
   result.update(wind=wind,eq=eq);exported.append(result);m=metrics(y);assert np.allclose(m,[result[k] for k in ['U_m','A_ms2','delta_MPa']])"""
assert src in raw;raw=raw.replace(src,dst)
exported=[];exec(raw)
pd.DataFrame(exported).to_csv(w/'matched_windows.csv',index=False)
