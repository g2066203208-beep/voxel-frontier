"""Publish computed geometry and established method, not uncomputed stress results."""
from pathlib import Path
import copy,hashlib,json,re
ROOT=Path('public/thesis-studio');P=ROOT/'editor-data/manuscript-advisor-v31.json'
E=Path('research/wind-tower/manuscript-history/2026-12-17-flange-sections')
plan=json.loads((E/'section_plan.json').read_text());r=json.loads((E/'receipt.json').read_text())
assert r['columns']==4 and r['elements']==12 and r['lines']==16 and r['original_ip_samples']==96
assert all(x['inside_steel_bottom_projection'] and x['inside_bottom_bearing_projection'] for x in r['targets'])
raw=P.read_bytes();doc=json.loads(raw);before=copy.deepcopy(doc)
assert 'flange_section_method_20261217' not in doc['online_revision']
ch=next(c for c in doc['chapters'] if c['id']=='05');b={x['id']:x for x in ch['blocks']}
(E/'chapter05-before.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
refs=[]
for c in doc['chapters']:
 for x in c['blocks']:
  m=re.match(r'^\[(\d+)\]',x.get('text',''))
  if m:refs.append((int(m[1]),c,x))
assert refs
last=max(refs,key=lambda t:t[0]);refnum=last[0]+1
ref={'id':'sec17-reference','kind':'text','style':'Normal','has_math':False,'has_media':False,
 'text':f'[{refnum}] DASSAULT SYSTÈMES. Abaqus 2025 Documentation: Three-Dimensional Solid Element Library; Computing the Stress Components[EB/OL]. 2025[2026-12-17].',
 'source_urls':plan['sources']}
last[1]['blocks'].insert(last[1]['blocks'].index(last[2])+1,ref)
def txt(id,s):return {'id':id,'kind':'text','style':'Normal','text':s,'has_math':False,'has_media':False}
new=[{'id':'sec17-heading','kind':'h3','style':'论文二级标题','text':'5.3.3 控制积分点定位与板厚应力分解','has_math':False,'has_media':False},
 txt('sec17-location',f'按C3D8I原生节点连接关系和积分点编号[{refnum}]，计算表5-4所列控制材料点在未变形参考构形中的位置。三个动态控制积分点距法兰上表面均为7.044 mm，其垂直投影同时位于上部钢塔底壁投影带与下部承压范围内。风与组合作用的6756号单元第6积分点，距实际钢壁内边界的平面最短距离为19.063 mm；地震控制点6734号单元第5积分点相应距离为7.369 mm。表5-3的单元质心与本表的积分点属于不同几何位置，分别用于区域定位与材料点分析。'),
 {'id':'sec17-table-cap','kind':'caption','style':'表题','text':'表5-4　法兰动态控制积分点及贯穿板厚的单元列','has_math':False,'has_media':False},
 {'id':'sec17-table','kind':'table','rows':[['控制工况','单元/积分点','参考半径/m','距上表面/mm','钢壁内边距离/mm','自下而上单元列']]+[
  [label,str(x['element'])+'/'+str(x['integration_point']),f"{x['radius_m']:.6f}",f"{x['distance_to_top_mm']:.3f}",f"{x['projected_steel_inner_edge_distance_mm']:.3f}",'—'.join(map(str,x['column_bottom_to_top']))] for label,x in zip(['风及组合作用','地震包络','地震27 s相位'],r['targets'])],
  'evidence_scope':{'source':'research/wind-tower/manuscript-history/2026-12-17-flange-sections/receipt.json','quantity':'undeformed_reference_geometry','source_inp_sha256':r['source_inp_sha256']}},
 txt('sec17-paths','由控制单元的平面投影识别厚度方向相邻单元，形成三列动态控制区域和一列既有疲劳热点区域。每列包含3个实体单元，并对应4条固定平面位置的取值线；每条线沿100 mm板厚包含6个原始积分点，合计12个单元、16条线、96个取样点。应力六分量按相同材料点和时刻读取，再转换至径向、环向及竖向基底，以比较钢壁传力带内的板厚变化。'),
 txt('sec17-method',f'采用三维截面的膜应力与线性弯曲分解[{refnum}]。以板厚中面为原点、ζ为厚度坐标，t为实际板厚，对同一应力分量定义'),
 {'id':'sec17-eq1','kind':'text','style':'Normal','text':'（5-6）','has_math':True,'has_media':False,'equation_label':'5-6',
  'equation_latex':r'\sigma_{ij}^{\mathrm m}=\frac{1}{t}\int_{-t/2}^{t/2}\sigma_{ij}(\zeta)\,\mathrm d\zeta,\qquad \sigma_{ij}^{\mathrm b,+}=\frac{6}{t^2}\int_{-t/2}^{t/2}\sigma_{ij}(\zeta)\,\zeta\,\mathrm d\zeta'},
 txt('sec17-definition','式中，σᵐ为厚度平均分量，σᵇ,⁺为上表面的线性弯曲分量，下表面取相反值。径向、环向及面内剪应力用于比较膜力与板弯曲；竖向正应力及横向剪应力保留为单独传力指标。线性部分和取样点剩余部分分别为'),
 {'id':'sec17-eq2','kind':'text','style':'Normal','text':'（5-7）','has_math':True,'has_media':False,'equation_label':'5-7',
  'equation_latex':r'\sigma_{ij}^{\mathrm{lin}}(\zeta)=\sigma_{ij}^{\mathrm m}+\frac{2\zeta}{t}\sigma_{ij}^{\mathrm b,+},\qquad \sigma_{ij}^{\mathrm p}(\zeta)=\sigma_{ij}(\zeta)-\sigma_{ij}^{\mathrm{lin}}(\zeta)'},
 txt('sec17-implementation','沿各层原生积分点采用两点高斯求积，在统一局部坐标下先对六个分量积分，再由膜、弯曲及其组合张量计算等效应力。该分解用于辨别厚度平均承载、板弯曲及剩余非线性分布，保持截面力和力矩一致；与同点塑性应变、相邻单元分布共同用于选择改进参数。')]
insert=ch['blocks'].index(b['adv31-ch5-4']);ch['blocks'][insert:insert]=new
front=next(c for c in doc['chapters'] if c['id']=='front')
# Maintain the stored TOC as well as editor live TOC.
idx=next(i for i,x in enumerate(front['blocks']) if x.get('text','').strip().startswith('5.3.2'))+1
toc=txt('toc-sec17-heading','　　5.3.3 控制积分点定位与板厚应力分解');front['blocks'].insert(idx,toc)
added=[x['id'] for x in new]+[toc['id'],ref['id']]
# Previously archived table values, figures and equations are never overwritten.
for oldc,newc in zip(before['chapters'],doc['chapters']):
 ids={x['id']:x for x in newc['blocks']}
 for oldb in oldc['blocks']:
  assert oldb['id'] in ids
  for k in ['rows','figure_asset','equation_latex','equation_label']:
   assert oldb.get(k)==ids[oldb['id']].get(k),(oldb['id'],k)
allids=[b['id'] for c in doc['chapters'] for b in c['blocks']];assert len(allids)==len(set(allids))
doc['online_revision']['flange_section_method_20261217']={'parent_commit':'f4a4c7da6e083b46aa9b90cf3ed64b4146591045','parent_manuscript_sha256':hashlib.sha256(raw).hexdigest(),
 'added_block_ids':added,'new_table':'5-4','new_equations':['5-6','5-7'],'official_reference_number':refnum,
 'geometry_receipt':'research/wind-tower/manuscript-history/2026-12-17-flange-sections/receipt.json','solver_invoked':False,'new_stress_history_generated':False}
P.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
(E/'chapter05-after.json').write_text(json.dumps(ch,ensure_ascii=False,indent=2)+'\n')
(E/'publication.json').write_text(json.dumps({'manuscript_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'added_block_ids':added,'source_inp_sha256':r['source_inp_sha256'],'source_reference_urls':plan['sources'],'solver_invoked':False,'new_stress_history_generated':False},ensure_ascii=False,indent=2)+'\n')
# Extend source-specific regression by provenance, preserving every existing assertion.
check=Path('scripts/check-issue52-evidence-repair.cjs');s=check.read_text()
old='const approvedAdded=new Set([...(extension?.added_block_ids||[]),...(totalStress?.added_block_ids||[])]);'
newtext='const sections=manuscript.online_revision.flange_section_method_20261217;\nconst approvedAdded=new Set([...(extension?.added_block_ids||[]),...(totalStress?.added_block_ids||[]),...(sections?.added_block_ids||[])]);\nif(sections){assert.equal(sections.solver_invoked,false);assert.equal(sections.new_stress_history_generated,false);const g=j(sections.geometry_receipt);assert.equal(g.lines,16);assert.equal(g.original_ip_samples,96);assert.ok(g.targets.every(p=>p.inside_steel_bottom_projection&&p.inside_bottom_bearing_projection));}'
assert s.count(old)==1;check.write_text(s.replace(old,newtext))
print('SECTION_METHOD_PUBLISHED',len(new),'chapter blocks; reference',refnum,'; no stress response added')
