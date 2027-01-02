"""Read-only file checks and comparison with research data, from the validation folder."""
from pathlib import Path as P
import re,xml.etree.ElementTree as et,zipfile,json,csv,subprocess,io,hashlib
name='Sanya_0103_LiangYu'
d=P('Sanya/release')
pptx=d/(name+'.pptx');pdf=d/(name+'.pdf')
def hashf(n):return hashlib.sha256(P(n).read_bytes()).hexdigest()
def nums(s):return [float(v.text)for v in s.findall('.//{*}pt/{*}v')]
g=json.loads(P('Sanya/data/extension_final112.json').read_text())
for file,h in g['source_sha256'].items():assert hashf(file)==h,file
assert len(g['source_sha256'])==12
ang=json.loads(P('Sanya/data/angle.json').read_text())
for file,h in ang['source_sha256'].items():assert hashf(file)==h,file
assert len(ang['source_sha256'])==9
report=dict(pptx_sha256=hashf(pptx),pdf_sha256=hashf(pdf),sources_checked=len(g['source_sha256'])+len(ang['source_sha256']))
xs=[[round(z,3)for z in g['time']['t_s']],[j/20 for j in range(121)]]
ys=[[[round(y,7)for y in g['time'][k]]for k in ['first30','section','ref90']],[g['cdf'][k]for k in ['frequency','mass','section']]]
xs.append(ang['chart']['x']);ys.append(ang['chart']['y'])
tables=0;ns=[];pg=[]
with zipfile.ZipFile(pptx)as z:
 assert z.testzip()is None
 names=z.namelist()
 assert len([n for n in names if re.fullmatch('ppt/slides/slide[0-9]+.xml',n)])==20
 media=[hashlib.sha256(z.read(n)).hexdigest()for n in names if n.startswith('ppt/media/')]
 for path in ['native/REF/section_020.png','native/M4/section_020.png','cuts/R60/Hoop_MPa.png','cuts/GR/Hoop_MPa.png','interface/GR/Hoop_MPa.png','interface/ZR/Hoop_MPa.png','interface/GR/Smax_MPa.png','interface/IR/Smax_MPa.png','interface/ZR/Smax_MPa.png']:
  assert hashf(P('bearing_test_0101')/path)in media
 for kind in ('S','Fo','Ct'):assert hashf(P('solver_images/alterations')/ang['maps'][kind]['image']) in media
 for n in ('a100-native-mesh.png','v18-ch5-006.png'):
  fig=P('V34/source/figures') if P('V34/source/figures').is_dir() else P('../2027-01-01-hybrid-tower-v34/source/figures')
  assert hashf(fig/n) in media
 for i in range(1,21):
  obj=et.fromstring(z.read('ppt/slides/slide%d.xml'%i));txt=''.join(v.text or ''for v in obj.findall('.//{*}t'))
  assert 'A100'not in txt and 'IR120'not in txt and '待核'not in txt
  pg.append(txt)
  tables+=len(obj.findall('.//{*}tbl'))
  notes=et.fromstring(z.read('ppt/notesSlides/notesSlide%d.xml'%i))
  ns.append(''.join(x.text or ''for x in notes.findall('.//{*}t')));assert len(ns[-1])>60
 for i in range(3):
  obj=et.fromstring(z.read('ppt/slides/charts/chart%d.xml'%(i+1)))
  series=obj.findall('.//{*}ser');assert len(series)==3
  for j,s in enumerate(series):
   for attr,d0 in [('xVal',xs[i]),('yVal',ys[i][j])]:
    data=nums(s.find('{*}'+attr))
    assert len(data)==len(d0) and max(abs(m-n)for m,n in zip(data,d0))<1.e-9
  with zipfile.ZipFile(io.BytesIO(z.read('ppt/embeddings/chart-data-snapshot-%03d.xlsx'%(i+1))))as book:
   assert book.testzip()is None and 'xl/worksheets/sheet1.xml'in book.namelist()
 assert tables==17
report.update(deck_pages=20,notes=20,native_charts=3,native_tables=tables,compared_chart_values=sum(6*len(x)for x in xs),source_png_bytes_matched=14)
def clean(s):return re.sub(r'\s+','',s.replace('−','-').replace('–','-').replace('‑','-'))
import fitz
with fitz.open(str(pdf))as doc:body=[p.get_text()for p in doc]
assert len(body)==20
anchors=[['梁羽','动力响应及结构性能研究','2027'],['0.017%','5.805%','79.771','77.384','75.395'],['1.662%','0.398%','2.639%'],['0.788%','0.673%','0.883%'],['16.812','6.159','63.37%'],['-25.02%','+12.11%'],['8.592','10.381','1.789','1.800'],['111.650','111.825','-1.440'],['10.328','-7.785','11.289','192'],['-20.621','-20.620','257.157','277.605','262.481','282.895','14.433']]
anchors.extend([['0.25','+0.159','+0.037','-0.364','-0.482','-1.634','-2.205','96','192'],['4.792','3.802','10.328','111.125','111.475','111.825','11.289','9.797','8.592']])
anchors[4:4]=[['34','120','154','304.708','2.098','47.149','62.925','108.380'],['5.579','7.567','0.805','1.342','47','331','0.979','0.899','0.994']]
anchors[1:1]=[['350.660','328.886','147.893','157.047','112.1','123.5','2.314'],['绪论','动力响应','结构改进'],['158m','0.149','0.132','36','300','0.005']]
anchors[9:9]=[['457','467','288','90',*[f'{v:+.3f}' for row in ang['walls'].values() for v in row]],['198.424','195.424','1.542','1.543','0.005','36.906','36.652']]
anchors.append(['5.805%','1%','截面弯矩'])
assert len(anchors)==20
for j,row in enumerate(anchors):
 for number in row:assert number in clean(pg[j])and number in clean(body[j]),(j,number)
report.update(pdf_pages=20,compared_printed_labels=sum(map(len,anchors)))
for key in ('GR','ZR','GB','ZB'):
 r=g['mu'][key]
 assert abs(r['vertical_per_bundle_kNm']+r['radial_per_bundle_kNm']-r['local_couple_per_bundle_kNm'])<1.e-8
print(json.dumps(report,indent=2))
