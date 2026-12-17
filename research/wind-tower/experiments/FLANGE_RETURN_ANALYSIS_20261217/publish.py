"""Publish independently recalculated returned CSV results; retain archived originals."""
from pathlib import Path
import json,hashlib,copy
P=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
OUT=Path('research/wind-tower/manuscript-history/2026-12-17-flange-return')
receipt=json.loads((OUT/'receipt.json').read_text());expected='c38d9e9f6623b60a9d137e5b6a1d2a6b8692b92132da31a0366a94b9a811a1d8'
assert receipt['archive_sha256']==expected and len(receipt['verified_receipt_files'])==18
raw=P.read_bytes();doc=json.loads(raw);before=copy.deepcopy(doc)
assert 'flange_return_20261217' not in doc['online_revision']
c=next(c for c in doc['chapters'] if c['id']=='05');b={x['id']:x for x in c['blocks']};oldc=copy.deepcopy(c);changes=[]
def text(id,value):
    changes.append({'id':id,'before':b[id].get('text'),'after':value});b[id]['text']=value
oldtitle=b['adv31-ch5-31']['text']
text('adv31-ch5-31','5.3.1 同点应力重建及材料参数')
for ch in doc['chapters']:
    if ch['id']=='front':
        for x in ch['blocks']:
            if x.get('text','').strip()==oldtitle:x['text']=x['text'].replace(oldtitle,b['adv31-ch5-31']['text'])
text('total17-existing-result','法兰原生材料的弹性模量为206 GPa，泊松比0.30，密度7850 kg/m³，Plastic首点为315 MPa。对实际非线性动力步直接读取总应力；对模态动力步，以Gravity末帧同积分点应力与动力扰动张量相加。三份已有ODB的实际输出及结果见5.3.4节。历史报告中的342.205 MPa未在本次三份ODB中复现，该记录保留于研究档案，不代替本次明确了材料点和时刻的结果。')
text('total17-cap','表5-2　过渡法兰原生材料及几何参数')
oldtable=copy.deepcopy(b['total17-table']['rows'])
b['total17-table']['rows']=[['项目','数值','来源'],['法兰厚度/mm','100','原始实体节点坐标'],['弹性模量/GPa','206','Elastic材料卡'],['泊松比','0.30','Elastic材料卡'],['密度/(kg·m⁻³)','7850','Density材料卡'],['初始屈服参数/MPa','315','Plastic首点，塑性应变0']]
changes.append({'id':'total17-table','before_rows':oldtable,'after_rows':b['total17-table']['rows']})
text('total17-material-meaning','法兰与钢塔段分别使用各自材料参数。对模态动力结果，重建等效应力用于比较初始状态与扰动共同作用下的局部需求；对非线性结果，结合实际存储的等效塑性应变分析材料响应。不得以应力是否恰好接近屈服面替代塑性应变历程。')
text('total17-spatial-result','表5-3和图5-1至图5-3定位的是动态扰动场：6756、6734和6738均在法兰上部外缘单元层。加入各自平衡态应力后，纯震和组合工况的控制材料点分别变为6082/IP6和6114/IP5。按原模型坐标对应，两者半径约2.121 m，距上表面7.044 mm，明显位于外缘扰动控制点半径2.445 m的内侧。因此总应力与扰动应力控制区分别保留，不将外缘扰动最大点直接称为整体最危险材料点。')
text('total17-hotspot-distinction','历史疲劳热点6649号单元、10105号节点反映循环幅值和平均应力共同作用；动态扰动、重建总应力和等效塑性应变分别对应不同评价指标。当前三份ODB的材料点标识与时刻均单独列出，历史342.205 MPa不与6649/10105强行对应。')
text('total17-mechanism','局部评价沿两类已识别区域开展：一类为钢塔壁投影附近的外缘扰动高需求区，另一类为总应力重建得到的内侧控制扇区。前者已有贯穿板厚分量结果，后者已由全法兰扫描确定材料点。各区域的传力机制采用同一材料点的分量与状态解释，不以不同位置的包络峰值相减推定局部应力增量。')

