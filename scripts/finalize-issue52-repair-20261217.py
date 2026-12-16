#!/usr/bin/env python3
"""Finalize auditable repair metadata; missing engineering research remains blocked."""
import json,hashlib,re
from pathlib import Path
root=Path('public/thesis-studio'); review=Path('research/wind-tower/reviews/repair-20261217')
p=root/'editor-data/manuscript-advisor-v31.json';doc=json.loads(p.read_text())
assert 'repair_20261217' in doc['online_revision']
blocks={b['id']:b for c in doc['chapters'] for b in c['blocks'] if b.get('id')}
scopes={
 'b0795':{'model':'prototype_reproduction_and_low_prestress_detailed_tower_distinct','level':'numerical_comparison_not_experimental_validation'},
 'v31-con-fat-result':{'model':'design_prestress_30_mode_model','level':'existing_reduced_modal_result','not_validated_as':'new_rotating_full_tower'},
 'adv31-ch5-tab':{'model':'three_existing_modal_dynamic_cases','level':'stored_frame_perturbation_stress_envelope','not_validated_as':'same_point_total_stress_or_damage'},
 'v34-rna-transfer-method':{'model':'OpenFAST_geometry_to_virtual_RNA_target','level':'mapping_arithmetic_diagnostic','not_validated_as':'Abaqus_solved_motion'},
 'v35-full-map':{'model':'virtual_target_rotor_and_stationary_centerline_tower_drag','level':'candidate_external_load_fragments','not_validated_as':'production_rotating_FE_load'},
 'v36-shaft-native':{'model':'isolated_1kg_carrier_repaired_RNA','level':'initial_pair_kinematic_and_gravity_evidence_review'},
 'v36-shaft-limit':{'model':'isolated_RNA_rigid_and_flexible_diagnostics','level':'latest_reported_summary_comparison','new_raw_histories_independently_read':False},
 'v33-seismic-input':{'model':'seven_record_parameterized_research_spectrum','level':'input_preparation','not_validated_as':'7_or_8_degree_code_design_suite'},
 'v36-shutdown-result':{'model':'prescribed_generator_trip_and_feather_OpenFAST','level':'specific_control_scenario','not_validated_as':'certified_emergency_shutdown_DLC'},
}
for id,scope in scopes.items():
    assert id in blocks,id
    blocks[id]['evidence_scope']=scope
p.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
html=root/'index.html';s=html.read_text()
tag='<script defer src="./publication-status.js?v=20261217"></script>'
if tag not in s:
    assert s.count('</body>')==1
    html.write_text(s.replace('</body>',tag+'\n</body>'))
qa=Path('scripts/qa-jiayu-browser.cjs');s=qa.read_text()
s=s.replace('r.url().includes("/voxel-frontier/thesis-studio/")','r.url().includes(new URL(URL_SITE).pathname)')
anchor=' await page.locator("#thesis-view").waitFor({state:"visible",timeout:15000});'
extra=anchor+'\n await page.locator(\'#publication-status-note[data-revision="V31-EVIDENCE-REPAIR-20261217"]\').waitFor({timeout:15000});\n assert.ok((await page.locator("#publication-status-note").innerText()).includes("尚非送审定稿"),"current review state is visible and does not relabel historical downloads as current");'
if extra not in s:
    assert s.count(anchor)==1
    s=s.replace(anchor,extra)
