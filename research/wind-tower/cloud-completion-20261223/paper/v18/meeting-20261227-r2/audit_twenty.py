"""Reconcile model, grid, frame, time, invariants, local images and the PPTX media at slide level."""
from pathlib import Path as P
import re,json,csv,zipfile,hashlib,math,posixpath
from lxml import etree as E
from PIL import Image,ImageOps
import fitz
R=P.cwd()
d=R/'p06'
items=json.loads((R/'driveproof.json').read_text(encoding='utf8'))
proof={x['name']:x for x in items['figs']}
root=P('D:/WT52/导师汇报_20261227')
sha=lambda b:hashlib.sha256(b).hexdigest()
for a in items['items']:
    assert sha((root/a['name']).read_bytes())==a['sha256']
ppt=zipfile.ZipFile(d/'candidate.pptx')
assert not ppt.testzip() and len(ppt.namelist())==len(set(ppt.namelist()))
assert sha((d/'candidate.pptx').read_bytes())==json.load(open(d/'validation.json'))['finalSha256']
doc=zipfile.ZipFile(R/'d03'/'Advisor.docx')
assert not doc.testzip()
pdf=fitz.open(d/'preview.pdf');pdf2=fitz.open(R/'d03'/'Advisor.pdf')
assert len(pdf)==20 and len(pdf2)==6
nospace=lambda t:re.sub(r'\s+','',t).replace('\u200b','')
def inner(el):return ''.join(x.text or '' for x in el.iter('{*}t'))
srcfig=json.load(open(d/'figpages.json',encoding='utf8'))
assert len(srcfig)==33
index={x['file']:x for x in srcfig}
ns={'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
files={}
slides=[];master=zipfile.ZipFile('school.pptx')
def cover_shape(z):
    s=E.fromstring(z.read("ppt/slides/slide1.xml"))
    a=next(t for t in s.iter('{*}sp') if t.find('.//{*}cNvPr').get('id')=='167')
    runs=[(r.get('sz'),r.get('b'),r.find('{*}ea').get('typeface'),r.find('.//{*}srgbClr').get('val')) for i in a.iter('{*}r') for r in i.iter('{*}rPr')]
    return inner(a),runs
cs,st=cover_shape(master);co,so=cover_shape(ppt)
assert co==json.load(open('../meeting_data.json',encoding='utf8'))['subject']
assert set(st)==set(so)
pids={i['sha256']:i['name']for i in proof.values()}
assert len(pids)==32
review=[]
for i in range(1,21):
    s=E.fromstring(ppt.read(f'ppt/slides/slide{i}.xml'))
    rel={k.get('Id'):k.get('Target')for k in E.fromstring(ppt.read(f'ppt/slides/_rels/slide{i}.xml.rels'))}
    sk=E.fromstring(ppt.read(f'ppt/notesSlides/notesSlide{i}.xml'))
    assert len(inner(sk))>25
    pngs=[]
    for obj in s.iter('{*}pic'):
        tr=rel[obj.find('.//{*}blip').get('{'+ns['r']+'}embed')]
        path=posixpath.normpath(posixpath.join('ppt/slides',tr)).lstrip('/')
        digest=sha(ppt.read(path))
        if digest in pids:
            nm=pids[digest];pngs.append(nm);files[nm]=i
            assert index[nm]['page']==i
            x=index[nm]
            assert x['left']>=0 and x['top']>=0 and x['width']+x['left']<=1280.01 and x['height']+x['top']<=720.01
            pp=next(y for y in [R/nm,R.parent/nm,R.parents[1]/'advisory_audit_20261227'/nm]if y.is_file())
            with Image.open(pp)as z:assert abs((x['width']/x['height'])/(z.width/z.height)-1)<.0005
            assert digest==sha(pp.read_bytes())
    if i==13:assert digest==sha(P('../selection/frame_selection.png').read_bytes())
    t=nospace(pdf[i-1].get_text())
    txt=[inner(q) for q in s.iter('{*}sp')if inner(q)]
    if not txt:raise ValueError('missing text')
    missing=[inner(c) for c in s.iter('{*}tc') if inner(c) and nospace(inner(c))not in t]
    review+=[(i,missing)] if missing else []
    assert nospace(co if i==1 else txt[0]if i!=20 else '请各位老师批评指正')in t
    slides.append(dict(page=i,title=co if i==1 else '致谢' if i==20 else txt[0],evidence=len(pngs),notes_chars=len(inner(sk)),tables=sum(1 for k in s.iter('{*}tbl')),native_cell_discrepancies=missing))
print('table review',str(review)[:160]);assert not review
assert len(files)==32 and set(files)==set(proof)
rows={}
modes=json.load(open('../../advisory_audit_20261227/mode_figures.json'))
for x in modes:
 rows[x['file']]=['A100','平衡后模态提取','MODAL_30',x['frame'],str(x['Hz'])+' Hz','U，归一化振型','相对幅值','', '', 'operating_20261226/run.odb']
for m,n in [('model','整塔'),('core','法兰'),('junction','钢混交界')]:
 rows['mesh_'+m+'.png']=['A100','重力平衡后','Gravity',3,'末帧','未变形'+n+'网格','m','','','operating_20261226/run.odb']
for x in json.load(open('../stress_view.json')):
 rows[x['file']]=['A100','11.4 m/s NTM 与七度设防候选 D05',x['step'],x['frame'],str(x['t_s'])+' s',x['part']+' '+x['invariant'],'Pa',x['ip_peak_Pa'],str(x['element'])+'/'+str(x['integration_point']),'operating_20261226/run.odb']
for base in ['A100','A100_fixed','N100_fixed','C48','C96','A100_static','IR120_static','A100_static_SC','IR120_static_SC']:
 for x in json.load(open(base+'_images.json')):
    if x['file']not in files:continue
    key=x['step'];var=x['variant']
    load={'E_D05':'七度设防候选 D05 双水平','W_114':'11.4 m/s NTM','WE_114_D05':'11.4 m/s NTM 与七度设防候选 D05','PT_BALANCE':'预应力平衡','S70_F_CONTROL':'70 m/s 稳态 EWM'}[key]
    tim='静力步末帧'if key=='S70_F_CONTROL'else('预压步末帧' if key=='PT_BALANCE'else str(x['time'])+' s')
    rows[x['file']]=[var if not var.startswith('C')else ('A100 C31周向'+var[1:]+'段'),load,key,x['frame'],tim,x['instance']+' '+x['field'],x['unit'],x['peak'],str(x['label'])+'/'+str(x['ip']),x['source']]
assert len(rows)==32
flist=[]
for obj in srcfig:
 n=obj['file']
 if n=='frame_selection.png':continue
 k=proof[n]
 flist.append([files[n],n]+rows[n]+[k['sha256'],k['url']])
with open(d/'FIGURES.csv','w',encoding='utf-8-sig',newline='')as f:
 wr=csv.writer(f,lineterminator='\n');wr.writerow(['页','Viewer 文件','构造','荷载或过程','步','帧','时刻或频率','显示量','图例单位','积分点极大值（图例单位）','极值单元/积分点之一','来源作业','SHA-256','Drive']);wr.writerows(flist)
with open(d/'PAGE_CHECKS.csv','w',encoding='utf-8-sig',newline='')as f:
 wr=csv.DictWriter(f,fieldnames=list(slides[0].keys()),lineterminator='\n');wr.writeheader();wr.writerows(slides)
cues=json.load(open(d/'cues.json',encoding='utf8'));assert len(cues)==20
script=['# 12 月讨论后阶段汇报讲稿','', '梁宇　2026 年 12 月 27 日','', '建议按三个问题组织汇报。哪些荷载更不利？哪些截面或构件控制？两种调整能否同时改善各部位受力？']
for item,u in zip(cues,slides):
    assert u['page']==item['page']
    script+=['','## 第 '+str(u['page'])+' 页　'+u['title'],'']+['\n\n'.join(item['cues'])]
(d/'SCRIPT.md').write_text('\n'.join(script)+'\n',encoding='utf8')
out=Image.new('RGB',(4*600+5*12,5*338+6*12),'#D6DFEA')
for j in range(20):
 with Image.open(d/('pg%03d.png'%(j+1)))as im:
    im.thumbnail((600,338),Image.Resampling.LANCZOS)
    out.paste(im,(12+(j%4)*612,12+(j//4)*350))
out.save(d/'CONTACT.jpg',quality=93,subsampling=0)
q=json.load(open(d/'validation.json'))
stats=dict(added_comparison_chart=1,chart_source_sha256=sha(P('../selection/frame_selection.png').read_bytes()),sha256=json.load(open(d/'validation.json'))['finalSha256'],ppt_slides=len(slides),speaker_notes=len(cues),image_matches=len(files),template_title=co,visible_source_and_final_title_run_styles_equal=st==so,output_styles=so,slide_size_emu=[12192000,6858000],review_renderer='WPS Presentation 12.0 / WPS Writer 12.0',pdf_pages=[len(pdf),len(pdf2)],manually_inspected=True,layout_flags=q['presentationLayout']['finding_count'],layout_warnings=q['presentationLayout']['warning_count'],matched_docx_embedded_images=len(set(sha(doc.read(key)) for key in doc.namelist() if key.startswith('word/media/')).intersection(pids)))
assert stats['matched_docx_embedded_images']==16
(d/'CHECKS.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('ok',len(slides),len(files),so,(d/'CONTACT.jpg').stat().st_size)