def p(id,t):return {'id':id,'kind':'text','style':'Normal','text':t,'has_math':False,'has_media':False}
def cap(id,t):return {'id':id,'kind':'caption','style':'表题','text':t,'has_math':False,'has_media':False}
def table(id,rows):return {'id':id,'kind':'table','rows':rows}
def fig(id,t,name):return {'id':id,'kind':'figure','style':'图题','text':t,'has_math':False,'has_media':False,'figure_asset':'./thesis-figures/flange-return-20261217/'+name,'evidence_scope':{'source_archive_sha256':expected,'operation':'plot original ODB-exported stress or PEEQ samples, not Abaqus contour regeneration'}}
rows=[['结果文件','分析类型','实际应力帧/全部帧','记录末时刻/s','全法兰峰值/MPa','峰值时刻/s','控制单元/IP']]
labels={'NTM_PILOT':'单风20 s试算','EQ04':'纯地震EQ04','WIND600_EQ04':'600 s风震组合'}
for r in receipt['cases']:
    rows.append([labels[r['case']],'非线性存储总应力' if r['mode']=='total' else '基态＋模态扰动',f"{r['stress_frames']}/{r['total_frames']}",f"{r['duration_s']:.3f}",f"{r['peak_mises_MPa']:.3f}",f"{r['peak_time_s']:.3f}",f"{r['peak_element']}/{r['peak_ip']}"])
secrows=[['结果文件','路径/时刻','膜张量Mises/MPa','线性上端Mises/MPa','线性下端Mises/MPa','同刻路径原积分点最大Mises/MPa']]
for r in receipt['cases']:
    s=r['section_endpoint_peak'];secrows.append([labels[r['case']],f"{s['path']} / {s['time_s']:.3f} s",*[f"{s[k]:.3f}" for k in ['membrane_mises_MPa','linear_top_mises_MPa','linear_bottom_mises_MPa','sampled_point_max_mises_MPa_at_same_time']]])
