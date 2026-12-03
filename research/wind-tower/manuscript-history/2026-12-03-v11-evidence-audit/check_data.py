from pathlib import Path
import numpy as np,pandas as pd,re,json,zipfile,fitz
o=Path('work/thesis-audit');src=Path('outputs/学位论文图文修订');d=json.loads((src/'manuscript-v8-bem.json').read_bytes());bs={b['id']:b for c in d['chapters'] for b in c['blocks']}
rows=[];txt=lambda v:str(v).strip().replace('−','-').replace('%','').strip()
def num(k,i,j,actual,shown=None,tag=''):
 v=bs[k]['rows'][i][j] if shown is None else shown;s=txt(v);tol=.5*10**(-len(s.split('.')[-1])) if '.' in s else .5
 rows.append([k,i,j,tag,v,round(float(actual),9),abs(float(s)-float(actual))<=tol+1e-8])
def same(k,i,j,value):
 t=bs[k]['rows'][i][j];rows.append([k,i,j,'',t,value,str(t)==str(value)])
g=pd.read_csv(o/'geometry.csv');he=fitz.open('work/plate-study/He_Zeyu_2024_hybrid_tower_thesis.pdf')
for k,ge,page,cols in [('rev2_table_03',g.iloc[:31],33,5),('rev2_table_06',g.iloc[31:],34,3)]:
 # Original table ordering and numerical values (units as printed).
 lines=he[page].get_text().splitlines(); ix=next(i for i,s in enumerate(lines) if s.strip()==bs[k]['rows'][1][1])
 vals=[s.strip() for s in lines[ix:] if re.fullmatch(r'\d+(?:\.\d+)?',s.strip())]
 for i,(_,v) in enumerate(ge.iterrows(),1):
  for j in range(1,cols+1):num(k,i,j,vals[(i-1)*cols+j-1],tag='何泽瑜PDF第'+str(page+1)+'页原表')
  for j,y in enumerate([v.height,2*v.max_r,1000*(v.max_r-v.min_r)],1):num(k,i,j,y,tag='R57节点截面上缘；尺寸列按外径')
p=Path('outputs/简化论文定稿审阅');s=pd.read_csv(p/'cases.csv');fields=['U_m','A_ms2','tendon_delta_MPa']
def group(s,b,n):
 t=s[(s['branch']==b)&(s['modes']==n)&(s['eq']!='-')&(s['wind']!='-')].copy();return t.set_axis(t.wind+'_'+t['eq'])
def read(k):return bs[k]['rows'][1:]
b=group(s,'BF8',30)
for i,row in enumerate(read('deg26-7'),1):
 w,e=[x.replace('—','-') for x in row[:2]];r=s[(s['branch']=='BF8')&(s.modes==30)&(s['eq']==e)&(s.wind==w)].iloc[0]
 for j,f in enumerate(fields,2):num('deg26-7',i,j,r[f])
for i,f in enumerate(fields,1):
 u=b[f].nlargest(2);same('deg-evidence-2',i,1,u.index[0]);same('deg-evidence-2',i,2,u.index[1]);num('deg-evidence-2',i,3,(1-u.iloc[1]/u.iloc[0])*100)
for i in range(1,4):
 for j,f in enumerate(fields,1):num('table-4-3',i,j,(1-b.nlargest(i,fields[0])[f].max()/b[f].max())*100)
ss=pd.concat([s,pd.read_csv(p/'damping_0.01_onset_30/ablation/cases.csv')])
for i,var in enumerate(['R57','area_mass','tension','BF8'],1):
 for j,f in enumerate(fields,1):num('deg26-15',i,j,group(ss,var,30)[f].max())
for i,sv in enumerate([s,pd.read_csv(p/'damping_0.02_onset_30/cases.csv'),pd.read_csv(p/'damping_0.01_onset_60/cases.csv')],1):
 for j,f in enumerate(fields,1):num('deg26-17',i,j,100*(group(sv,'BF8',30)[f].max()/group(sv,'R57',30)[f].max()-1))
for i,n in enumerate([10,20]):
 for j,f in enumerate(fields):
  k=i*3+j+1;r=(group(s,'BF8',n)[f]/b[f]-1)*100;l,h=read('table-5-4')[k-1][2].split('～');num('table-5-4',k,2,r.min(),l);num('table-5-4',k,2,r.max(),h);same('table-5-4',k,3,r.abs().idxmax())
lo=pd.read_csv('outputs/风震候选验证/loss_by_setting.csv')
for i,f in enumerate(['postU','postA','postV'],1):
 a=lo[(lo.metric==f)&(lo.k==4)&(lo.rule=='minimax')]
 if len(a):num('deg-evidence-6',i,2,a.miss_pct.max())
q=Path('outputs/混塔局部传力核验');t=pd.read_csv(q/'native_area_traces.csv').query('odb==1');m=pd.read_csv(q/'joint_benchmark.csv')
for i,u in enumerate([2,17,18,31],1):
 tv=t[t.upper==u].sort_values('time');num('deg-evidence-9',i,1,100*tv.CAREA_m2.iloc[-1]/tv.CAREA_m2.iloc[0])
 for j,step in enumerate(['LOW_PRELOAD','DESIGN_FIXED_DEMAND'],2):num('deg-evidence-9',i,j,m[(m.upper==u)&(m.step==step)&(m.mesh==96)].area_pct.iloc[0])
 for j,f in enumerate(['area_pct','max_gap_mm','peak_MPa'],1):
  for kk,y in enumerate(m[(m.upper==u)&(m.step=='LOW_PRELOAD')].sort_values('mesh')[f]):num('mesh-tab',i,j,y,read('mesh-tab')[i-1][j].split('/')[kk])
for i,(th,grp) in enumerate(pd.read_csv(q/'first_crossings.csv').query('odb==0').groupby('threshold_pct'),1):
 v=grp.dropna(subset=['first_time']).sort_values('first_time');num('table-6-3',i,1,len(v),read('table-6-3')[i-1][1].split('/')[0]);num('table-6-3',i,2,(v.iloc[0].upper-1)*3.64);num('table-6-3',i,3,v.iloc[0].first_time)
with zipfile.ZipFile(next(Path('D:/浏览器下载').glob('R56_ALL_CASES_DELIVERY.zip'))) as z:
 for i,r in enumerate(json.loads(z.read('R45_receipt.json'))['records'],1):
  same('eq-r10-008',i,0,r['id']);same('eq-r10-008',i,1,r['station'])
  for j,v in enumerate([r['dt'],r['npts'],r['duration'],r['scale_from_source'],r['pga_components_source']],4):num('eq-r10-008',i,j,v)
a=pd.DataFrame(rows,columns=['block','row','column','source_detail','published','recalculated','matches']);a.to_csv(o/'numeric.csv',index=False,encoding='utf-8-sig');print(len(a),'checks',len(a[~a.matches]),'mismatch');print(a[~a.matches].head(10).to_string(index=False))


