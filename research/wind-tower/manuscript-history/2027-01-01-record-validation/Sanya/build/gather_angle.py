"""Input to the two directional comparison slides, from the research root."""
from pathlib import Path as P
import hashlib,csv,json,math
d=P('section_modes_0101/direction')
s=P('Sanya/data')
hashes={}
def load(f):
    p=d/(f+'.csv')
    hashes[p.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    with p.open(encoding='utf8')as fp:return list(csv.DictReader(fp))
central='W50_30_7R06'
w=[r for r in load('angles') if r['key']==central]
v=[r for r in load('examples')if r['key']==central and r['model']=='A90' and r['method']=='frequency']
cases=load('summary')
cross=load('crossing')
th=load('projection')
ref=next(x for x in th if x['method']=='frequency'and x['model']=='A90'and x['key']==central and float(x['deg'])>304.)
assert len(w)==1442 and len(v)==5
order=['frequency','mass','section']
data=dict(x=[round(float(z['deg']),7)for z in w],y=[[round(abs(float(z[m+'_signed_pct'])),7)for z in w]for m in order])
summary=[next(r for r in cases if r['model']=='A90'and r['method']==m) for m in order]
table=[[float(z['deg']),float(z['ref_peak_MNm']),float(z['selected_peak_MNm']),abs(float(z['signed_pct']))]for z in v[:4]]
mid=cross[1]
table.append([float(mid['deg']),float(mid['M90_MNm']),float(mid['M39_max']),float(mid['signed_pct'])])
assert min(q[3]for q in table)>=0 and max(q[3]for q in table[:4])<1<table[-1][3]
assert max(abs(k)for k in data['y'][0])<2.1
allm=[r for r in cases if r['method']=='section']
assert min(int(r['joint_pass'])for r in allm)==378
bound=max(float(r['peak_hi_max_pct'])for r in allm)
assert math.ceil(bound*1.e5)==99432
tangent=P('bearing_test_0101/data_tangent/radial_actions.csv')
hashes[tangent.as_posix()]=hashlib.sha256(tangent.read_bytes()).hexdigest()
with tangent.open(encoding='utf-8-sig') as f:
    friction={v['case']:float(v['tangential_radial_term_kNm'])for v in csv.DictReader(f)}
assert set(friction)=={'ZR','ZB','GR','GB'} and max(abs(friction[q])for q in ['ZR','ZB'])<1.e-7
def datafile(v):
    q=P(v)
    hashes[v]=hashlib.sha256(q.read_bytes()).hexdigest()
    with q.open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
regions=['S','Fi','Fo','Ct']
maps={v['region']:v for v in datafile('solver_images/alterations/maps_T90.csv')}
raw=datafile('T90_paired_groups.csv')
walls={name:[float(next(r for r in raw if r['subset']==name and r['region']==m)['median'])for m in regions]for name in ['wind','all_E','WE']}
z=[round(float(v['Amax_mps2_h']),1)for v in datafile('A90_E_cases.csv') if int(v['deg'])==8]
assert [z.count(h)for h in [123.5,135.,112.1]]==[15,5,1] and len(z)==21
assert set(maps)==set(regions)
assert [int(next(r for r in raw if r['subset']==tag and r['region']=='S')['n'])for tag in walls]==[3,63,378]
out=dict(maps=maps,walls=walls,tangential=friction,chart=data,summary=summary,rows=table,upper=bound,cross=mid,projection=ref,source_sha256=hashes)
(s/'angle.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n','utf8')