perows=[['材料点','动力首帧PEEQ','动力末帧PEEQ','同点增加量']]
for r in receipt['pilot_selected_plastic_increments']:perows.append([f"{r['element']}/{r['ip']}",f"{r['initial_PEEQ']:.6f}",f"{r['final_PEEQ']:.6f}",f"{r['increase_PEEQ']:.6f}"])
new=[{'id':'ret17-heading','kind':'h3','style':'标题3','text':'5.3.4 原生材料点与板厚分量结果'},p('ret17-case-definition','本节读取三份已经完成的结果文件。单风20 s试算为直接非线性动力结果，3481个场帧中11帧保存S；纯震及600 s风震组合作用采用相同Gravity基态与模态动力扰动，分别具有81和601个应力帧。前者作为已有非线性材料状态算例，后两者作为线性化组合需求分析，三者不混作同一线性体系下的三工况增量比较。'),cap('ret17-case-cap','表5-5　三份已有ODB的应力输出及全法兰控制材料点'),table('ret17-case-table',rows),p('ret17-global-result','纯震重建峰值318.469 MPa出现在28 s的6082/IP6，风震组合峰值343.466 MPa出现在57 s的6114/IP5。两者加入基态后，控制点均由外缘扰动点转移至半径约2.121 m的内侧区域。组合工况601个应力帧中，6114/IP5在492帧为全法兰峰值点，表明该点并非仅在单个时刻偶然控制。'),cap('ret17-section-cap','表5-6　已选16条路径中线性端点最大值及同刻原积分点结果'),table('ret17-section-table',secrows),p('ret17-section-result','组合工况在57 s由路径C6756_L2取得最大的线性上端等效应力141.071 MPa。该路径厚度平均分量σrr、σθθ、σyy分别为14.829、−15.938、−59.725 MPa，上端线性变化分量分别为5.086、1.352、−49.801 MPa；τry的厚度平均值与上端线性变化分量分别为10.475和35.685 MPa。相较径向、环向面内弯曲分量，竖向压应力与径向—竖向剪应力的厚度变化更明显，反映钢塔壁附近的局部传力。'),fig('ret17-profile-fig','图5-4　组合工况57 s时C6756_L2路径的实际应力分量','combined-thickness-components.svg'),p('ret17-linear-meaning','表5-6的端点值由膜及线性变化张量组合计算，原积分点值则由实际读取的六分量计算。单风试算中，线性上端投影464.173 MPa大于该路径同刻原积分点峰值；这是剔除非线性剩余分量并外推至表面的投影结果，不是新增的原生场峰值。膜、线性变化及剩余分量共同还原所采样的应力分布。'),cap('ret17-plastic-cap','表5-7　20 s单风试算选定单元的等效塑性应变变化'),table('ret17-plastic-table',perows),p('ret17-plastic-result','对原已选四个单元分别取首末帧PEEQ增加量最大的积分点，6734/IP7由0.000550增加至0.028309，同点增量为0.027759；另三单元亦有明确增加。这说明20 s直接动力算例的所选材料点发生了塑性发展，不能因其Mises峰值约315 MPa而判为全程弹性。该表反映32个已导出积分点中的变化，不代表全法兰最大塑性应变。纯震与组合模态动力帧未存储PEEQ，其四个选定单元在Gravity末帧的已存PEEQ均为0。'),fig('ret17-plastic-fig','图5-5　20 s单风试算选定材料点的原生等效塑性应变历程','pilot-peeq-history.svg')]
i=next(i for i,x in enumerate(c['blocks']) if x['id']=='adv31-ch5-4');c['blocks'][i:i]=new
front=next(ch for ch in doc['chapters'] if ch['id']=='front');tocidx=next(i for i,x in enumerate(front['blocks']) if x.get('text','').strip().startswith('5.4 '))
front['blocks'].insert(tocidx,p('toc-ret17-heading','　　5.3.4 原生材料点与板厚分量结果'))
text('adv31-ch5-5a','法兰扰动应力与重建总应力由不同区域控制：风震组合扰动峰值位于外缘6756/IP6，而总应力重建峰值343.466 MPa位于内侧6114/IP5，二者均在57 s出现。外缘板厚路径显示竖向压应力及径向—竖向剪应力变化突出，局部机制不宜仅概括为面内板弯曲。20 s直接动力试算所选材料点存在PEEQ增长，提供了已有非线性材料状态证据。原生总应力、线性重建与板厚投影按各自定义报告，共同用于区分局部传力区和材料控制区。')
# Source history remains immutable; only current interpretation is updated.
added=[x['id'] for x in new]+['toc-ret17-heading']
doc['online_revision']['flange_return_20261217']={'source_asset_id':894346728,'source_archive_sha256':expected,'parent_manuscript_sha256':hashlib.sha256(raw).hexdigest(),'added_block_ids':added,'solver_invoked':False,'source_odb_reopened_here':False,'derived_from_actual_exported_csv':True,'receipt':str(OUT/'receipt.json'),'changed_text_ids':[x['id'] for x in changes]}
P.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
(OUT/'chapter05-before.json').write_text(json.dumps(oldc,ensure_ascii=False,indent=2)+'\n');(OUT/'chapter05-after.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n');(OUT/'changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
# Extend existing source-based regression for these explicit additions only.
test=Path('scripts/check-issue52-evidence-repair.cjs');s=test.read_text();needle='const approvedAdded=new Set([...(extension?.added_block_ids||[]),...(totalStress?.added_block_ids||[]),...(sections?.added_block_ids||[])]);'
replacement='const returned=manuscript.online_revision.flange_return_20261217;\nconst approvedAdded=new Set([...(extension?.added_block_ids||[]),...(totalStress?.added_block_ids||[]),...(sections?.added_block_ids||[]),...(returned?.added_block_ids||[])]);\nif(returned){assert.equal(returned.solver_invoked,false);const a=j(returned.receipt);assert.equal(a.archive_sha256,returned.source_archive_sha256);assert.equal(a.verified_receipt_files.length,18);assert.equal(a.cases.length,3);assert.ok(a.independent_recalculation.every(x=>x.max_component_abs_difference_MPa<1e-8));}'
assert s.count(needle)==1;s=s.replace(needle,replacement)
needle='else if(b.figure_asset){assert.equal(b.evidence_scope.source_sha256,extension.source_pdf_sha256);assert.ok(extension.source_pages.includes(b.evidence_scope.source_page));}'
replacement='else if(b.figure_asset){if(returned?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_archive_sha256,returned.source_archive_sha256);}else{assert.equal(b.evidence_scope.source_sha256,extension.source_pdf_sha256);assert.ok(extension.source_pages.includes(b.evidence_scope.source_page));}}'
assert s.count(needle)==1;s=s.replace(needle,replacement);test.write_text(s)
allids=[x['id'] for ch in doc['chapters'] for x in ch['blocks']];assert len(allids)==len(set(allids))
for old in oldc['blocks']:
    current=next(x for x in c['blocks'] if x['id']==old['id'])
    for k in ['figure_asset','equation_latex','equation_label']:assert current.get(k)==old.get(k)
    if old['id']!='total17-table':assert current.get('rows')==old.get('rows')
(OUT/'publication.json').write_text(json.dumps({'manuscript_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'source_archive_sha256':expected,'added_block_ids':added,'new_tables':['5-5','5-6','5-7'],'new_figures':['5-4','5-5'],'history_status':'342.205 MPa retained in original source report only, not confirmed by returned ODBs'},indent=2))
print('RETURNED_RESULTS_PUBLISHED',len(new),'chapter blocks;',len(c['blocks']),'chapter5 blocks')
