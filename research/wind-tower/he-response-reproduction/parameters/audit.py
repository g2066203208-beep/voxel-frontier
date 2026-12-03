from pathlib import Path
import io,subprocess,re
import numpy as np,pandas as pd
w=Path('work/he_parameters');out=Path('outputs/何原型参数与复现')
ref='d98bc0c'
def source(f):return subprocess.check_output(['git','-C','work/r57repo','show',ref+':'+f])
geom=pd.read_csv(io.BytesIO(source('research/wind-tower/references/extracts/REF008-he2024-geometry.tsv')),sep='\t')
deck=Path('work/v16/formal/ETM_EQ04/ETM_EQ04.inp').read_text()
parts={k:b for k,b in re.findall(r'^\*Part, name=([^\n]+)\n(.*?)^\*End Part',deck,re.M|re.S)}
def card(b,h):
 return re.search(r'^\*'+h+r'[^\n]*\n([^*]+)',b,re.M|re.I)[1]
result=[]
for j in range(1,32):
 tag='CSEG_%02d'%j;b=parts['RBLONG_%02d'%j]
 pts=np.loadtxt(io.StringIO(card(b,'node')),delimiter=',');es=np.loadtxt(io.StringIO(card(b,'element, type=T3D2')),delimiter=',',dtype=int)
 coords={int(p[0]):p[1:] for p in pts};mid=np.array([(coords[a]+coords[c])/2 for _,a,c in es]);r=np.hypot(mid[:,0],mid[:,2]);inner=r<(min(r)+max(r))/2
 section=float(card(b,'solid section').split(',')[0]);conc=re.search('material=(C[0-9]+)',parts[tag],re.I)[1]
 g=geom.iloc[j-1];expected=int(g.rebar_inner)
 counts=[int(inner.sum()),int((~inner).sum())];assert counts==[expected,int(g.rebar_outer)]
 result.append([j,*counts,expected,2*(section/np.pi)**.5*1000,r[inner].mean(),r[~inner].mean(),conc,section])
pd.DataFrame(result,columns='segment inner outer He_each diameter_mm r_inner_m r_outer_m concrete bar_area_m2'.split()).to_csv(out/'逐节实测配筋.csv',index=False)
print('counts',sum(i[1]+i[2] for i in result));print(result[24],result[27])
