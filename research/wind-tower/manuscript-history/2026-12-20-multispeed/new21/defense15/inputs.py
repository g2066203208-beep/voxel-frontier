"""Extract the exact V15 manuscript figures and verified data for the research seminar. No solver required."""
from pathlib import Path
import sys,json,csv,zipfile,math,hashlib
out=Path(__file__).resolve().parent
n=out.parent
work=Path(sys.argv[1]).resolve()
work.mkdir(exist_ok=True,parents=True)
v=n/'paper/v15';r=n/'rated/results'
def read(f):
 with f.open(encoding='utf-8-sig')as fp:return list(csv.DictReader(fp))
ms=json.loads((v/'manuscript-advisor-v31.json').read_bytes())
bs=[b for c in ms['chapters']for b in c['blocks']]
def tab(value):
 found=[b['rows']for b in bs if value in str(b.get('rows',[]))]
 assert len(found)==1
 return found[0]
with zipfile.ZipFile(v/'print/Thesis.docx')as z:
 for j in (6,8,9,18,87,88,93):
  b=z.read('word/media/image%d.png'%j)
  (work/('image%d.png'%j)).write_bytes(b)
  if j in (87,88):assert b==(n/'viewerR'/('R100_C11.png' if j==87 else 'R120_C11.png')).read_bytes()
f=read(r/'five_speed.csv');pk=read(r/'peaks.csv');hh=read(r/'height.csv')
m={};vls=['9.344','11.4','15','19.202','24']
def num(q,keys,count=3):return [format(float(q[k]),'.%df'%count)for k in keys]
for label,case in [('wind','W'),('pair','C')]:
 sel=[q for q in f if q['mm']=='100'and q['case'].startswith(case)]
 assert len(sel)==5
 m[label]=[[a]+num(q,['U_m','Aa_m_s2','CT_M_max_MNm','plate_MPa']) for a,q in zip(vls,sel)]
m['pairs']= [[x[0],x[1],y[1],x[2],y[2],y[3],y[4]] for x,y in zip(m['wind'],m['pair'])]
m['seismic']=[z[:5] for z in tab('348.608')[1:]]
m['modal']=[[str(i+1),*a[1:3]]for i,a in enumerate(tab('R57相对差')[1:])]
m['compare']=[];m['ratio']=[];m['types']=[]
for label,k in zip(['额定单风','单震','风震组合'],['W11','E07','C11']):
 a,b=[x for x in pk if x['case']==k]
 assert a['mm']=='100'and b['mm']=='120'
 def two(q):return num(a,[q])+num(b,[q])+[f"{(float(b[q])/float(a[q])-1)*100:+.2f}%".replace('-','−')]
 m['compare'].append([label]+two('plate_MPa')+two('outer_MPa'))
 m['ratio'].append([label]+num(a,['plate_ratio'],4)+num(b,['plate_ratio'],4))
 k0=next(v for v in read(r/'transfer.csv') if v['case']==k and v['thickness_mm']=='100')
 m['types'].append([label]+num(a,['U_m','Aa_m_s2'],4)+num(k0,['CT_M_max_MNm'],4)+num(a,['plate_MPa']))
m['height']=[]
for h in [3.64,29.12,58.24,87.36,112,123.5,146.5,158,160]:
 values=[next(x for x in hh if x['mm']=='100' and x['case']==c and abs(float(x['height_m'])-h)<.0001) for c in ('W11','E07','C11')]
 m['height'].append([str(h)]+[num(x,['Aa_m_s2'])[0] for x in values])
m['stand']=[[q['U_mps'],'0°'if q['yaw_deg']=='0'else '+15°']+num(q,['Mx_MNm','Mz_MNm','M_horizontal_MNm']) for q in read(n/'boundary15/parked/actions.csv') if q['profile']=='0.11'and q['Cd']=='0.5'and q['yaw_deg']in ('0','15')and q['azimuth_deg']=='30']
m['time']=[[a]+num(q,['baseline','minimum','maximum'])+[q['max_onset']]for a,q in zip(vls,[q for q in read(n/'paper/v14/history14/field_summary.csv') if q['mm']=='100'])]
assert m['stand'][-1][-1]=='130.507'and m['height'][4][-1]=='3.308'
assert m['pair'][0][-1]=='364.089' and m['compare'][-1][-1]=='+5.89%'
a=next(q for q in read(n/'paper/v14/transfer14/events.csv') if q['case']=='C11'and float(q['t_s'])==126)
m['parts']=[]
for k,label in [('S_M_MNm','钢塔侧合弯矩 / MN·m'),('CT_M_MNm','混凝土侧合弯矩 / MN·m'),('s01_vm_MPa','钢塔底节等效应力 / MPa'),('outer_MPa','法兰外缘等效应力 / MPa'),('plate_MPa','全法兰等效应力 / MPa'),('c31_Smax_MPa','混凝土最大主应力 / MPa'),('pt_dS11_max_MPa','筋束轴向应力增量 / MPa')]:
 x=float(a[k+'_100']);y=float(a[k+'_120'])
 m['parts'].append([label,f'{x:.3f}',f'{y:.3f}',f'{(y/x-1)*100:+.2f}%'.replace('-','−')])
assert len(m['modal'])==4
(work/'data.json').write_text(json.dumps(m,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
print(m['modal'],m['parts'])
