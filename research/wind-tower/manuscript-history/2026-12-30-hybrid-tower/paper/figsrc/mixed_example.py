
"""Representative measured monitor series for the multirate figure. No solver files needed."""
import numpy as np,pandas as pd
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def run():
    with np.load(ROOT/'calculations/response_005.npz',allow_pickle=False)as z:
        tag='W50S03P'
        g,ins=z['g'],z['inside']
        B=z['R06'].astype(float)/1.e6
        A=z[tag][400:400+len(B)].astype(float)/1.e6+g
    with np.load((ROOT if (ROOT/'inputs').is_dir() else ROOT/'research')/'inputs/moments.npz',allow_pickle=False)as z:
        e=z['R06'];w=z[tag][80:80+len(e)]
    assert len(B)==2002 and len(w)==401
    t=50+.05*np.arange(len(B))
    mag=np.linalg.norm(w+e*.3125,axis=-1)[:,0]
    s0,s1,s2,t1,t2,t3=np.moveaxis(A+B,-1,0)
    y=np.sqrt(.5*((s0-s1)**2+(s0-s2)**2+(s1-s2)**2)+3*(t1*t1+t2*t2+t3*t3))
    outer=y[:,~ins].max(1);inner=y[:,ins].max(1)
    d=pd.DataFrame(dict(seconds=t,block=np.arange(len(B))//5,inner_MPa=inner,outer_MPa=outer))
    d.loc[::5,'C31_r03125_MNm']=mag
    d.to_csv(ROOT/'paper/data/mixed_example.csv',index=False,float_format='%.10g')
    for name in ('inner_MPa','outer_MPa','C31_r03125_MNm'):
        x=d.groupby('block')[name].max()
        print(name,len(x[x>=.99*x.max()]),x.nlargest(3).index.to_list(),x.loc[[98,329]].to_list())
    assert np.isclose(outer.max(),124.82539158)
    assert t[outer.argmax()]==74.65
    assert np.isclose(outer[329*5:330*5].max(),109.04117234)
    print('outer local',d.iloc[[490,491,492,493,494,495,1645,1646,1647,1648,1649]][['seconds','outer_MPa']].round(2).to_numpy().tolist())
if __name__=='__main__':run()