qa.write_text(s)
findings=[
 ['A01','核心局部结构研究','BLOCKED_RESEARCH','未生成不存在的局部损伤或改进结果；保留已计算结果与方法边界。'],
 ['A02','结论与必做研究边界','TEXT_FIXED_RESEARCH_PENDING','明确改进及复算仍属本研究核心未完成项，不将其写成已取得成果。'],
 ['A03','总体路线','PENDING_CODEX_REVIEW','尊重用户确定的总体分工，不另造已批准路线。'],
 ['A04','旧升速/时间步混淆','FIXED_SUMMARY','删除当前警告中的错误归因，原值原文保存在不可变快照；增量数冲突显式保留待核。'],
 ['A05','百分比定义','FIXED_ARITHMETIC','统一以dt=.01 s为分母；区分绝对峰、正峰、峰峰、末值及样本RMS。'],
 ['A06','原生证据传输','BLOCKED_MISSING_FILES','指定路径未找到的summary/CSV不伪造；记录HTTP状态与待回传证据。'],
 ['A07','给定运动验收含义','FIXED_CLAIM','末角/转速一致不再被解释为独立工程动力验证。'],
 ['A08','刚性残量','PENDING_NATIVE_EXPLANATION','保留原生残量及能量记录，未把单点吻合等同于全部通过。'],
 ['A09','无质量警告','FIXED_CRITERION_NATIVE_PENDING','不得自动判无害或错误；须分析约束后活动自由度及有效惯量。'],
 ['A10','虚拟映射守恒','FIXED_CLAIM_PHYSICS_PENDING','显式区分代数守恒、虚拟目标构形与Abaqus实际运动。'],
 ['A11','塔身载荷范围','SCOPE_PRESERVED','固定中心线、近地面延拓、Cd及局部压力适用性不升级为真实全耦合。'],
 ['A12','前四阶模态','CLAIM_FIXED_VALIDATION_PENDING','不把原型复现0.79%与详细模型13.18%混用；质量/边界影响保留。'],
 ['A13','局部应力和损伤','CLAIM_FIXED_RESULTS_PENDING','动态扰动场与约1 s保存帧不是同点总应力、严格峰值或损伤证据。'],
 ['A14','扩展地震/停机','SCOPE_PRESERVED','研究谱和规定控制瞬态不得直接称正式规范设计工况。'],
 ['A15','工作室与文档版本','UI_AND_LABEL_FIXED_EXPORT_PENDING','当前在线修订稿与历史Word/PDF分开标识；浏览器完整回归另存真实结果；未伪称新Word/PDF已验收。'],
 ['A16','参考文献38','METADATA_FIXED','根据出版社正式条目补齐作者、题目、期刊、卷号、文章号和DOI；不声称全部67篇已验真。'],
]
report={'scope':'Confirmed data/text/UI corrections; not a replacement for missing engineering computations','findings':[dict(zip(['id','issue','status','action'],r)) for r in findings],'solvers_invoked':False,'production_INPs_modified':False,'formal_submission_ready':False,'current_docx_pdf_verified':False,'source_main':'2df7a43dc16d68e2347bf0041fc02ca7d87596f4','source_research':'382eaa2c3368242a33648e3ea1b13435e65074ca','manuscript_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(review/'closure_ledger.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
md=['# 本轮实际修复与未完成研究分离记录','','已修改数据汇总、正文限定、文献条目和真实页面测试契约。未新增求解，未修改原始INP、ODB或原始时程。','', '|编号|问题|状态|本轮处理|','|---|---|---|---|']
md+=['|'+'|'.join(r)+'|' for r in findings]
md+=['','## 缺少资料，不应重算或伪造','', '- 固定研究提交中所报的FLEX_R5_DT005_summary.json和FLEX_R5_DT005_history_raw.csv：给出实际归档位置或补传现有原始文件。','- FLEX_R5_DT01的1000/1003增量冲突：由真实STA/ODB澄清，当前规范化汇总置为未核实。','- 五个新原生算例的独立验收与总体技术路线：继续在Issue #52由Codex/ChatGPT按既定分工交接。','','## 回归证据','', '本目录保留修复前快照、计算口径、逐块文字差异及源文件指纹。页面测试不再查找已不存在的卡片，而逐一检查11个真实内联记录、ERA5 31行、ESM原图、PDF、资料库及移动端。以实际工作流结论为准，不预写通过。','','## 版本','', '当前正文仍为研究工作稿；历史Word/PDF保留且不再冒称当前导出。正式文件生成及逐页验收未完成，不提供伪最终版。']
(review/'README.md').write_text('\n'.join(md)+'\n')
# Independent algebraic tests for numerical definitions and tensor aggregation.
metrics=json.loads((review/'numerical_corrections.json').read_text())['percentages']
assert abs(metrics['ctm1_absolute_peak']-1.2551556772153944)<1e-10
assert abs(metrics['ctm1_positive_peak']-4.556419108099959)<1e-10
assert not report['formal_submission_ready']
print('REPAIR_FINALIZATION_PASS',len(findings),'issues classified;',len(scopes),'model-specific evidence tags')
