"""Check report values against versioned sources. Does not launch a simulation."""
import pymupdf as fitz
from pathlib import Path
import csv,json,hashlib,re,zipfile
from docx import Document
v=Path(__file__).resolve().parent;n=v.parent
read=lambda f:list(csv.DictReader((n/f).open(encoding='utf-8-sig')))
doc=Document(v/'Report.docx')
p=fitz.open(v/'Report.pdf')
assert len(p)==6 and len(doc.inline_shapes)==2
text=[q.get_text()for q in p]
clean=lambda s:re.sub(r'\s+','',s).replace('−','-')
src=(v/'Report.md').read_text('utf8')
for j,q in enumerate(p,1):
    assert '第%d页'%j in clean(q.get_text())
    assert '\uFFFD' not in q.get_text()
    assert all(25<b[0]<b[2]<q.rect.width-25 and 16<b[1]<b[3]<q.rect.height-15 for b in q.get_text('blocks'))
    assert len(q.get_image_info())==(2 if j==5 else 0)
with zipfile.ZipFile(v/'Report.docx') as z:
    assert {z.read(x)for x in z.namelist()if x.startswith('word/media/')}=={(n/'viewerR'/('R%d_C11.png'%mm)).read_bytes()for mm in (100,120)}
tables=[[[c.text for c in r.cells]for r in t.rows]for t in doc.tables if len(t.rows)>1]
assert len(tables)==7
for j,k in enumerate((1,2,3,4,5,6,6)):
    for row in tables[j]:
        for cell in row:
            assert clean(cell)in clean(text[k-1])and cell in src,cell
checks=[]
def same(nr,row,values,off):
    expected=tables[nr-1][row][off:]
    assert list(map(clean,expected))==values,(expected,values)
    checks.extend(values)
fmt=lambda q,d=3:f'{float(q):.{d}f}'
paper=(n/'paper/v15/manuscript-advisor-v31.json').read_text('utf8')
for j in [1,2]:
    for value in tables[0][j][1:]:
        assert value in paper
        checks.append(value)
a=read('boundary15/parked/actions.csv')
for j,(wind,yaw) in enumerate([(25,15),(56,15),(70,0),(70,15)],1):
    q=next(r for r in a if int(r['U_mps'])==wind and float(r['yaw_deg'])==yaw and r['azimuth_deg']=='30'and r['Cd']=='0.5')
    same(2,j,[fmt(q[k])for k in ('Mx_MNm','Mz_MNm','M_horizontal_MNm')],2)
b=read('rated/results/five_speed.csv')
for j,c in enumerate(['C09','C11','C15','C19','C24'],1):
    q=next(r for r in b if r['case']==c and r['mm']=='100')
    same(3,j,[fmt(q[k])for k in ('U_m','Aa_m_s2','CT_M_max_MNm','plate_MPa')],1)
ev=read('paper/v14/transfer14/events.csv')
q=next(s for s in ev if s['case']=='C11'and float(s['t_s'])==126)
for j,k in enumerate(['s01_vm_MPa','S_M_MNm','plate_MPa','outer_MPa','c31_Smax_MPa','c31_Smin_MPa','pt_dS11_max_MPa','CT_M_MNm'],1):
    same(4,j,[fmt(q[k+'_'+mm])for mm in ['100','120']],2)
peaks=read('rated/results/peaks.csv')
for j,c in enumerate(['W11','E07','C11'],1):
    row=[]
    for k in ['plate_MPa','outer_MPa']:
        u,w=[float(next(s[k]for s in peaks if s['case']==c and s['mm']==m))for m in ('100','120')]
        row.extend([fmt(u),fmt(w),fmt(abs(100*(w/u-1)),2)+'%'])
    same(5,j,row,1)
for j,sec in enumerate((143,130),1):
    q=next(s for s in ev if s['case']=='C24' and float(s['t_s'])==sec)
    u,w=[float(q['plate_MPa_'+mm])for mm in ['100','120']]
    same(6,j,[fmt(u),fmt(w),fmt(u/315,4),fmt(w/295,4)],1)
sample=read('paper/v14/history14/paired_fields.csv')
assert len(sample)==105
for key in ('drop_pct','edge_gain_pct'):
    a=[float(z[key])for z in sample]
    assert '%s%%～%s%%'%(fmt(min(a),2),fmt(max(a),2))in src
env=read('paper/v14/transfer14/envelope.csv')
s01=[abs(float(s['change_magnitude_pct']))for s in env if s['measure']=='s01_vm_MPa'and s['change_magnitude_pct']]
assert len(s01)==11 and fmt(min(s01),2)=='0.21' and fmt(max(s01),2)=='0.93'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
result={'files':{f:sha(v/f)for f in ['Report.md','Report.docx','Report.pdf']},'pages':len(p),'original_cloud_plots':2,'matched_table_values':len(checks),'time_offsets':len(sample),'matched_neighbour_pairs':len(s01),'pdf_renderer':'LibreOffice Writer','source_data':'paper/v15, rated/results, paper/v14/transfer14, boundary15/parked, paper/v14/history14, viewerR'}
print(result)
(v/'report_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
