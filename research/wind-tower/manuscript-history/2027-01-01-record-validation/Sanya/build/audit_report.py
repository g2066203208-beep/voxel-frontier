"""Read-only verification of the released talk, its references, notes and chart pairs."""
from pathlib import Path as P
from zipfile import ZipFile
from lxml import etree as X
from io import BytesIO
import json,re,sys,hashlib,math,posixpath,collections
import openpyxl
from openpyxl.utils.cell import range_boundaries
folder=P(__file__).resolve().parents[1];tag=sys.argv[1];out=folder/'release'/(tag+'.pptx')
metadata=json.loads((folder/'private'/(tag+'x')/'checks.json').read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pages=json.loads((folder/'private'/tag/'review.json').read_text(encoding='utf-8'))
evidence=json.loads((folder/'data'/'report_data.json').read_text(encoding='utf-8'))
for file,digest in evidence['sha256'].items():assert sha(folder.parent/file)==digest,file
def tidy(m):
 return re.sub(r'\s','',m).replace('μ','µ').replace('−','-').replace('‒','-').replace('–','-')
def text(r):return ''.join(r.xpath('.//*[local-name()="t"]/text()'))
def compare(x,y):return math.isclose(float(x),float(y),rel_tol=2e-10,abs_tol=1.e-10)
proof=[];graphs=[]
with ZipFile(out)as z:
 assert z.testzip() is None
 assert len(pages)==len(metadata['titles'])==len(metadata['notes'])
 ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 def xml(n):return X.fromstring(z.read(n))
 def rels(n):
  a,b=posixpath.split(n)
  m=xml(posixpath.join(a,'_rels',b+'.rels'))
  return {q.get('Id'):posixpath.normpath(posixpath.join(a,q.get('Target'))).lstrip('/')for q in m}
 def tgt(obj):
  return obj.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
 for i,(t,pack,page)in enumerate(zip(metadata['titles'],metadata['notes'],pages),1):
  loc=f'ppt/slides/slide{i}.xml';root=xml(loc)
  assert tidy(t)in tidy(text(root)),(i,t)
  assert tidy(t)in tidy(page['text']),(i,t,page['text'][:55])
  a=xml(f'ppt/notesSlides/notesSlide{i}.xml')
  elems=a.xpath("//p:sp[.//p:ph[@type='body']]/p:txBody/a:p",namespaces=ns)
  parts=['Notes',*pack['cues'],'','','Sources',*pack['sources']]
  assert [text(p) for p in elems]==parts,i
  for p,val in zip(elems,parts):
   if val in ('Notes','Sources'):
    assert p.xpath('./a:r/a:rPr/@b',namespaces=ns)==['1'] and not p.xpath('./a:pPr/a:buChar',namespaces=ns)
   elif val:assert p.xpath('./a:pPr/a:buChar/@char',namespaces=ns)==['•']
  assert not page['bounds']
  for token in ['A100','IR120','A90','B90','S90','T90','QAX','0.137','第三阶段','梁宇','待核对','xx组','D05','D07','EQ07']:
   if token=='0.137' and '外壁受拉为什么减小' in t and 'MPa' in text(root):
    assert 'Hz' not in text(root) and '−0.137' in text(root)
    continue
   assert token not in text(root)and token not in page['text'],(i,token)
  assert not any(tidy(t)==tidy(q)for q in pack['cues'])
  tab=root.xpath('//a:tbl',namespaces=ns)
  cells=[text(q)for q in root.xpath('//a:tc',namespaces=ns)]
  for value in cells:
   assert tidy(value)in tidy(page['text']),(i,value)
  charts=root.xpath('//c:chart',namespaces=ns)
  proof.append(dict(page=i,title=t.replace('\n',''),table_count=len(tab),table_cells=len(cells),notes=len(pack['cues']),sources=len(pack['sources']),image_count=len(root.xpath('//p:pic',namespaces=ns)),chart_count=len(charts),bounds=0))
  for cObj in charts:
   cp=rels(loc)[tgt(cObj)]
   chart=xml(cp)
   no=int(re.search(r'chart(\d+).xml$',cp).group(1))
   c=metadata['descriptors'][no-1];assert c['page']==i
   wid=tgt(chart.xpath('//c:externalData',namespaces=ns)[0])
   wbpath=rels(cp)[wid]
   wb=openpyxl.load_workbook(BytesIO(z.read(wbpath)),data_only=True,read_only=True)
   seen=0;note=False
   series=chart.xpath('//c:ser',namespaces=ns);assert len(series)==len(c['sets'])
   for x,r in zip(series,c['sets']):
    v=x.xpath('./c:tx//c:v/text()',namespaces=ns)
    if v:assert v==[r['name']]
    for key,n in [('xVal','xValues'),('yVal','values')]:
     part=x.xpath('./c:'+key,namespaces=ns)[0]
     f=part.xpath('.//c:f/text()',namespaces=ns)[0]
     t,rng=f.rsplit('!',1);sheet=wb[t.strip("'")]
     j,lo,k,hi=range_boundaries(rng)
     assert j==k and hi-lo+1==len(r[n]),(cp,f,n)
     cache=[float(o)for o in part.xpath('.//c:pt/c:v/text()',namespaces=ns)]
     actual=[o[0]for o in sheet.iter_rows(min_row=lo,min_col=j,max_row=hi,max_col=k,values_only=True)]
     assert len(cache)==len(r[n])and len(actual)==len(r[n])
     assert all(compare(aa,bb)and compare(aa,cc) for aa,bb,cc in zip(r[n],cache,actual)),(i,f)
     seen+=len(cache)
     note=any(any(str(val)=='Source: '+c['src']for val in rr)for rr in sheet.iter_rows(min_row=hi+2,values_only=True))
     assert note,(no,c['src'])
   graphs.append(dict(slide=i,name=c['name'],series_count=len(series),cells_checked=seen,workbook_source_verified=note))
   wb.close()
assert len(graphs)==len(metadata['descriptors'])
a=dict(pptx_sha256=sha(out),pdf_sha256=sha(folder/'private'/tag/(tag+'.pdf')),render_engine='LibreOffice Impress',notes_and_sources_verified=True,pages=len(proof),native_charts=len(graphs),tables=sum(q['table_count'] for q in proof),workbook_cells=sum(q['cells_checked']for q in graphs),source_hashes_verified=len(evidence['sha256']))
print(a)
(folder/'quality'/(tag+'_audit.json')).write_text(json.dumps(dict(**a,slides=proof,plots=graphs),ensure_ascii=False,indent=1),encoding='utf-8')
