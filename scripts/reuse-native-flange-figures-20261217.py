#!/usr/bin/env python3
"""Reuse existing native plots. No numerical solver, invented contour or data repainting."""
from pathlib import Path
import json,hashlib,copy,re
import fitz
ROOT=Path('public/thesis-studio')
P=ROOT/'editor-data/manuscript-advisor-v31.json'
PDF=ROOT/'fatigue-archive/20261208/dynamic-contours.pdf'
OUT=ROOT/'thesis-figures/native-flange-reuse-20261217'
E=Path('research/wind-tower/manuscript-history/2026-12-17-native-flange-reuse')
OUT.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(PDF)=='f5121ab681ad4e62ac89416d4a53f42fa8f1a60be8077a7d0e915786b4e635e1'
original=P.read_bytes();doc=json.loads(original);before=copy.deepcopy(doc)
ch=next(c for c in doc['chapters'] if c['id']=='05');b={x['id']:x for x in ch['blocks']}
assert len(ch['blocks'])==35 and not any(x.get('figure_asset') for x in ch['blocks'])
(E/'chapter05-before.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
source=fitz.open(PDF);assert len(source)==11
refs=[]
for page,name,contains in [(6,'flange-full-ring.png',['138.72','11.89','143.10','6756','6734']),(7,'flange-critical-region.png',['0.40','6756','6734']),(8,'flange-same-phase.png',['137.03','6.97','143.10','6738'])]:
 p=source[page];text=p.get_text()
 assert all(x in text for x in contains),(page,contains)
 assert len(p.get_images(full=True))==3
 # Crop only the old page masthead. All native panels, legends, phase labels,
 # point labels, units, averaging and output-interval notes remain untouched.
 clip=fitz.Rect(0,100,p.rect.width,p.rect.height)
 target=OUT/name;p.get_pixmap(matrix=fitz.Matrix(2,2),clip=clip,alpha=False).save(target)
 images=[{'xref':im[0],'width':im[2],'height':im[3],'embedded_sha256':hashlib.sha256(source.extract_image(im[0])['image']).hexdigest()} for im in p.get_images(full=True)]
 refs.append({'page':page+1,'asset':target.as_posix(),'asset_sha256':sha(target),'crop_pdf_points':list(clip),'native_images':images,'source_text':text})
 (E/f'source-page-{page+1:02d}.txt').write_text(text)

def fig(id,title,name,page):
 return {'id':id,'kind':'figure','style':'图题','text':title,'has_math':False,'has_media':False,'online_only':True,'figure_asset':'./thesis-figures/native-flange-reuse-20261217/'+name,'evidence_scope':{'source_pdf':'fatigue-archive/20261208/dynamic-contours.pdf','source_page':page,'source_sha256':sha(PDF),'quantity':'modal perturbation stress','operation':'exact source-page raster/crop, no contour regeneration'}}
def paragraph(id,text):return {'id':id,'kind':'text','style':'Normal','text':text,'has_math':False,'has_media':False}
b['adv31-ch5-21a']['text']='选取第4.5节正常湍流风、EQ04地震作用及二者组合作用工况。采用相同法兰网格与积分点输出，分别提取全时程包络和起震后相同相位的应力场。下文应力均指模态动力步相对平衡态的扰动量，极值取约1 s间隔的已保存场帧；云图保留原生节点外推显示，统计数值取积分点，两个输出位置不混用。'
b['adv31-ch5-22a']['text']='表5-1中，组合作用下过渡法兰和钢塔段的动态Mises峰值较单独风荷载分别增加3.16%和2.93%。两区域包络之比分别为1.074、0.975和1.076。图5-1显示法兰沿环向分布不均，高应力区集中于局部扇区；图5-2进一步给出控制积分点邻域。风荷载与组合作用均由单元6756的第6积分点控制，地震作用则由单元6734的第5积分点控制。'
b['adv31-ch5-23a']['text']='以组合作用法兰控制时刻57 s为基准，单独风荷载取相同风历时57 s，单独地震作用取记录第27 s。图5-3中三者的法兰应力场极值分别为137.03、6.97和143.10 MPa，组合作用相对于同历时风荷载增加4.43%。风荷载与组合作用仍对应单元6756的第6积分点，地震场的控制位置为单元6738的第6积分点。因此采用同步场及各自控制点报告荷载效应，张量组合方法见5.3节。'
# Insert already existing primary result images where discussed.
i=ch['blocks'].index(b['adv31-ch5-22a'])+1
new=[fig('reuse17-flange-fig1','图5-1　三类荷载作用下过渡法兰动态Mises应力分布','flange-full-ring.png',7),fig('reuse17-flange-fig2','图5-2　过渡法兰控制积分点邻域的动态应力分布','flange-critical-region.png',8),paragraph('reuse17-flange-mechanism','单独风荷载的法兰峰值出现在343 s，组合作用的峰值提前至57 s，即起震后27 s；控制位置相同而控制时刻变化。三类工况不采用同一个独立峰值时刻代表全部局部响应，包络结果与同步相位结果分别列示。图5-2的显示区域为控制单元质心周围0.40 m，图中裁切边界仅用于局部观察。')]
ch['blocks'][i:i]=new
i=ch['blocks'].index(b['adv31-ch5-23a'])+1
ch['blocks'][i:i]=[fig('reuse17-flange-fig3','图5-3　起震后27 s对应相位的过渡法兰动态应力对比','flange-same-phase.png',9)]
b['adv31-ch5-5a']['text']='三类荷载下，过渡法兰与钢塔段的动态应力包络具有相近量级。过渡法兰组合作用峰值为143.10 MPa，较单独风荷载的全时程峰值增加3.16%，较相同风历时的峰值增加4.43%。风荷载与组合作用的控制点均为单元6756的第6积分点，但对应时刻由343 s变为57 s；单独地震作用的控制点发生变化。全环及局部图共同表明，局部评价应同时保留控制位置与荷载相位信息。后续总应力和材料状态评价采用5.3节的统一张量定义。'
# Never change numerical results in any old table or any equation.
assert len(ch['blocks'])==39
for oldc,newc in zip(before['chapters'],doc['chapters']):
 if oldc['id']!='05':assert oldc==newc
 else:
  ids={x['id']:x for x in newc['blocks']}
  for oldb in oldc['blocks']:
   assert oldb['id'] in ids
   for key in ('rows','equation_latex','equation_label','figure_asset'):
    assert ids[oldb['id']].get(key)==oldb.get(key),(oldb['id'],key)
allids=[x['id'] for c in doc['chapters'] for x in c['blocks']]
assert len(allids)==len(set(allids))
for c in doc['chapters']:
 for x in c['blocks']:
  if x.get('figure_asset','').startswith('./'):assert (ROOT/x['figure_asset'][2:]).is_file(),x['figure_asset']
revision={'source_main':'b38af23cf57932612d9d57bb12e0a7912984135d','parent_manuscript_sha256':hashlib.sha256(original).hexdigest(),'source_pdf_sha256':sha(PDF),'source_pages':[7,8,9],'added_block_ids':[x['id'] for x in ch['blocks'] if x['id'].startswith('reuse17-')],'changed_text_ids':['adv31-ch5-21a','adv31-ch5-22a','adv31-ch5-23a','adv31-ch5-5a'],'solver_invoked':False}
doc['online_revision']['native_flange_source_reuse_20261217']=revision
P.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
(E/'source_figure_receipt.json').write_text(json.dumps({'source_pdf':str(PDF),'source_sha256':sha(PDF),'figures':refs,'revision':revision,'manuscript_sha256':sha(P)},ensure_ascii=False,indent=2)+'\n')
(E/'chapter05-after.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
(E/'README.md').write_text('''# 第五章原生结果复用\n\n直接取用已归档的《R57_风_地震_风震_Abaqus高清云图》PDF第7—9页，将法兰整环、局部邻域和同步相位三张图加入第5.2节。数值、图例、积分点、单位、场帧时刻均保留，未重新求解或重画应力云图。\n\n正文补充：风与组合工况控制点一致而时刻由343 s变为57 s；地震控制点不同。统计定义在5.2.1统一说明，后文集中讨论位置、时刻及响应变化，不反复插入研发验收用语。全部原表及公式数值未改。\n\n历史单风静动力总应力315.000/342.205 MPa及热点6649/10105另见既有阶段补充记录；它不属于本次动态图册第7—9页，不混称为三工况总应力。本次只复用已经能够逐页核对的原生图件。\n''',encoding='utf8')
print('NATIVE_FIGURE_REUSE_COMPLETE',json.dumps({'chapter05_blocks':len(ch['blocks']),'new_figures':3,'old_numeric_tables_unchanged':True,'solver_invoked':False,'manuscript_sha256':sha(P)},ensure_ascii=False))
