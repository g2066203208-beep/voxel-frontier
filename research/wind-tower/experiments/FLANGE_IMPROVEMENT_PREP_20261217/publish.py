"""Publish actual geometry and proposed comparison parameters, not uncomputed benefits."""
import copy,hashlib,json,re
from pathlib import Path
ROOT=Path('research/wind-tower/manuscript-history/2026-12-17-flange-improvement-prep')
P=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
r=json.loads((ROOT/'receipt.json').read_text());assert not r['solver_invoked'] and not r['new_structural_response']
raw=P.read_bytes();d=json.loads(raw)
if 'flange_improvement_preparation_20261217' in d['online_revision']:
    print('EXISTING_IMPROVEMENT_PUBLICATION_PRESERVED');raise SystemExit(0)
before=copy.deepcopy(d);ch=next(c for c in d['chapters'] if c['id']=='05');blocks={b['id']:b for b in ch['blocks']}
(ROOT/'chapter05-before.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
blocks['adv31-ch5-4']['text']='5.4 局部变厚方案及比较方法'
blocks['adv31-ch5-4a']['text']='参照整体—局部分析及过渡构造改进研究[3,28]，将内侧总应力控制区和外缘传力区分别评价。根据原模型的实际锚固、承压和钢塔接口位置，设置仅改变法兰局部厚度的对照组；保持界面坐标、预应力连接和材料本构一致，用以分离局部几何刚度的影响。'
blocks['adv31-ch5-4a']['evidence_scope']={'level':'geometry_and_comparison_preparation','new_structural_response':False,'response_comparison_completed':False}
def txt(id,text):return {'id':id,'kind':'text','style':'Normal','text':text,'has_math':False,'has_media':False}
def head(id,text):return {'id':id,'kind':'h3','style':'三级标题','text':text,'has_math':False,'has_media':False}
def cap(id,text):return {'id':id,'kind':'caption','style':'表题','text':text,'has_math':False,'has_media':False}
ref=next(c for c in d['chapters'] if c['id']=='06')
nums=[int(m[1]) for c in d['chapters'] for b in c['blocks'] if (m:=re.match(r'^\[(\d+)\]',b.get('text','')))]
refnum=max(nums)+1
assert refnum>=69
new=[
 head('imp17-layout-heading','5.4.1 传力位置与改进区域'),
 txt('imp17-layout-text','由36组预应力顶端位移约束的实际节点和权重反算，锚固作用点参考半径为1.750 m。混凝土顶端承压带的名义内半径为1.985 m，二者径向投影偏置为235 mm。钢塔底壁节点位于半径2.445～2.484 m的外侧窄带。纯震和组合工况的重建总应力控制点均位于约2.121 m处，处于承压带内而不在钢塔壁正下方。该几何关系表明，不能将所有局部高应力归于同一个外缘传力截面。'),
 cap('imp17-layout-caption','表5-8　原法兰的锚固、承压及控制位置'),
 {'id':'imp17-layout-table','kind':'table','rows':[
  ['位置','参考半径/m','确定方式'],
  ['预应力锚固作用点','1.750','36组原始约束节点及权重'],
  ['混凝土顶端承压带内缘','1.985','原顶面名义几何'],
  ['纯震总应力控制点6082/IP6',f"{r['control_points'][0]['radius_m']:.6f}",'原单元积分点坐标'],
  ['组合总应力控制点6114/IP5',f"{r['control_points'][1]['radius_m']:.6f}",'原单元积分点坐标'],
  ['钢塔底壁节点范围',f"{r['steel_bottom_node_radius_range_m'][0]:.6f}～{r['steel_bottom_node_radius_range_m'][1]:.6f}",'原钢塔底面网格']]},
 head('imp17-geometry-heading','5.4.2 局部变厚参数与对照设置'),
 txt('imp17-profile-text','局部变厚区取半径1.820～2.340 m，1.985～2.220 m为等增厚区，两侧采用连续线性过渡。增厚方向取法兰上方，底部承压面维持原高程；锚固节点所在区域及外侧钢塔连接带不改变。最大增厚量取0、20和40 mm，分别作为原结构和两组单因素几何对照。参数由本研究选取，不作为参考文献给定的最优尺寸。'),
 {'id':'imp17-thickness-equation','kind':'equation','style':'公式','text':'局部厚度参数化','equation_latex':r't(r)=t_0+\Delta t\,\phi(r),\qquad t_0=100\,\mathrm{mm}','equation_label':'5-8','has_math':True,'has_media':False},
 txt('imp17-profile-definition','形函数φ在1.820、1.985、2.220、2.340 m四个半径处依次取0、1、1、0，其间线性插值，区间外为0。各组保留原10368个节点、6912个C3D8I单元和单元连接；通过厚度方向节点坐标变换实现几何变化。表5-9的质量由实际单元体积积分计算，而非按理想圆环近似。'),
 cap('imp17-geometry-caption','表5-9　局部变厚几何对照组'),
 {'id':'imp17-geometry-table','kind':'table','rows':[
  ['对照组','最大板厚/mm','法兰质量/t','增加质量/t','原法兰增重/%','最大厚度处截面惯性矩比'],
  *[[name,f"{x['max_thickness_mm']:.0f}",f"{x['mass_kg']/1000:.3f}",f"{x['added_mass_kg']/1000:.3f}",f"{x['relative_added_flange_mass_percent']:.2f}",f"{x['plateau_second_moment_ratio']:.3f}"] for name,x in zip(['原结构','局部增厚Ⅰ','局部增厚Ⅱ'],r['geometry_cases'])]]},
 txt('imp17-controlled-material','为单独考察几何效应，三组数值对照沿用原法兰的弹性模量、泊松比及315 MPa理想弹塑性模型，不引入材料强度提高。表中截面惯性矩比为相同单位宽度矩形截面的几何比值，不表示实际应力或塑性应变按该比例降低。制造用厚板材料与实际构造选型应另按对应产品厚度确定。'),
 txt('imp17-comparison-protocol',f'原结构与变厚结构采用相同外部荷载或由同一整体模型提供的局部边界，并各自建立重力与预应力平衡态。局部模型边界应避开重点评价区域；改变局部刚度时，结合整体模型的荷载控制特征选择位移或应力驱动方法[{refnum}]。对比量包括同一材料区域的应力六分量、厚度分布、已有塑性应变、接口反力与增加质量，不能将不同节点的独立峰值拼成同点变化。'),
 txt('imp17-current-stage','目前已形成三组部件几何及其节点变更清单，受力改善幅度由原结构与改进结构的对应计算取得。内侧控制截面的分量只需读取纯震28 s和组合57 s及各自基态，不重复全法兰全时程扫描。')
]
i=ch['blocks'].index(blocks['adv31-ch5-4a'])+1;ch['blocks'][i:i]=new
refblock=txt('imp17-submodel-reference',f'[{refnum}] DASSAULT SYSTÈMES SIMULIA. Abaqus 2025 Documentation: About Submodeling[EB/OL]. https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-submodeloverview.htm.')
ref['blocks'].append(refblock)
front=next(c for c in d['chapters'] if c['id']=='front');added=[]
for b in front['blocks']:
    if b.get('text','').strip().startswith('5.4 '):b['text']='　5.4 局部变厚方案及比较方法'
idx=next(i for i,b in enumerate(front['blocks']) if b.get('text','').strip().startswith('5.5 '))
for k,title in [('imp17-toc-1','　　5.4.1 传力位置与改进区域'),('imp17-toc-2','　　5.4.2 局部变厚参数与对照设置')]:added.append(txt(k,title))
front['blocks'][idx:idx]=added
revision={'receipt':str(ROOT/'receipt.json'),'source_main':'fd3adc896f12227edee53dd51baef9a445b67287','source_inp_sha256':r['source_inp_sha256'],'parent_manuscript_sha256':hashlib.sha256(raw).hexdigest(),'added_block_ids':[b['id'] for b in new+added+[refblock]],'solver_invoked':False,'new_structural_response':False,'geometry_cases':3,'authors_selected_sensitivity_dimensions':True}
d['online_revision']['flange_improvement_preparation_20261217']=revision
ids=[b['id'] for c in d['chapters'] for b in c['blocks']];assert len(ids)==len(set(ids))
for oldc in before['chapters']:
    newc=next(c for c in d['chapters'] if c['id']==oldc['id']);lookup={b['id']:b for b in newc['blocks']}
    for b in oldc['blocks']:
        assert b['id'] in lookup
        for k in ('rows','equation_latex','equation_label','figure_asset'):assert b.get(k)==lookup[b['id']].get(k),(b['id'],k)
P.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
(ROOT/'chapter05-after.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
(ROOT/'publication.json').write_text(json.dumps({**revision,'manuscript_sha256':hashlib.sha256(P.read_bytes()).hexdigest()},ensure_ascii=False,indent=2)+'\n')
# Add source-indexed blocks to the existing integrity checks without changing old data checks.
check=Path('scripts/check-issue52-evidence-repair.cjs');s=check.read_text()
s=s.replace('const approvedAdded=new Set([','const improvementPrep=manuscript.online_revision.flange_improvement_preparation_20261217;\nconst approvedAdded=new Set([...(improvementPrep?.added_block_ids||[]),',1)
needle='if(returned){'
assert needle in s
s=s.replace(needle,'if(improvementPrep){assert.equal(improvementPrep.solver_invoked,false);assert.equal(improvementPrep.new_structural_response,false);const g=j(improvementPrep.receipt);assert.equal(g.anchor_count,36);assert.equal(g.geometry_cases.length,3);assert.ok(g.geometry_cases.every(x=>x.anchor_nodes_unchanged&&x.bearing_plane_unchanged&&x.steel_interface_unchanged&&x.min_gauss_jacobian_m3>0));}\n'+needle,1)
old='assert.ok(by("adv31-ch5-4a").text.includes("不包含改进前后复算"));'
new='assert.equal(by("adv31-ch5-4a").evidence_scope?.response_comparison_completed,false);'
assert old in s;s=s.replace(old,new)
check.write_text(s)
print('IMPROVEMENT_PREPARATION_PUBLICATION',json.dumps(revision,ensure_ascii=False))
